"""Shared logic for payment deadlines and the account history."""

# Standard Library
from typing import TYPE_CHECKING

# Django
from django.db.models import Max
from django.utils import timezone

# AA TaxSystem
from taxsystem.models.helpers.textchoices import (
    AccountHistoryReason,
    AccountHistoryType,
    AccountStatus,
)

if TYPE_CHECKING:
    # AA TaxSystem
    from taxsystem.models.alliance import AlliancePaymentAccount as AllianceAccount
    from taxsystem.models.corporation import (
        CorporationPaymentAccount as CorporationAccount,
    )

# Statuses for which a due tax is logged as "not deducted"
NOT_DEDUCTED_STATUS_REASONS = {
    AccountStatus.INACTIVE: AccountHistoryReason.INACTIVE,
    AccountStatus.DEACTIVATED: AccountHistoryReason.DEACTIVATED,
}


def _not_deducted_reason(account, tax_free_user_ids: set[int]):
    """Return the reason why no tax is deducted for the account, or None."""
    if account.status in NOT_DEDUCTED_STATUS_REASONS:
        return NOT_DEDUCTED_STATUS_REASONS[account.status]
    if account.user_id in tax_free_user_ids:
        return AccountHistoryReason.TAX_FREE
    return None


def process_payment_deadlines(manager, owner):
    """
    Deduct due taxes and build the account history entries.

    Active accounts that are not tax-free get the tax deducted once per tax
    period (as before). For tax-free, inactive and deactivated accounts a
    "not deducted" entry is logged once per tax period, without changing the
    account. Missing accounts are ignored.

    Args:
        manager: The account manager (Corporation or Alliance).
        owner: The owner (Corporation or Alliance).
    Returns:
        tuple: (accounts to update, unsaved history entries)
    """
    # pylint: disable=import-outside-toplevel, cyclic-import
    # AA TaxSystem
    from taxsystem.api.helpers.core import get_tax_free_user_ids

    now = timezone.now()
    period = timezone.timedelta(days=owner.tax_period)
    tax_free_user_ids = get_tax_free_user_ids(owner)

    accounts: list["CorporationAccount | AllianceAccount"] = list(
        manager.filter(
            owner=owner,
            status__in=[
                AccountStatus.ACTIVE,
                *NOT_DEDUCTED_STATUS_REASONS.keys(),
            ],
        )
    )

    last_not_deducted = dict(
        owner.account_history_model.objects.filter(
            account__owner=owner,
            entry_type=AccountHistoryType.TAX_NOT_DEDUCTED,
        )
        .values("account_id")
        .annotate(last=Max("date"))
        .values_list("account_id", "last")
    )

    items = []
    history = []
    for account in accounts:
        reason = _not_deducted_reason(account, tax_free_user_ids)

        if reason is None:
            if account.last_paid is None:
                # First Period is free
                account.last_paid = now

            if now - account.last_paid >= period:
                deposit_before = account.deposit
                account.deposit -= owner.tax_amount
                account.last_paid = now
                if owner.tax_amount:
                    history.append(
                        account.history_entry(
                            AccountHistoryType.TAX_DEDUCTED,
                            owner.tax_amount,
                            deposit_before,
                        )
                    )
            items.append(account)
            continue

        # Tax is not deducted: log it once per tax period
        if not owner.tax_amount:
            continue
        references = [
            date
            for date in (account.last_paid, last_not_deducted.get(account.pk))
            if date is not None
        ]
        if references and now - max(references) < period:
            continue
        history.append(
            account.history_entry(
                AccountHistoryType.TAX_NOT_DEDUCTED,
                owner.tax_amount,
                account.deposit,
                reason=reason,
            )
        )

    return items, history
