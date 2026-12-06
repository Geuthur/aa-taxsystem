"""Models for Tax System."""

# Standard Library
from typing import TYPE_CHECKING

# Django
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _

# Alliance Auth
from allianceauth.authentication.models import User
from allianceauth.groupmanagement.models import AuthGroup

# AA TaxSystem
from taxsystem import app_settings
from taxsystem.models.helpers.textchoices import (
    AccountHistoryReason,
    AccountHistoryType,
    AccountStatus,
    FilterMatchType,
    PaymentActions,
    PaymentRequestStatus,
    PaymentStatus,
)

if TYPE_CHECKING:
    # AA TaxSystem
    from taxsystem.models.wallet import CorporationWalletJournalEntry


class PaymentsBaseModel(models.Model):
    """Basemodel for Payments in Tax System"""

    class Meta:
        abstract = True
        default_permissions = ()

    name = models.CharField(max_length=100)

    entry_id = models.BigIntegerField(null=True, blank=True)

    journal = models.OneToOneField(
        "CorporationWalletJournalEntry",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
    )

    amount = models.DecimalField(max_digits=12, decimal_places=0)

    date = models.DateTimeField(null=True, blank=True)

    reason = models.TextField(null=True, blank=True)

    request_status = models.CharField(
        max_length=16,
        choices=PaymentRequestStatus.choices,
        default=PaymentRequestStatus.PENDING,
        verbose_name=_("Request Status"),
    )

    reviser = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text=_("Reviser that approved or rejected the payment"),
    )

    @property
    def is_automatic(self) -> bool:
        return self.reviser == "System"

    @property
    def is_pending(self) -> bool:
        return self.request_status == PaymentRequestStatus.PENDING

    @property
    def is_needs_approval(self) -> bool:
        return self.request_status == PaymentRequestStatus.NEEDS_APPROVAL

    @property
    def is_approved(self) -> bool:
        return self.request_status == PaymentRequestStatus.APPROVED

    @property
    def is_rejected(self) -> bool:
        return self.request_status == PaymentRequestStatus.REJECTED

    @property
    def character_id(self) -> int:
        """
        Returns Main Character ID or Journal Character ID associated with this payment.

        Returns:
            int: Character ID
        """
        try:
            character_id = self.account.user.profile.main_character.character_id
            return character_id
        except AttributeError:
            return self.journal.first_party_id

    @property
    def division_name(self) -> "CorporationWalletJournalEntry":
        """
        Returns:
            str: The name of the division or "N/A".
        """
        if not self.journal:
            return "N/A"
        return self.journal.division.name

    def get_request_status(self) -> str:
        return self.get_request_status_display()

    @property
    def formatted_payment_date(self) -> str:
        if self.date:
            return timezone.localtime(self.date).strftime("%Y-%m-%d %H:%M:%S")
        return _("No date")


class PaymentAccountBaseModel(models.Model):
    """Basemodel for Payment User Accounts in Tax System"""

    class Meta:
        abstract = True
        default_permissions = ()

    name = models.CharField(
        max_length=100,
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")

    date = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    status = models.CharField(
        max_length=16,
        choices=AccountStatus.choices,
        blank=True,
        default=AccountStatus.ACTIVE,
    )

    deposit = models.DecimalField(
        max_digits=16,
        decimal_places=0,
        default=0,
        help_text=_("Deposit Pool in ISK. Max 16 Digits"),
        validators=[
            MaxValueValidator(9999999999999999),
            MinValueValidator(-9999999999999999),
        ],
    )

    last_paid = models.DateTimeField(null=True, blank=True)

    last_notification = models.DateTimeField(null=True, blank=True)

    notice = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"{self.name} - {self.status} - {self.deposit} ISK - Last Paid: {self.last_paid}"

    def get_payment_status(self) -> str:
        return self.get_status_display()

    @property
    def history_model(self):
        """Return the Account History Model for this account."""
        raise NotImplementedError("history_model must be implemented in subclass")

    # pylint: disable=too-many-arguments
    def history_entry(
        self,
        entry_type: AccountHistoryType,
        amount,
        deposit_before,
        *,
        reason: AccountHistoryReason = AccountHistoryReason.DEFAULT,
        user: User | None = None,
        payment=None,
        comment: str = "",
    ):
        """
        Return an unsaved account history entry for this account.

        The current deposit of the account is used as balance after the entry.
        """
        return self.history_model(
            account=self,
            entry_type=entry_type,
            reason=reason,
            amount=amount,
            deposit_before=deposit_before,
            deposit_after=self.deposit,
            user=user,
            payment=payment,
            comment=comment,
        )

    def get_alt_ids(self) -> list[int]:
        ownerships = self.user.character_ownerships.all()
        # Use prefetched ownerships (with characters) if present, else one query
        if "character_ownerships" in getattr(
            self.user, "_prefetched_objects_cache", {}
        ):
            return [ownership.character.character_id for ownership in ownerships]
        return list(ownerships.values_list("character__character_id", flat=True))

    @property
    def is_active(self) -> bool:
        return self.status == AccountStatus.ACTIVE

    @property
    def is_inactive(self) -> bool:
        return self.status == AccountStatus.INACTIVE

    @property
    def is_deactivated(self) -> bool:
        return self.status == AccountStatus.DEACTIVATED

    @property
    def is_missing(self) -> bool:
        return self.status == AccountStatus.MISSING

    @property
    def is_exempt(self) -> bool:
        """Return True if account is exempt from taxes (e.g. while missing)."""
        return self.is_missing

    @property
    def has_paid(self) -> bool:
        """
        Return True if user has paid for owner or is exempt.

        Returns:
            bool: True if paid, False otherwise.
        """
        if self.is_exempt or self.status in [
            AccountStatus.INACTIVE,
            AccountStatus.DEACTIVATED,
        ]:
            return True

        subclass = getattr(self, "owner", None)
        if not subclass:
            raise NotImplementedError(
                "has_paid property must be implemented in subclass"
            )

        if self.deposit >= self.owner.tax_amount:
            return True
        if self.last_paid and self.deposit >= 0:
            return (timezone.now() - self.last_paid) < timezone.timedelta(
                days=self.owner.tax_period
            )
        return False

    @property
    def next_due(self):
        """
        Return the next due date for owner payment.

        Returns:
            datetime or None: Next due date or None if exempt/inactive/deactivated or never paid.
        """
        subclass = getattr(self, "owner", None)
        if not subclass:
            raise NotImplementedError(
                "has_paid property must be implemented in subclass"
            )

        if self.is_exempt or self.status in [
            AccountStatus.INACTIVE,
            AccountStatus.DEACTIVATED,
        ]:
            return None
        if self.last_paid:
            return self.last_paid + timezone.timedelta(days=self.owner.tax_period)
        return None

    @property
    def has_notified(self) -> bool:
        """
        Return True if user has been notified about upcoming payment deadline.

        Returns:
            bool: True if notified, False otherwise.
        """
        subclass = getattr(self, "owner", None)
        if not subclass:
            raise NotImplementedError(
                "has_notified property must be implemented in subclass"
            )

        # If the user has never been notified, return False
        if self.last_notification is None:
            return False

        # If the last notification was sent more than 1 day ago, consider it as not notified
        if (
            self.last_notification is None
            or timezone.now() - self.last_notification
            >= timezone.timedelta(
                days=app_settings.TAXSYSTEM_NOTIFICATION_EXPIRATION_DAYS
            )
        ):
            return False
        return True

    def has_paid_icon(self, badge=False, text=False) -> str:
        """
        Return the HTML icon for has_paid.

        Returns:
            str: HTML icon string.
        """
        color = "success" if self.has_paid else "danger"

        if self.has_paid:
            html = f"<i class='fas fa-check' title='{PaymentStatus('paid').label}' data-bs-tooltip='aa-taxsystem'></i>"
        else:
            html = f"<i class='fas fa-times' title='{PaymentStatus('unpaid').label}' data-bs-tooltip='aa-taxsystem'></i>"

        if text:
            html += f" {PaymentStatus('paid').label if self.has_paid else PaymentStatus('unpaid').label}"

        if badge:
            html = mark_safe(f"<span class='badge bg-{color}'>{html}</span>")
        return html

    @property
    def group_ids(self):
        """Return a list of group IDs the account belongs to."""
        return (
            AuthGroup.objects.filter(group__user=self.user)
            .values_list("pk", flat=True)
            .distinct()
        )


class FilterBaseModel(models.Model):
    class Meta:
        abstract = True
        default_permissions = ()

    class FilterType(models.TextChoices):
        REASON = "reason", _("Reason")
        AMOUNT = "amount", _("Amount")

    filter_type = models.CharField(max_length=20, choices=FilterType.choices)
    match_type = models.CharField(
        max_length=20,
        choices=FilterMatchType.choices,
        default=FilterMatchType.EXACT,
    )
    value = models.CharField(max_length=255, unique=True)

    def get_match_type_filter(self) -> models.Q:
        """
        Generate a Q object based on the filter type and match type.

        Returns:
            models.Q: The generated Q object for filtering.
        """
        if self.match_type == FilterMatchType.CONTAINS:
            return models.Q(**{f"{self.filter_type}__icontains": self.value})
        return models.Q(**{self.filter_type: self.value})

    def __str__(self) -> str:
        return f"Filter: {self.filter_type}({self.match_type}) = {self.value}"


class FilterSetBaseModel(models.Model):
    class Meta:
        abstract = True
        default_permissions = ()

    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=255, blank=True)
    enabled = models.BooleanField(default=True)

    def __str__(self):
        return self.name

    @property
    def is_active(self) -> bool:
        return self.enabled

    @property
    def is_active_html(self) -> mark_safe:
        if self.enabled:
            return mark_safe('<i class="fa-solid fa-check"></i>')
        return mark_safe('<i class="fa-solid fa-times"></i>')

    def filter(
        self, payments: models.QuerySet  # pylint: disable=unused-argument
    ) -> models.QuerySet:
        raise NotImplementedError("Create filter method")


class HistoryBaseModel(models.Model):
    """Basemodel for Payments History"""

    class Meta:
        abstract = True
        default_permissions = ()

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="+",
        verbose_name=_("User"),
        help_text=_("User that performed the action"),
    )

    date = models.DateTimeField(
        default=timezone.now,
        verbose_name=_("Date"),
        help_text=_("Date of the action"),
    )

    action = models.CharField(
        max_length=20,
        choices=PaymentActions.choices,
        default=PaymentActions.DEFAULT,
        verbose_name=_("Action"),
        help_text=_("Action performed"),
    )

    comment = models.TextField(
        blank=True,
        default="",
        verbose_name=_("Comment"),
        help_text=_("Comment of the action"),
    )

    def __str__(self):
        return f"{self.date}: {self.user} - {self.action} - {self.comment}"


class AccountHistoryBaseModel(models.Model):
    """
    Basemodel for the Account History (ledger of a tax account).

    Every change of the deposit (tax deduction, credited or reversed payment,
    reset) is logged with the balance before and after. Due taxes that were
    not deducted (tax-free group, inactive or deactivated account) are logged
    without changing the balance.
    """

    class Meta:
        abstract = True
        default_permissions = ()

    date = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        verbose_name=_("Date"),
    )

    entry_type = models.CharField(
        max_length=20,
        choices=AccountHistoryType.choices,
        verbose_name=_("Type"),
    )

    reason = models.CharField(
        max_length=20,
        choices=AccountHistoryReason.choices,
        blank=True,
        default=AccountHistoryReason.DEFAULT,
        verbose_name=_("Reason"),
        help_text=_("Reason why a due tax was not deducted"),
    )

    amount = models.DecimalField(
        max_digits=16,
        decimal_places=0,
        verbose_name=_("Amount"),
        help_text=_("Amount in ISK (always positive, the type defines the direction)"),
    )

    deposit_before = models.DecimalField(
        max_digits=16,
        decimal_places=0,
        verbose_name=_("Balance before"),
    )

    deposit_after = models.DecimalField(
        max_digits=16,
        decimal_places=0,
        verbose_name=_("Balance after"),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("User"),
        help_text=_("User that performed the action, empty for the system"),
    )

    comment = models.TextField(
        blank=True,
        default="",
        verbose_name=_("Comment"),
    )

    def __str__(self):
        return (
            f"{self.date}: {self.entry_type} {self.amount} ISK "
            f"({self.deposit_before} -> {self.deposit_after})"
        )
