# Django
from django.utils import timezone

# Alliance Auth
from allianceauth.groupmanagement.models import Group

# AA TaxSystem
from taxsystem.models.alliance import AllianceAccountHistory
from taxsystem.models.corporation import (
    CorporationAccountHistory,
    CorporationPaymentAccount,
)
from taxsystem.models.helpers.textchoices import (
    AccountHistoryReason,
    AccountHistoryType,
    AccountStatus,
    PaymentRequestStatus,
)
from taxsystem.tests import AuthTestCase
from taxsystem.tests.testdata.factory import (
    AllianceOwnerFactory,
    AllianceTaxAccountFactory,
    CorporationFilterFactory,
    CorporationFilterSetFactory,
    CorporationGroupFactory,
    CorporationJournalFactory,
    CorporationOwnerFactory,
    CorporationPaymentsFactory,
    CorporationTaxAccountFactory,
    DivisionFactory,
    UserMainFactory,
)


def _days_ago(days: int):
    return timezone.now() - timezone.timedelta(days=days)


class TestCorporationAccountHistory(AuthTestCase):
    """Test the account history of corporation tax accounts."""

    def setUp(self):
        super().setUp()
        self.owner = CorporationOwnerFactory(
            user=self.user, tax_amount=1000, tax_period=30
        )

    def _account(self, user=None, **kwargs):
        user = user or UserMainFactory()
        defaults = {
            "name": user.profile.main_character.character_name,
            "owner": self.owner,
            "user": user,
            "status": AccountStatus.ACTIVE,
            "deposit": 1500,
            "last_paid": _days_ago(31),
        }
        defaults.update(kwargs)
        return CorporationTaxAccountFactory(**defaults)

    def test_deduction_should_log_balance_before_and_after(self):
        account = self._account()

        self.owner.update_deadlines(force_refresh=False)

        entry = CorporationAccountHistory.objects.get(account=account)
        self.assertEqual(entry.entry_type, AccountHistoryType.TAX_DEDUCTED)
        self.assertEqual(entry.amount, 1000)
        self.assertEqual(entry.deposit_before, 1500)
        self.assertEqual(entry.deposit_after, 500)
        self.assertIsNone(entry.user)
        account.refresh_from_db()
        self.assertEqual(account.deposit, 500)

    def test_deduction_should_not_log_within_the_period(self):
        account = self._account(last_paid=_days_ago(5))

        self.owner.update_deadlines(force_refresh=False)

        self.assertFalse(CorporationAccountHistory.objects.filter(account=account))

    def test_tax_free_account_should_log_without_deduction(self):
        user = UserMainFactory()
        group = Group.objects.create(name="Tax Free")
        group.user_set.add(user)
        CorporationGroupFactory(owner=self.owner, groups=[group])
        account = self._account(user=user)

        self.owner.update_deadlines(force_refresh=False)

        entry = CorporationAccountHistory.objects.get(account=account)
        self.assertEqual(entry.entry_type, AccountHistoryType.TAX_NOT_DEDUCTED)
        self.assertEqual(entry.reason, AccountHistoryReason.TAX_FREE)
        self.assertEqual(entry.amount, 1000)
        self.assertEqual(entry.deposit_before, 1500)
        self.assertEqual(entry.deposit_after, 1500)
        account.refresh_from_db()
        self.assertEqual(account.deposit, 1500)

    def test_inactive_and_deactivated_accounts_should_log_their_reason(self):
        inactive = self._account(status=AccountStatus.INACTIVE, last_paid=None)
        deactivated = self._account(status=AccountStatus.DEACTIVATED)
        missing = self._account(status=AccountStatus.MISSING)

        self.owner.update_deadlines(force_refresh=False)

        self.assertEqual(
            CorporationAccountHistory.objects.get(account=inactive).reason,
            AccountHistoryReason.INACTIVE,
        )
        self.assertEqual(
            CorporationAccountHistory.objects.get(account=deactivated).reason,
            AccountHistoryReason.DEACTIVATED,
        )
        self.assertFalse(CorporationAccountHistory.objects.filter(account=missing))
        for account in (inactive, deactivated, missing):
            account.refresh_from_db()
            self.assertEqual(account.deposit, 1500)

    def test_not_deducted_entry_should_be_logged_once_per_period(self):
        account = self._account(status=AccountStatus.DEACTIVATED)
        self.owner.update_deadlines(force_refresh=False)
        self.owner.update_deadlines(force_refresh=True)
        self.assertEqual(
            CorporationAccountHistory.objects.filter(account=account).count(), 1
        )

        CorporationAccountHistory.objects.filter(account=account).update(
            date=_days_ago(30)
        )
        self.owner.update_deadlines(force_refresh=True)

        self.assertEqual(
            CorporationAccountHistory.objects.filter(account=account).count(), 2
        )

    def test_not_deducted_should_wait_for_the_period_after_last_paid(self):
        account = self._account(status=AccountStatus.INACTIVE, last_paid=_days_ago(5))

        self.owner.update_deadlines(force_refresh=False)

        self.assertFalse(CorporationAccountHistory.objects.filter(account=account))

    def test_owner_without_tax_should_not_log(self):
        self.owner.tax_amount = 0
        self.owner.save()
        active = self._account()
        inactive = self._account(status=AccountStatus.INACTIVE)

        self.owner.update_deadlines(force_refresh=False)

        self.assertFalse(
            CorporationAccountHistory.objects.filter(account__in=[active, inactive])
        )

    def test_automatic_payment_should_log_credit(self):
        account = self._account(user=self.user, deposit=200, last_paid=_days_ago(5))
        filter_set = CorporationFilterSetFactory(owner=self.owner, enabled=True)
        CorporationFilterFactory(
            filter_set=filter_set,
            filter_type="amount",
            value=1000,
        )
        division = DivisionFactory(corporation=self.owner, division_id=1)
        payment = CorporationPaymentsFactory(
            name=account.name,
            account=account,
            owner=self.owner,
            journal=CorporationJournalFactory(division=division, amount=1000),
            amount=1000,
            request_status=PaymentRequestStatus.PENDING,
        )

        self.owner.update_tax_accounts(force_refresh=False)

        entry = CorporationAccountHistory.objects.get(account=account)
        self.assertEqual(entry.entry_type, AccountHistoryType.PAYMENT_CREDITED)
        self.assertEqual(entry.payment, payment)
        self.assertEqual(entry.deposit_before, 200)
        self.assertEqual(entry.deposit_after, 1200)
        account.refresh_from_db()
        self.assertEqual(account.deposit, 1200)

    def test_reset_should_log_the_cleared_balance(self):
        account = self._account(
            user=self.user, status=AccountStatus.MISSING, deposit=-3000
        )

        self.owner.update_tax_accounts(force_refresh=False)

        entry = CorporationAccountHistory.objects.get(account=account)
        self.assertEqual(entry.entry_type, AccountHistoryType.ACCOUNT_RESET)
        self.assertEqual(entry.amount, 3000)
        self.assertEqual(entry.deposit_before, -3000)
        self.assertEqual(entry.deposit_after, 0)
        self.assertEqual(
            CorporationPaymentAccount.objects.get(pk=account.pk).deposit, 0
        )


class TestAllianceAccountHistory(AuthTestCase):
    """Test the account history of alliance tax accounts."""

    def test_deadlines_should_log_deduction_and_not_deducted(self):
        owner = AllianceOwnerFactory(user=self.user, tax_amount=1000, tax_period=30)
        active = AllianceTaxAccountFactory(
            name="active",
            owner=owner,
            user=self.user,
            status=AccountStatus.ACTIVE,
            deposit=0,
            last_paid=_days_ago(31),
        )
        other = UserMainFactory()
        inactive = AllianceTaxAccountFactory(
            name="inactive",
            owner=owner,
            user=other,
            status=AccountStatus.INACTIVE,
            deposit=0,
            last_paid=None,
        )

        owner.update_deadlines(force_refresh=False)

        entry = AllianceAccountHistory.objects.get(account=active)
        self.assertEqual(entry.entry_type, AccountHistoryType.TAX_DEDUCTED)
        self.assertEqual(entry.deposit_before, 0)
        self.assertEqual(entry.deposit_after, -1000)
        entry = AllianceAccountHistory.objects.get(account=inactive)
        self.assertEqual(entry.entry_type, AccountHistoryType.TAX_NOT_DEDUCTED)
        self.assertEqual(entry.reason, AccountHistoryReason.INACTIVE)
