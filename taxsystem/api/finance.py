# Standard Library
from http import HTTPStatus

# Third Party
from ninja import NinjaAPI

# Django
from django.core.handlers.wsgi import WSGIRequest
from django.utils.translation import gettext as _

# AA TaxSystem
from taxsystem.api.helpers import finance
from taxsystem.api.helpers.owner import get_owner
from taxsystem.api.schema import ErrorSchema, FinanceReportResponse, OwnerSchema
from taxsystem.models.corporation import CorporationOwner

FINANCE_MONTHS_MAX = 24


class FinanceApiEndpoints:
    tags = ["Finance"]

    def __init__(self, api: NinjaAPI):
        @api.get(
            "owner/{owner_id}/manage/finance/",
            response={
                HTTPStatus.OK: FinanceReportResponse,
                HTTPStatus.FORBIDDEN: ErrorSchema,
                HTTPStatus.NOT_FOUND: ErrorSchema,
            },
            summary="Finance report of a corporation or alliance owner",
            tags=self.tags,
        )
        def get_finance_report(request: WSGIRequest, owner_id: int, months: int = 12):
            """
            Income, expenses and taxes of an owner per month, by category and
            by wallet division, plus the state of its tax accounts.

            An alliance owner reports the wallet of its holding corporation,
            but only to users with manage access to that corporation; others
            get the tax figures only (`wallet_visible` false).
            Needs manage access to the owner.

            Args:
                owner_id: EVE corporation or alliance ID of the owner
                months: Number of calendar months, including the current one (1-24)
            """
            perms, owner = get_owner(request, owner_id, manage=True)

            if owner is None:
                return HTTPStatus.NOT_FOUND, {"error": _("Owner not Found.")}

            if perms is False:
                return HTTPStatus.FORBIDDEN, {"error": _("Permission Denied.")}

            months = max(1, min(months, FINANCE_MONTHS_MAX))
            month_starts = finance.get_month_starts(months)
            outstanding, outstanding_accounts = finance.get_finance_outstanding(owner)
            wallet_visible = (
                isinstance(owner, CorporationOwner)
                or CorporationOwner.objects.manage_to(request.user)
                .filter(pk=owner.corporation_id)
                .exists()
            )
            divisions = (
                finance.get_finance_divisions(owner, month_starts[-1])
                if wallet_visible
                else []
            )

            return FinanceReportResponse(
                owner=OwnerSchema(
                    owner_id=owner.eve_id,
                    owner_name=owner.name,
                    owner_type=(
                        "corporation"
                        if isinstance(owner, CorporationOwner)
                        else "alliance"
                    ),
                ),
                wallet_visible=wallet_visible,
                data_since=(
                    finance.get_finance_data_since(owner) if wallet_visible else None
                ),
                total_balance=sum(division.balance for division in divisions),
                months=finance.get_finance_months(
                    owner, month_starts, include_wallet=wallet_visible
                ),
                categories=(
                    finance.get_finance_categories(owner, month_starts[0])
                    if wallet_visible
                    else []
                ),
                divisions=divisions,
                tax_accounts=finance.get_finance_tax_accounts(owner),
                outstanding=outstanding,
                outstanding_accounts=outstanding_accounts,
            )
