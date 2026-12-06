"""Models for Tax System."""

# Standard Library
from typing import TYPE_CHECKING

# Django
from django.core.validators import MaxValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

# Alliance Auth
from allianceauth.eveonline.models import (
    EveCharacter,
    EveCorporationInfo,
)
from allianceauth.groupmanagement.models import Group
from esi.errors import TokenError
from esi.models import Token

# AA TaxSystem
from taxsystem.managers.corporation_manager import (
    CorporationAccountManager,
    MembersManager,
    PaymentsManager,
)
from taxsystem.managers.owner_manager import (
    CorporationOwnerManager,
    CorporationUpdateStatusManager,
)
from taxsystem.models.base import (
    AccountHistoryBaseModel,
    FilterBaseModel,
    FilterSetBaseModel,
    HistoryBaseModel,
    PaymentAccountBaseModel,
    PaymentsBaseModel,
)
from taxsystem.models.helpers.textchoices import (
    ActionType,
    AdminActions,
    PaymentRequestStatus,
)
from taxsystem.models.helpers.update_manager import (
    CorporationUpdateSection,
    UpdateManagerMixin,
    UpdateSectionResult,
    UpdateStatusBaseModel,
)
from taxsystem.models.wallet import (
    CorporationWalletDivision,
    CorporationWalletJournalEntry,
)
from taxsystem.providers import esi, logger


class CorporationUpdateStatus(UpdateStatusBaseModel):
    """Model representing the update status of a corporation owner in the tax system."""

    owner = models.ForeignKey(
        "CorporationOwner",
        on_delete=models.CASCADE,
        related_name="ts_corporation_update_status",
    )
    section = models.CharField(
        max_length=32, choices=CorporationUpdateSection.choices, db_index=True
    )

    objects: CorporationUpdateStatusManager = CorporationUpdateStatusManager()

    class Meta:
        default_permissions = ()
        unique_together = [("owner", "section")]


class CorporationOwner(UpdateManagerMixin, models.Model):
    """Model representing a corporation owner in the tax system."""

    update_section_class = CorporationUpdateSection
    update_status_model = CorporationUpdateStatus

    if TYPE_CHECKING:
        ts_corporation_groups: models.QuerySet["CorporationGroup"]
        ts_corporation_update_status: models.QuerySet["CorporationUpdateStatus"]
        ts_corporation_payments: PaymentsManager
        ts_corporation_admin_history: models.QuerySet["CorporationAdminHistory"]

    class Meta:
        default_permissions = ()

    objects: CorporationOwnerManager = CorporationOwnerManager()

    name = models.CharField(
        max_length=255,
    )

    eve_corporation = models.OneToOneField(
        EveCorporationInfo, on_delete=models.CASCADE, related_name="+"
    )

    active = models.BooleanField(
        default=True,
        help_text=_("Designates whether this corporation owner is active."),
    )

    tax_amount = models.DecimalField(
        max_digits=16,
        decimal_places=0,
        help_text=_("Tax Amount in ISK that is set for the corporation. Max 16 Digits"),
        default=0,
        validators=[MaxValueValidator(9999999999999999)],
    )

    tax_period = models.PositiveIntegerField(
        help_text=_(
            "Tax Period in days for the corporation. Max 365 days. Default: 30 days"
        ),
        default=30,
        validators=[MaxValueValidator(365)],
    )

    # Not Implemented yet, but will be used to send notifications to members when a tax payment is over due or the deposit is fallen below zero.
    tax_message = models.TextField(
        help_text=_(
            "Message that is sent to corporation members when a tax payment is overdue or the deposit has fallen below zero."
        ),
        blank=True,
        default="Your deposit has fallen to a negative balance. Please settle the outstanding amount immediately to avoid any penalties.",
    )

    def __str__(self):
        return f"{self.name}"

    @property
    def payment_model(self):
        """Return the Payment Model for this owner."""
        return CorporationPayments

    @property
    def payment_history_model(self):
        """Return the Payment History Model for this owner."""
        return CorporationPaymentHistory

    @property
    def admin_log_model(self):
        """Return the Admin History Model for this owner."""
        return CorporationAdminHistory

    @property
    def account_model(self):
        """Return the Tax Account Model for this owner."""
        return CorporationPaymentAccount

    @property
    def account_history_model(self):
        """Return the Account History Model for this owner."""
        return CorporationAccountHistory

    @property
    def filterset_model(self):
        """Return the Filter Set Model for this owner."""
        return CorporationFilterSet

    @property
    def filter_model(self):
        """Return the Filter Model for this owner."""
        return CorporationFilter

    @property
    def group_model(self):
        """Return the Group Model for this owner."""
        return CorporationGroup

    @classmethod
    def get_esi_scopes(cls) -> list[str]:
        """Return list of required ESI scopes to fetch."""
        return [
            # General
            "esi-corporations.read_corporation_membership.v1",
            "esi-corporations.track_members.v1",
            "esi-characters.read_corporation_roles.v1",
            # wallets
            "esi-wallet.read_corporation_wallets.v1",
            "esi-corporations.read_divisions.v1",
        ]

    def get_token(self, scopes, req_roles) -> Token:
        """Get the token for this corporation."""
        if "esi-characters.read_corporation_roles.v1" not in scopes:
            scopes.append("esi-characters.read_corporation_roles.v1")

        char_ids = EveCharacter.objects.filter(
            corporation_id=self.eve_corporation.corporation_id
        ).values("character_id")

        tokens = Token.objects.filter(character_id__in=char_ids).require_scopes(scopes)

        for token in tokens:
            try:
                roles = esi.client.Character.GetCharactersCharacterIdRoles(
                    character_id=token.character_id, token=token
                ).result(force_refresh=True)

                has_roles = False
                for role in roles.roles:
                    if role in req_roles:
                        has_roles = True

                if has_roles:
                    return token
            except TokenError as e:
                logger.error(
                    "Token ID: %s (%s)",
                    token.pk,
                    e,
                )
        return False

    def update_division_names(self, force_refresh: bool) -> UpdateSectionResult:
        """Update the divisions for this corporation."""
        return CorporationWalletDivision.objects.update_or_create_esi_names(
            owner=self, force_refresh=force_refresh
        )

    def update_divisions(self, force_refresh: bool) -> UpdateSectionResult:
        """Update the divisions for this corporation."""
        return CorporationWalletDivision.objects.update_or_create_esi(
            owner=self, force_refresh=force_refresh
        )

    def update_wallet(self, force_refresh: bool) -> UpdateSectionResult:
        """Update the wallet journals for this corporation."""
        return CorporationWalletJournalEntry.objects.update_or_create_esi(
            owner=self, force_refresh=force_refresh
        )

    def update_members(self, force_refresh: bool) -> UpdateSectionResult:
        """Update the members for this corporation.
        Args:
            force_refresh: Force refresh from ESI even if not modified
        Returns:
            UpdateSectionResult object for this section
        """
        return Members.objects.update_or_create_esi(self, force_refresh=force_refresh)

    def update_payments(self, force_refresh: bool) -> UpdateSectionResult:
        """Update the payments for this owner.
        Args:
            force_refresh: Force refresh
        Returns:
            UpdateSectionResult object for this section
        """
        return CorporationPayments.objects.update_or_create_payments(
            owner=self, force_refresh=force_refresh
        )

    def update_tax_accounts(self, force_refresh: bool) -> UpdateSectionResult:
        """Update the tax accounts for this owner.
        Args:
            force_refresh: Force refresh
        Returns:
            UpdateSectionResult object for this section
        """
        return CorporationPaymentAccount.objects.update_or_create_tax_accounts(
            owner=self, force_refresh=force_refresh
        )

    def update_deadlines(self, force_refresh: bool) -> UpdateSectionResult:
        """Update the tax deadlines for this owner.
        Args:
            force_refresh: Force refresh
        Returns:
            UpdateSectionResult object for this section
        """
        return CorporationPaymentAccount.objects.check_payment_deadlines(
            owner=self, force_refresh=force_refresh
        )

    # Abstract properties implementation
    @property
    def eve_id(self) -> int:
        """Return the Eve Corporation ID."""
        return self.eve_corporation.corporation_id

    @property
    def get_update_status(self) -> dict[str, str]:
        """Return a dictionary of update sections and their statuses."""
        update_status = {}
        for section in CorporationUpdateSection.get_sections():
            try:
                status = CorporationUpdateStatus.objects.get(
                    owner=self, section=section
                )
                update_status[section] = {
                    "is_success": status.is_success,
                    "last_update_finished_at": status.last_update_finished_at,
                    "last_run_finished_at": status.last_run_finished_at,
                }
            except CorporationUpdateStatus.DoesNotExist:
                continue
        return update_status


class Members(models.Model):
    """Tax System Member model for app"""

    class Meta:
        default_permissions = ()

    objects: MembersManager = MembersManager()

    class States(models.TextChoices):
        ACTIVE = "active", _("Active")
        MISSING = "missing", _("Missing")
        NOACCOUNT = "noaccount", _("Unregistered")
        IS_ALT = "is_alt", _("is alt")

    character_name = models.CharField(max_length=100, db_index=True)

    character_id = models.PositiveIntegerField(primary_key=True)

    owner = models.ForeignKey(
        CorporationOwner, on_delete=models.CASCADE, related_name="ts_members"
    )

    status = models.CharField(
        _("Status"), max_length=10, choices=States.choices, blank=True, default="active"
    )

    logon = models.DateTimeField(null=True, blank=True)

    logged_off = models.DateTimeField(null=True, blank=True)

    joined = models.DateTimeField(null=True, blank=True)

    notice = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"{self.character_name} - {self.character_id}"

    @property
    def is_active(self) -> bool:
        return self.status == self.States.ACTIVE

    @property
    def is_missing(self) -> bool:
        return self.status == self.States.MISSING

    @property
    def is_noaccount(self) -> bool:
        return self.status == self.States.NOACCOUNT

    @property
    def is_alt(self) -> bool:
        return self.status == self.States.IS_ALT

    @property
    def is_faulty(self) -> bool:
        return self.status in [self.States.MISSING, self.States.NOACCOUNT]


class CorporationPaymentAccount(PaymentAccountBaseModel):
    """Model representing a corporation tax account in the tax system."""

    objects: CorporationAccountManager = CorporationAccountManager()

    class Meta:
        default_permissions = ()
        # pylint: disable=duplicate-code
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "user"],
                name="unique_corporation_payment_account_per_owner_user",
            )
        ]

    owner = models.ForeignKey(
        CorporationOwner,
        on_delete=models.CASCADE,
        related_name="ts_corporation_tax_accounts",
    )

    @property
    def history_model(self):
        """Return the Account History Model for this account."""
        return CorporationAccountHistory

    @property
    def is_main(self) -> bool:
        """Return True if the user's main character belongs to this corporation."""
        main_char = getattr(getattr(self.user, "profile", None), "main_character", None)
        if not main_char:
            return False
        return (
            getattr(main_char, "corporation_id", None)
            == self.owner.eve_corporation.corporation_id
        )

    @property
    # pylint: disable=duplicate-code
    def is_tax_free(self) -> bool:
        """Return True if the account belongs to any tax-free group, is exempt, deactivated or inactive."""
        if self.is_exempt or self.is_deactivated or self.is_inactive:
            return True
        tax_free = (
            self.owner.group_model.objects.filter(
                owner=self.owner, groups__pk__in=self.group_ids
            )
            .values_list("groups__pk", flat=True)
            .distinct()
        )
        return any(group_id in tax_free for group_id in self.group_ids)


class CorporationPayments(PaymentsBaseModel):
    """Model representing payments made by corporation members in the tax system."""

    class Meta:
        default_permissions = ()

    objects: PaymentsManager = PaymentsManager()

    account = models.ForeignKey(
        CorporationPaymentAccount,
        on_delete=models.CASCADE,
        related_name="+",
    )

    owner = models.ForeignKey(
        CorporationOwner,
        on_delete=models.CASCADE,
        related_name="ts_corporation_payments",
        help_text=_("Owner of this payment"),
        null=True,
        blank=True,
    )

    def __str__(self) -> str:
        return f"{self.account.name} - {self.amount} ISK"

    # pylint: disable=duplicate-code
    def transaction_log(
        self, user, comment, new_status, action=""
    ) -> "CorporationPaymentHistory":
        """Return a log entry for the transaction.

        Args:
            user: User performing the action
            comment: Additional message
            new_status: New status after the action
            action: Action performed (optional)
        Returns:
            CorporationPaymentHistory object
        """
        return CorporationPaymentHistory(
            user=user,
            payment=self,
            new_status=new_status,
            action=action,
            comment=comment,
        )


class CorporationFilterSet(FilterSetBaseModel):
    class Meta:
        default_permissions = ()

    owner = models.ForeignKey(
        CorporationOwner,
        on_delete=models.CASCADE,
        related_name="ts_corporation_filter_set",
    )

    def filter(
        self, payments: models.QuerySet[CorporationPayments]
    ) -> models.QuerySet[CorporationPayments]:
        """Apply filters to the given payments queryset."""
        if self.is_active:
            queries = []
            for f in self.ts_corporation_filters.all():
                f: CorporationFilter
                # Generate Q object for each filter
                q = f.get_match_type_filter()
                if q is not None:
                    queries.append(q)

            # If no queries were generated, return empty queryset
            if not queries:
                return CorporationPayments.objects.none()

            # Combine all queries using AND operation
            combined = queries.pop()
            for q in queries:
                combined &= q
            return payments.filter(combined)
        return CorporationPayments.objects.none()

    def __str__(self) -> str:
        return f"Filter Set: {self.name}"


class CorporationFilter(FilterBaseModel):
    class Meta:
        default_permissions = ()

    filter_set = models.ForeignKey(
        CorporationFilterSet,
        on_delete=models.CASCADE,
        related_name="ts_corporation_filters",
    )


class CorporationPaymentHistory(HistoryBaseModel):
    """Model representing the history of actions taken on corporation payments in the tax system."""

    class Meta:
        default_permissions = ()

    # pylint: disable=duplicate-code
    payment = models.ForeignKey(
        CorporationPayments,
        on_delete=models.CASCADE,
        related_name="+",
        verbose_name=_("Payment"),
        help_text=_("Payment that the action was performed on"),
    )

    # pylint: disable=duplicate-code
    new_status = models.CharField(
        max_length=20,
        choices=PaymentRequestStatus.choices,
        verbose_name=_("New Status"),
        help_text=_("New Status of the action"),
    )


class CorporationAdminHistory(HistoryBaseModel):
    """
    Model representing the history of administrative actions taken on owners in the tax system.
    """

    class Meta:
        default_permissions = ()

    # pylint: disable=duplicate-code
    owner = models.ForeignKey(
        CorporationOwner,
        verbose_name=_("Owner"),
        help_text=_("Owner that the action was performed on"),
        on_delete=models.CASCADE,
        related_name="ts_corporation_admin_history",
    )

    target = models.CharField(
        max_length=20,
        choices=ActionType.choices,
        default=ActionType.DEFAULT,
        verbose_name=_("Type"),
        help_text=_("Type of the action"),
    )

    # pylint: disable=duplicate-code
    action = models.CharField(
        max_length=20,
        choices=AdminActions.choices,
        default=AdminActions.DEFAULT,
        verbose_name=_("Action"),
        help_text=_("Action performed"),
    )


class CorporationGroup(models.Model):
    """Model representing a group of corporations in the tax system."""

    class Meta:
        default_permissions = ()

    owner = models.ForeignKey(
        CorporationOwner,
        on_delete=models.CASCADE,
        related_name="ts_corporation_groups",
        verbose_name=_("Owner"),
        help_text=_("Owner of the corporation group"),
    )

    name = models.CharField(
        max_length=255,
        verbose_name=_("Group Name"),
        help_text=_("Name of the corporation group"),
    )

    groups = models.ManyToManyField(
        Group,
        related_name="ts_corporation_aa_groups",
        verbose_name=_("Groups"),
        help_text=_("Groups that will not be taxed"),
    )

    def __str__(self) -> str:
        return f"Corporation Group: {self.name}"


class CorporationAccountHistory(AccountHistoryBaseModel):
    """Model representing the history (ledger) of a corporation tax account."""

    class Meta:
        default_permissions = ()

    account = models.ForeignKey(
        CorporationPaymentAccount,
        on_delete=models.CASCADE,
        related_name="ts_history",
        verbose_name=_("Account"),
    )

    payment = models.ForeignKey(
        CorporationPayments,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("Payment"),
        help_text=_("Payment that caused the entry"),
    )
