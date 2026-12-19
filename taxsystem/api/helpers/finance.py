"""Helpers of the finance report."""

# Standard Library
from collections import defaultdict
from datetime import datetime

# Django
from django.db.models import Count, F, Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.utils.translation import gettext as _

# AA TaxSystem
from taxsystem.api.helpers.core import get_tax_free_user_ids
from taxsystem.api.schema import (
    FinanceAccountsBucketSchema,
    FinanceCategorySchema,
    FinanceDivisionSchema,
    FinanceMonthSchema,
)
from taxsystem.models.alliance import AllianceOwner
from taxsystem.models.corporation import (
    CorporationOwner,
    CorporationWalletJournalEntry,
)
from taxsystem.models.helpers.textchoices import (
    AccountHistoryType,
    AccountStatus,
    PaymentRequestStatus,
)
from taxsystem.models.wallet import CorporationWalletDivision

# Wallet journal ref types grouped into the categories of the report.
# Ref types that are not listed here and match no prefix count as "other".
FINANCE_CATEGORIES = {
    "bounties": {"bounty_prizes", "bounty_prize", "bounty_surcharge"},
    "ess": {"ess_escrow_transfer"},
    "donations": {"player_donation", "corporation_dividend_payment"},
    "market": {
        "market_transaction",
        "market_escrow",
        "transaction_tax",
        "brokers_fee",
        "market_provider_tax",
        "market_fine_paid",
    },
    "industry": {
        "industry_job_tax",
        "reprocessing_tax",
        "manufacturing",
        "reaction",
        "researching_material_productivity",
        "researching_time_productivity",
        "researching_technology",
        "copying",
        "invention",
        "planetary_import_tax",
        "planetary_export_tax",
        "planetary_construction",
    },
    "structures": {
        "office_rental_fee",
        "jump_clone_activation_fee",
        "jump_clone_installation_fee",
        "structure_gate_jump",
        "docking_fee",
        "asset_safety_recovery_tax",
        "infrastructure_hub_maintenance",
        "sovereignity_bill",
        "war_fee",
        "advertisement_listing_fee",
        "medal_creation",
        "medal_issued",
        "alliance_maintainance_fee",
    },
    "rewards": {
        "daily_goal_payouts",
        "corporate_reward_payout",
        "corporate_reward_tax",
        "project_discovery_reward",
        "project_payouts",
        "campaign_objective_isk_reward",
        "milestone_reward_payment",
        "agent_mission_reward",
        "agent_mission_time_bonus_reward",
        "agent_mission_reward_corporation_tax",
        "agent_mission_time_bonus_reward_corporation_tax",
    },
    "transfers": {"corporation_account_withdrawal"},
}

FINANCE_CATEGORY_PREFIXES = {
    "contract_": "contracts",
    "industry_": "industry",
    "agent_": "rewards",
    "planetary_": "industry",
}

FINANCE_CATEGORY_ORDER = [
    "bounties",
    "ess",
    "donations",
    "market",
    "contracts",
    "industry",
    "structures",
    "rewards",
    "transfers",
    "other",
]

_REF_TYPE_CATEGORY = {
    ref_type: category
    for category, ref_types in FINANCE_CATEGORIES.items()
    for ref_type in ref_types
}


def get_finance_category(ref_type: str) -> str:
    """Return the report category of a wallet journal ref type."""
    if ref_type in _REF_TYPE_CATEGORY:
        return _REF_TYPE_CATEGORY[ref_type]
    for prefix, category in FINANCE_CATEGORY_PREFIXES.items():
        if ref_type.startswith(prefix):
            return category
    return "other"


def get_wallet_corporation(
    owner: CorporationOwner | AllianceOwner,
) -> CorporationOwner:
    """Return the corporation whose wallet belongs to the owner.

    An alliance owner uses the wallet of its holding corporation.
    """
    if isinstance(owner, AllianceOwner):
        return owner.corporation
    return owner


def get_month_starts(months: int, now: datetime | None = None) -> list[datetime]:
    """Return the first moment of the last ``months`` calendar months, oldest first."""
    now = timezone.localtime(now or timezone.now())
    year, month = now.year, now.month
    starts = []
    for _i in range(months):
        starts.append(
            timezone.make_aware(
                datetime(year, month, 1), timezone.get_current_timezone()
            )
        )
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    return list(reversed(starts))


def _month_key(value: datetime) -> str:
    return value.strftime("%Y-%m")


def get_wallet_journal(corporation: CorporationOwner, since: datetime):
    """Return the wallet journal of a corporation since a date.

    Transfers between the divisions of the corporation itself are left out,
    they would count the same ISK as income and as expense.
    """
    corporation_id = corporation.eve_corporation.corporation_id
    return CorporationWalletJournalEntry.objects.filter(
        division__corporation=corporation,
        date__gte=since,
    ).exclude(
        first_party_id=corporation_id,
        second_party_id=corporation_id,
    )


def get_finance_months(
    owner: CorporationOwner | AllianceOwner,
    month_starts: list[datetime],
    include_wallet: bool = True,
) -> list[FinanceMonthSchema]:
    """Income, expenses and taxes of the owner per calendar month.

    Without ``include_wallet`` income and expenses stay 0, only taxes are reported.
    """
    since = month_starts[0]
    wallet = {}
    if include_wallet:
        journal = get_wallet_journal(get_wallet_corporation(owner), since)
        wallet = {
            _month_key(row["month"]): row
            for row in journal.annotate(month=TruncMonth("date"))
            .values("month")
            .annotate(
                income=Sum("amount", filter=Q(amount__gt=0)),
                expenses=Sum("amount", filter=Q(amount__lt=0)),
            )
        }
    collected = {
        _month_key(row["month"]): row["total"]
        for row in owner.payment_model.objects.filter(
            owner=owner,
            request_status=PaymentRequestStatus.APPROVED,
            date__gte=since,
        )
        .annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(total=Sum("amount"))
    }
    due = {
        _month_key(row["month"]): row["total"]
        for row in owner.account_history_model.objects.filter(
            account__owner=owner,
            entry_type=AccountHistoryType.TAX_DEDUCTED,
            date__gte=since,
        )
        .annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(total=Sum("amount"))
    }

    result = []
    for start in month_starts:
        key = _month_key(start)
        income = float(wallet.get(key, {}).get("income") or 0)
        expenses = abs(float(wallet.get(key, {}).get("expenses") or 0))
        result.append(
            FinanceMonthSchema(
                month=key,
                income=income,
                expenses=expenses,
                net=income - expenses,
                tax_collected=float(collected.get(key) or 0),
                tax_due=abs(float(due.get(key) or 0)),
            )
        )
    return result


def get_finance_categories(
    owner: CorporationOwner | AllianceOwner, since: datetime
) -> list[FinanceCategorySchema]:
    """Income and expenses of the owner per category since a date."""
    journal = get_wallet_journal(get_wallet_corporation(owner), since)
    totals = defaultdict(lambda: {"income": 0.0, "expenses": 0.0})
    for row in journal.values("ref_type").annotate(
        income=Sum("amount", filter=Q(amount__gt=0)),
        expenses=Sum("amount", filter=Q(amount__lt=0)),
    ):
        category = get_finance_category(row["ref_type"])
        totals[category]["income"] += float(row["income"] or 0)
        totals[category]["expenses"] += abs(float(row["expenses"] or 0))

    return [
        FinanceCategorySchema(category=category, **totals[category])
        for category in FINANCE_CATEGORY_ORDER
        if category in totals
    ]


def get_finance_divisions(
    owner: CorporationOwner | AllianceOwner, month_start: datetime
) -> list[FinanceDivisionSchema]:
    """Balance of each wallet division and its result since the month start."""
    corporation = get_wallet_corporation(owner)
    net = {
        row["division"]: float(row["net"] or 0)
        for row in get_wallet_journal(corporation, month_start)
        .values("division")
        .annotate(net=Sum("amount"))
    }
    divisions = CorporationWalletDivision.objects.filter(
        corporation=corporation
    ).order_by("division_id")
    return [
        FinanceDivisionSchema(
            name=division.name or f"{division.division_id}. {_('Division')}",
            balance=float(division.balance),
            net=net.get(division.pk, 0.0),
        )
        for division in divisions
    ]


def get_finance_tax_accounts(
    owner: CorporationOwner | AllianceOwner,
) -> list[FinanceAccountsBucketSchema]:
    """Tax accounts of the owner grouped by payment state.

    Uses the same definition of "paid" as the tax account statistics.
    Missing accounts (left the corporation) are left out.
    """
    accounts = owner.account_model.objects.filter(owner=owner).exclude(
        status=AccountStatus.MISSING
    )
    period = timezone.timedelta(days=owner.tax_period)
    is_active = Q(status=AccountStatus.ACTIVE)
    is_tax_free = Q(user_id__in=get_tax_free_user_ids(owner))
    is_paid = Q(deposit__gte=F("owner__tax_amount")) | (
        Q(last_paid__isnull=False)
        & Q(deposit__gte=0)
        & Q(last_paid__gte=timezone.now() - period)
    )
    buckets = {
        "paid": is_active & ~is_tax_free & is_paid,
        "unpaid": is_active & ~is_tax_free & ~is_paid,
        "tax_free": is_active & is_tax_free,
        "inactive": ~is_active,
    }
    aggregate = accounts.aggregate(
        **{
            f"{name}_count": Count("id", filter=query)
            for name, query in buckets.items()
        },
        **{
            f"{name}_deposit": Sum("deposit", filter=query)
            for name, query in buckets.items()
        },
    )
    return [
        FinanceAccountsBucketSchema(
            status=name,
            accounts=aggregate[f"{name}_count"],
            deposit=float(aggregate[f"{name}_deposit"] or 0),
        )
        for name in buckets
    ]


def get_finance_outstanding(
    owner: CorporationOwner | AllianceOwner,
) -> tuple[float, int]:
    """Sum of negative deposits of active tax accounts and their number."""
    aggregate = (
        owner.account_model.objects.filter(
            owner=owner, status=AccountStatus.ACTIVE, deposit__lt=0
        )
        .exclude(user_id__in=get_tax_free_user_ids(owner))
        .aggregate(total=Sum("deposit"), count=Count("id"))
    )
    return abs(float(aggregate["total"] or 0)), aggregate["count"]


def get_finance_data_since(owner: CorporationOwner | AllianceOwner):
    """Date of the oldest wallet journal entry of the owner, or None."""
    return (
        CorporationWalletJournalEntry.objects.filter(
            division__corporation=get_wallet_corporation(owner)
        )
        .order_by("date")
        .values_list("date", flat=True)
        .first()
    )
