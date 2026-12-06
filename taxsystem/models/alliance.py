"""Models for Tax System."""

# Django
from django.core.validators import MaxValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

# Alliance Auth
from allianceauth.eveonline.models import (
    EveAllianceInfo,
)
from allianceauth.groupmanagement.models import Group

# AA TaxSystem
from taxsystem.managers.alliance_manager import (
    AlliancePaymentAccountManager,
    AlliancePaymentManager,
)
from taxsystem.managers.owner_manager import (
    AllianceOwnerManager,
    AllianceUpdateStatusManager,
)
from taxsystem.models.base import (
    AccountHistoryBaseModel,
    FilterBaseModel,
    FilterSetBaseModel,
    HistoryBaseModel,
    PaymentAccountBaseModel,
    PaymentsBaseModel,
)
from taxsystem.models.corporation import CorporationOwner
from taxsystem.models.helpers.textchoices import (
    ActionType,
    AdminActions,
    PaymentRequestStatus,
)
from taxsystem.models.helpers.update_manager import (
    AllianceUpdateSection,
    UpdateManagerMixin,
    UpdateSectionResult,
    UpdateStatusBaseModel,
)


class AllianceUpdateStatus(UpdateStatusBaseModel):
    """Model representing the update status of an alliance owner in the tax system."""

    owner = models.ForeignKey(
        "AllianceOwner",
        on_delete=models.CASCADE,
        related_name="ts_alliance_update_status",
    )

    section = models.CharField(
        max_length=32, choices=AllianceUpdateSection.choices, db_index=True
    )

    objects: AllianceUpdateStatusManager = AllianceUpdateStatusManager()

    class Meta:
        default_permissions = ()
        unique_together = [("owner", "section")]

    def __str__(self) -> str:
        return f"{self.owner.name} - {self.section}"


class AllianceOwner(UpdateManagerMixin, models.Model):
    """Model representing an alliance owner in the tax system."""

    update_section_class = AllianceUpdateSection
    update_status_model = AllianceUpdateStatus

    class Meta:
        default_permissions = ()

    objects: AllianceOwnerManager = AllianceOwnerManager()

    name = models.CharField(
        max_length=255,
    )

    eve_alliance = models.OneToOneField(
        EveAllianceInfo,
        on_delete=models.CASCADE,
        related_name="+",
    )

    corporation = models.ForeignKey(
        CorporationOwner,
        on_delete=models.PROTECT,
        related_name="+",
        help_text=_("The corporation that owns this alliance tax system."),
    )

    active = models.BooleanField(
        default=True,
        help_text=_("Designates whether this alliance owner is active."),
    )

    tax_amount = models.DecimalField(
        max_digits=16,
        decimal_places=0,
        help_text=_("Tax Amount in ISK that is set for the alliance. Max 16 Digits"),
        default=0,
        validators=[MaxValueValidator(9999999999999999)],
    )

    tax_period = models.PositiveIntegerField(
        help_text=_(
            "Tax Period in days for the alliance. Max 365 days. Default: 30 days"
        ),
        default=30,
        validators=[MaxValueValidator(365)],
    )

    # Not Implemented yet, but will be used to send notifications to members when a tax payment is over due or the deposit is fallen below zero.
    tax_message = models.TextField(
        help_text=_(
            "Message that is sent to alliance members when a tax payment is overdue or the deposit has fallen below zero."
        ),
        blank=True,
        default="Your deposit has fallen to a negative balance. Please settle the outstanding amount immediately to avoid any penalties.",
    )

    def __str__(self) -> str:
        return f"{self.eve_alliance.alliance_name}"

    @property
    def eve_id(self) -> int:
        """Return the Eve Alliance ID."""
        return self.eve_alliance.alliance_id

    def update_payments(self, force_refresh: bool) -> UpdateSectionResult:
        """Update the payments for this owner.
        Args:
            force_refresh: Force refresh
        Returns:
            UpdateSectionResult object for this section
        """
        return AlliancePayments.objects.update_or_create_payments(
            owner=self, force_refresh=force_refresh
        )

    def update_tax_accounts(self, force_refresh: bool) -> UpdateSectionResult:
        """Update the tax accounts for this owner.
        Args:
            force_refresh: Force refresh
        Returns:
            UpdateSectionResult object for this section
        """
        return AlliancePaymentAccount.objects.update_or_create_tax_accounts(
            owner=self, force_refresh=force_refresh
        )

    def update_deadlines(self, force_refresh: bool) -> UpdateSectionResult:
        """Update the tax deadlines for this owner.
        Args:
            force_refresh: Force refresh
        Returns:
            UpdateSectionResult object for this section
        """
        return AlliancePaymentAccount.objects.check_payment_deadlines(
            owner=self, force_refresh=force_refresh
        )

    @property
    def payment_model(self):
        """Return the Payment Model for this owner."""
        return AlliancePayments

    @property
    def payment_history_model(self):
        """Return the Payment History Model for this owner."""
        return AlliancePaymentHistory

    @property
    def admin_log_model(self):
        """Return the Admin History Model for this owner."""
        return AllianceAdminHistory

    @property
    def account_model(self):
        """Return the Tax Account Model for this owner."""
        return AlliancePaymentAccount

    @property
    def account_history_model(self):
        """Return the Account History Model for this owner."""
        return AllianceAccountHistory

    @property
    def filterset_model(self):
        """Return the Filter Set Model for this owner."""
        return AllianceFilterSet

    @property
    def filter_model(self):
        """Return the Filter Model for this owner."""
        return AllianceFilter

    @property
    def group_model(self):
        """Return the Group Model for this owner."""
        return AllianceGroup

    @property
    def get_update_status(self) -> dict[str, str]:
        """Return a dictionary of update sections and their statuses."""
        update_status = {}
        for section in AllianceUpdateSection.get_sections():
            try:
                status = AllianceUpdateStatus.objects.get(owner=self, section=section)
                update_status[section] = {
                    "is_success": status.is_success,
                    "last_update_finished_at": status.last_update_finished_at,
                    "last_run_finished_at": status.last_run_finished_at,
                }
            except AllianceUpdateStatus.DoesNotExist:
                continue
        return update_status


class AlliancePaymentAccount(PaymentAccountBaseModel):
    """Model representing an alliance tax account in the tax system."""

    objects: AlliancePaymentAccountManager = AlliancePaymentAccountManager()

    class Meta:
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "user"],
                name="unique_alliance_payment_account_per_owner_user",
            )
        ]

    owner = models.ForeignKey(
        AllianceOwner,
        on_delete=models.CASCADE,
        related_name="ts_alliance_tax_accounts",
    )

    @property
    def history_model(self):
        """Return the Account History Model for this account."""
        return AllianceAccountHistory

    @property
    def is_main(self) -> bool:
        """Return True if the user's main character belongs to this alliance."""
        main_char = getattr(getattr(self.user, "profile", None), "main_character", None)
        if not main_char:
            return False
        return (
            getattr(main_char, "alliance_id", None)
            == self.owner.eve_alliance.alliance_id
        )

    @property
    def is_tax_free(self) -> bool:
        """Return True if the account belongs to any tax-free group, is exempt, or is inactive."""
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


class AlliancePayments(PaymentsBaseModel):
    """Model representing payments made by alliance members in the tax system."""

    objects: AlliancePaymentManager = AlliancePaymentManager()

    class Meta:
        default_permissions = ()

    account = models.ForeignKey(
        AlliancePaymentAccount,
        on_delete=models.CASCADE,
        related_name="+",
    )

    owner = models.ForeignKey(
        AllianceOwner,
        on_delete=models.CASCADE,
        related_name="ts_alliance_payments",
        help_text=_("Owner of this payment"),
        null=True,
        blank=True,
    )

    def __str__(self) -> str:
        return f"{self.account.name} - {self.amount} ISK"

    def transaction_log(
        self, user, comment, new_status, action=""
    ) -> "AlliancePaymentHistory":
        """Return a log entry for the transaction.

        Args:
            user: User performing the action
            comment: Additional message
            new_status: New status after the action
            action: Action performed (optional)
        Returns:
            AlliancePaymentHistory object
        """
        return AlliancePaymentHistory(
            user=user,
            payment=self,
            new_status=new_status,
            action=action,
            comment=comment,
        )


class AllianceFilterSet(FilterSetBaseModel):
    owner = models.ForeignKey(
        AllianceOwner,
        on_delete=models.CASCADE,
        related_name="ts_alliance_filter_set",
    )

    def filter(
        self, payments: models.QuerySet[AlliancePayments]
    ) -> models.QuerySet[AlliancePayments]:
        """Apply filters to the given payments queryset."""
        if self.is_active:
            queries = []
            for f in self.ts_alliance_filters.all():
                f: AllianceFilter
                # Generate Q object for each filter
                q = f.get_match_type_filter()
                if q is not None:
                    queries.append(q)

            # If no queries were generated, return empty queryset
            if not queries:
                return AlliancePayments.objects.none()

            # Combine all queries using AND operation
            combined = queries.pop()
            for q in queries:
                combined &= q
            return payments.filter(combined)
        return AlliancePayments.objects.none()

    def __str__(self) -> str:
        return f"Filter Set: {self.name}"


class AllianceFilter(FilterBaseModel):
    class Meta:
        default_permissions = ()

    filter_set = models.ForeignKey(
        AllianceFilterSet,
        on_delete=models.CASCADE,
        related_name="ts_alliance_filters",
    )


class AlliancePaymentHistory(HistoryBaseModel):
    """Model representing the history of actions taken on alliance payments in the tax system."""

    class Meta:
        default_permissions = ()

    # pylint: disable=duplicate-code
    payment = models.ForeignKey(
        AlliancePayments,
        on_delete=models.CASCADE,
        related_name="+",
        verbose_name=_("Payment"),
        help_text=_("Payment that the action was performed on"),
    )
    # pylint: enable=duplicate-code
    new_status = models.CharField(
        max_length=20,
        choices=PaymentRequestStatus.choices,
        verbose_name=_("New Status"),
        help_text=_("New Status of the action"),
    )


class AllianceAdminHistory(HistoryBaseModel):
    """
    Model representing the history of administrative actions taken on owners in the tax system.
    """

    class Meta:
        default_permissions = ()

    owner = models.ForeignKey(
        AllianceOwner,
        verbose_name=_("Owner"),
        help_text=_("Owner that the action was performed on"),
        on_delete=models.CASCADE,
        related_name="ts_alliance_admin_history",
    )

    target = models.CharField(
        max_length=20,
        choices=ActionType.choices,
        default=ActionType.DEFAULT,
        verbose_name=_("Type"),
        help_text=_("Type of the action"),
    )

    action = models.CharField(
        max_length=20,
        choices=AdminActions.choices,
        default=AdminActions.DEFAULT,
        verbose_name=_("Action"),
        help_text=_("Action performed"),
    )


class AllianceGroup(models.Model):
    """Model representing a group of alliances in the tax system."""

    class Meta:
        default_permissions = ()

    owner = models.ForeignKey(
        AllianceOwner,
        on_delete=models.CASCADE,
        related_name="ts_alliance_groups",
        verbose_name=_("Owner"),
        help_text=_("Owner of the alliance group"),
    )

    name = models.CharField(
        max_length=255,
        verbose_name=_("Group Name"),
        help_text=_("Name of the alliance group"),
    )

    groups = models.ManyToManyField(
        Group,
        related_name="ts_alliance_aa_groups",
        verbose_name=_("Groups"),
        help_text=_("Groups that will not be taxed"),
    )

    def __str__(self) -> str:
        return f"Alliance Group: {self.name}"


class AllianceAccountHistory(AccountHistoryBaseModel):
    """Model representing the history (ledger) of a alliance tax account."""

    class Meta:
        default_permissions = ()

    account = models.ForeignKey(
        AlliancePaymentAccount,
        on_delete=models.CASCADE,
        related_name="ts_history",
        verbose_name=_("Account"),
    )

    payment = models.ForeignKey(
        AlliancePayments,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("Payment"),
        help_text=_("Payment that caused the entry"),
    )
