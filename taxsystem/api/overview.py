# Standard Library
from http import HTTPStatus

# Third Party
from ninja import NinjaAPI

# Django
from django.core.handlers.wsgi import WSGIRequest
from django.utils.translation import gettext as _

# AA TaxSystem
from taxsystem.api import schema
from taxsystem.helpers import eveonline
from taxsystem.models.alliance import AllianceOwner, AlliancePaymentAccount
from taxsystem.models.corporation import CorporationOwner, CorporationPaymentAccount
from taxsystem.models.helpers.textchoices import AccountStatus
from taxsystem.tasks import _needs_payment_notification


def _due_owner_ids(account_model, user) -> set[int]:
    """Return the owner pks where the user's active account needs a payment."""
    return {
        account.owner_id
        for account in account_model.objects.filter(
            user=user, status=AccountStatus.ACTIVE
        ).select_related("owner")
        if _needs_payment_notification(account)
    }


class ApiEndpoints:
    tags = ["Overview"]

    def __init__(self, api: NinjaAPI):
        @api.get(
            "overview/",
            response={
                HTTPStatus.OK: schema.OverviewSchema,
                HTTPStatus.FORBIDDEN: schema.ErrorSchema,
            },
            tags=self.tags,
            summary="Get list of all visible Corporation and Alliance owners",
        )
        def get_overview(request: WSGIRequest):
            user = request.user

            owner_list: list[schema.OwnerOverviewSchema] = []

            # Get visible corporations
            corporations = (
                CorporationOwner.objects.visible_to(user)
                .select_related("eve_corporation")
                .order_by("eve_corporation__corporation_name")
            )
            manageable_corps = set(CorporationOwner.objects.manage_to(user))
            corp_due_ids = _due_owner_ids(CorporationPaymentAccount, user)
            corp_error_ids = set(
                CorporationOwner.objects.filter(
                    ts_corporation_update_status__is_success=False
                ).values_list("eve_corporation__corporation_id", flat=True)
            )
            for corporation in corporations:
                owner_list.append(
                    schema.OwnerOverviewSchema(
                        id=corporation.eve_corporation.corporation_id,
                        name=corporation.eve_corporation.corporation_name,
                        type="corporation",
                        type_display=_("Corporation"),
                        portrait_url=eveonline.get_corporation_logo_url(
                            corporation.eve_corporation.corporation_id,
                            size=64,
                        ),
                        active=corporation.active,
                        open_invoices=corporation.payment_model.objects.get_owner_open_invoices(
                            user=user, owner=corporation
                        ),
                        can_manage=corporation in manageable_corps,
                        has_errors=(
                            corporation.eve_corporation.corporation_id in corp_error_ids
                        ),
                        payment_due=corporation.pk in corp_due_ids,
                    )
                )

            # Get visible alliances
            alliances = (
                AllianceOwner.objects.visible_to(user)
                .select_related("eve_alliance")
                .order_by("eve_alliance__alliance_name")
            )
            manageable_allies = set(AllianceOwner.objects.manage_to(user))
            alliance_due_ids = _due_owner_ids(AlliancePaymentAccount, user)
            alliance_error_ids = set(
                AllianceOwner.objects.filter(
                    ts_alliance_update_status__is_success=False
                ).values_list("eve_alliance__alliance_id", flat=True)
            )
            for alliance in alliances:
                owner_list.append(
                    schema.OwnerOverviewSchema(
                        id=alliance.eve_alliance.alliance_id,
                        name=alliance.eve_alliance.alliance_name,
                        type="alliance",
                        type_display=_("Alliance"),
                        portrait_url=eveonline.get_alliance_logo_url(
                            alliance.eve_alliance.alliance_id,
                            size=64,
                        ),
                        active=alliance.active,
                        open_invoices=alliance.payment_model.objects.get_owner_open_invoices(
                            user=user, owner=alliance
                        ),
                        can_manage=alliance in manageable_allies,
                        has_errors=(
                            alliance.eve_alliance.alliance_id in alliance_error_ids
                        ),
                        payment_due=alliance.pk in alliance_due_ids,
                    )
                )

            return schema.OverviewSchema(
                owners=owner_list,
                total_count=len(owner_list),
            )
