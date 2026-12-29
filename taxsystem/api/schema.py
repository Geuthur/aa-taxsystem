# Standard Library
from typing import Literal

# Third Party
from ninja import Schema
from pydantic import field_validator

# Django
from django.utils.timezone import datetime


class ErrorSchema(Schema):
    """Schema for error responses."""

    error: str


class MessageSchema(Schema):
    """Schema for simple success responses."""

    message: str

    @field_validator("message", mode="before")
    @classmethod
    def coerce_message(cls, v):
        return str(v)


class MenuLink(Schema):
    """A navigation link. `link` is relative to the app root unless `is_external` is set."""

    name: str
    link: str
    badge: int | None = None
    is_external: bool = False
    has_errors: bool = False


class MenuSchema(Schema):
    """The navigation menu of the application."""

    left_links: list[MenuLink] = []
    right_links: list[MenuLink] = []


class UserData(Schema):
    """The current user and its main character, as the `UserData` type of aa-geuthur-react expects it.

    `is_admin` is the superuser flag: it unlocks the global update tasks and the
    force refresh of the Administration, which the API restricts to superusers.
    """

    user_id: int
    character_id: int = 0
    character_name: str = ""
    corporation_id: int = 0
    corporation_name: str = ""
    alliance_id: int | None = None
    alliance_name: str | None = None
    portrait: str | None = None
    is_admin: bool = False


class UserSettingsSchema(Schema):
    """User notification preferences."""

    disable_notifications: bool


class UserSettingsUpdateRequest(Schema):
    """Request to update user notification preferences."""

    disable_notifications: bool


class AdminUpdateRequest(Schema):
    """Request to trigger background update tasks."""

    target: Literal["all", "corporation", "alliance"]
    eve_id: int | None = None
    force_refresh: bool = False


class OwnerOverviewSchema(Schema):
    """Overview item for an owner corporation or alliance."""

    id: int
    name: str
    type: Literal["corporation", "alliance"]
    type_display: str
    portrait_url: str
    active: bool
    open_invoices: int
    can_manage: bool
    has_errors: bool = False
    payment_due: bool = False


class OverviewSchema(Schema):
    """List of all visible owners."""

    owners: list[OwnerOverviewSchema]
    total_count: int


class RequestStatusSchema(Schema):
    status: str
    code: str | None = None
    color: str | None = None
    icon: str | None = None
    html: str | None = None


class UpdateStatusSchema(Schema):
    status: dict
    has_errors: bool = False
    status_display: str = "ok"


class OwnerUpdateRequest(Schema):
    force_refresh: bool = False


class OwnerSchema(Schema):
    owner_id: int
    owner_name: str
    owner_type: str | None = None
    owner_portrait: str | None = None


class CharacterSchema(Schema):
    character_id: int
    character_name: str
    character_portrait: str | None = None
    corporation_id: int | None = None
    corporation_name: str | None = None
    alliance_id: int | None = None
    alliance_name: str | None = None
    display: str | None = None


class CorporationSchema(OwnerSchema):
    corporation_id: int
    corporation_name: str
    corporation_portrait: str | None = None
    corporation_ticker: str | None = None


class AllianceSchema(OwnerSchema):
    alliance_id: int
    alliance_name: str
    alliance_logo: str | None = None
    alliance_ticker: str | None = None
    main_corporation_id: int
    main_corporation_name: str | None = None
    main_corporation_ticker: str | None = None


class AccountSchema(CharacterSchema):
    alt_ids: list[int] | None = None


class MembersSchema(Schema):
    character: CharacterSchema
    is_missing: bool
    is_noaccount: bool
    status: str
    joined: datetime | None = None
    open_invoices: int = 0
    is_alt: bool = False
    alts: list[CharacterSchema] = []


class PaymentSchema(Schema):
    payment_id: int
    amount: int
    date: str
    request_status: RequestStatusSchema
    division_name: str
    reason: str
    reviser: str
    is_custom: bool = False
    can_delete: bool = False
    can_approve: bool = False
    can_reject: bool = False
    can_undo: bool = False


class PaymentCorporationSchema(PaymentSchema):
    character: CharacterSchema


class AccountHistorySchema(Schema):
    history_id: int
    date: str
    entry_type: str
    entry_type_label: str
    color: str
    reason: str
    reason_label: str
    amount: int
    deposit_before: int
    deposit_after: int
    payment_id: int | None = None
    performed_by: str
    comment: str


class PaymentSystemSchema(Schema):
    account_id: int | None = None
    account: AccountSchema
    status: str
    deposit: int
    has_paid: bool
    is_tax_free: bool = False
    last_paid: datetime | None = None
    next_due: datetime | None = None
    is_active: bool
    open_invoices: int = 0


class DivisionSchema(Schema):
    name: str
    balance: float


class DashboardDivisionsSchema(Schema):
    divisions: list[DivisionSchema]
    total_balance: float


class PaymentHistorySchema(Schema):
    log_id: int
    reviser: str
    date: str
    action: str
    comment: str
    status: str


class AdminHistorySchema(Schema):
    log_id: int
    user_name: str
    date: str
    target: str
    action: str
    action_display: str
    comment: str


class FilterSetModelSchema(Schema):
    id: int | None = None
    owner_id: int
    name: str
    description: str


class FilterModelSchema(Schema):
    id: int | None = None
    filter_set: FilterSetModelSchema
    filter_type: str
    filter_type_display: str
    match_type: str
    match_type_display: str
    value: str
    value_display: str


class GroupSchema(Schema):
    id: int
    name: str


class GroupManagementSchema(Schema):
    id: int | None = None
    name: str
    groups: list[GroupSchema] | None = None


class TaxAccountSchema(Schema):
    account_id: int
    account_name: str
    account_status: str
    character: CharacterSchema
    payment_pool: int


class PaymentsDetailsResponse(Schema):
    owner: OwnerSchema
    account: TaxAccountSchema
    payment: PaymentSchema
    payment_histories: list[PaymentHistorySchema]


class CreateFilterSetRequest(Schema):
    name: str
    description: str = ""


class CreateFilterRequest(Schema):
    filter_set_id: int
    filter_type: Literal["reason", "amount"]
    match_type: Literal["exact", "contains"]
    value: str


class CreateGroupRequest(Schema):
    name: str
    group_ids: list[int]


class AddPaymentRequest(Schema):
    amount: int
    comment: str


class UserAccountSchema(Schema):
    id: int
    name: str
    owner_id: int
    owner_name: str
    owner_type: str
    owner_logo: str | None = None
    character_id: int | None = None
    character_name: str | None = None
    character_portrait: str | None = None
    status: str
    status_display: str
    deposit: float
    tax_amount: float
    tax_period: int
    has_paid: bool
    is_tax_free: bool = False
    last_paid: str | None = None
    next_due: str | None = None
    joined: str | None = None
    last_login: str | None = None
    notice: str | None = None
    open_invoices: int = 0
    is_main: bool = False


class ActionCommentRequest(Schema):
    comment: str = ""


class PaymentActionRequest(Schema):
    action: Literal["approve", "reject", "undo", "delete"]
    comment: str = ""


class BulkPaymentActionRequest(Schema):
    payment_ids: list[int]
    action: Literal["approve", "reject", "undo", "delete"]
    comment: str = ""


class BulkPaymentActionResponse(Schema):
    success: bool
    processed_count: int
    total_count: int
    message: str


class UpdateOwnerSettingsRequest(Schema):
    tax_amount: float | None = None
    tax_period: int | None = None


class AdministrationTaxOwnerSchema(Schema):
    id: int
    owner_id: int
    owner_type: Literal["corporation", "alliance"]
    name: str
    icon: str | None = None
    ticker: str | None = None
    status: str = "ok"
    is_active: bool = True
    tax_amount: float = 0.0
    tax_period: int = 0
    open_invoices: int = 0
    last_sync: datetime | None = None
    error_message: str | None = None


class AdministrationTaxOwnerUpdateRequest(Schema):
    force_refresh: bool = False


class OwnerSectionSchema(Schema):
    section: str
    section_name: str
    is_success: bool | None = None
    has_token_error: bool = False
    error_message: str | None = None
    last_update_finished_at: str | None = None


class TaxOwnerSettingSchema(Schema):
    id: int
    owner_id: int
    owner_type: Literal["corporation", "alliance"]
    name: str
    icon: str | None = None
    ticker: str | None = None
    status: str = "ok"
    is_active: bool = True
    tax_amount: float = 0.0
    tax_period: int = 0
    open_invoices: int = 0
    last_sync: str | None = None
    error_message: str | None = None
    sections: list[OwnerSectionSchema] = []


class FinanceMonthSchema(Schema):
    """Income and expenses of one calendar month."""

    month: str
    income: float
    expenses: float
    net: float
    tax_collected: float
    tax_due: float


class FinanceCategorySchema(Schema):
    """Income and expenses of one category of wallet journal ref types."""

    category: str
    income: float
    expenses: float


class FinanceDivisionSchema(Schema):
    """Current balance of a wallet division and its result in the report period."""

    name: str
    balance: float
    net: float


class FinanceAccountsBucketSchema(Schema):
    """Number of tax accounts in a state and the sum of their deposits."""

    status: Literal["paid", "unpaid", "tax_free", "inactive"]
    accounts: int
    deposit: float


class FinanceReportResponse(Schema):
    """Finance report of a corporation or alliance owner."""

    owner: OwnerSchema
    wallet_visible: bool = True
    data_since: datetime | None = None
    total_balance: float
    months: list[FinanceMonthSchema]
    categories: list[FinanceCategorySchema]
    divisions: list[FinanceDivisionSchema]
    tax_accounts: list[FinanceAccountsBucketSchema]
    outstanding: float
    outstanding_accounts: int
