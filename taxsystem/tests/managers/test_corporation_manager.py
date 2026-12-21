# Standard Library
from http import HTTPStatus
from unittest.mock import patch

# Third Party
import pook

# Django
from django.db import IntegrityError, connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

# Alliance Auth
from allianceauth.groupmanagement.models import AuthGroup, Group

# Alliance Auth (External Libs)
from evesde_factory.allianceauth import EveCharacterFactory
from evesde_factory.utils import add_character_to_user

# AA TaxSystem
from taxsystem.models.corporation import (
    CorporationFilter,
    CorporationPaymentAccount,
    CorporationPayments,
    Members,
)
from taxsystem.models.helpers.textchoices import AccountStatus, PaymentRequestStatus
from taxsystem.tests import AuthTestCase
from taxsystem.tests.testdata.factory import (
    CorporationFilterFactory,
    CorporationFilterSetFactory,
    CorporationGroupFactory,
    CorporationJournalFactory,
    CorporationOwnerFactory,
    CorporationPaymentsFactory,
    CorporationTaxAccountFactory,
    DivisionFactory,
    MembersFactory,
    UserMainFactory,
)

MODULE_PATH = "taxsystem.managers.corporation_manager"


class TestCorporationManager(AuthTestCase):
    """Test Corporation Managers."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user_character = cls.user.profile.main_character

        cls.audit = CorporationOwnerFactory(user=cls.user)

        cls.filter_set = CorporationFilterSetFactory(
            owner=cls.audit,
            name="100m",
            description="Filter for payments over 100m",
        )

        cls.filter_amount = CorporationFilterFactory(
            filter_set=cls.filter_set,
            filter_type=CorporationFilter.FilterType.AMOUNT,
            value=1000,
        )

        cls.division = DivisionFactory(
            corporation=cls.audit,
            division_id=1,
            name="Main Division",
            balance=1000000,
        )

    def test_update_tax_account(self):
        """
        Test updating corporation tax accounts payments.
        This test should change 2 Payments in the payment system depending on the given filters.

        Results:
            1. Approve a payment as APPROVED depending to the filter.
            2. Mark a payment as NEEDS_APPROVAL.
        """
        # Test Data
        tax_account = CorporationTaxAccountFactory(
            name=self.user_character.character_name,
            owner=self.audit,
            user=self.user,
            status=AccountStatus.ACTIVE,
            deposit=0,
            last_paid=(timezone.now() - timezone.timedelta(days=30)),
        )

        journal_entry = CorporationJournalFactory(
            division=self.division,
            amount=1000,
        )

        journal_entry2 = CorporationJournalFactory(
            division=self.division,
            amount=6000,
        )

        # Approved Payment
        CorporationPaymentsFactory(
            name=self.user_character.character_name,
            account=tax_account,
            owner=self.audit,
            journal=journal_entry,
            amount=1000,
            date=timezone.datetime(2025, 1, 1, 12, 0, 0),
            request_status=PaymentRequestStatus.PENDING,
        )

        # Needs Approval Payment
        CorporationPaymentsFactory(
            name=self.user_character.character_name,
            account=tax_account,
            owner=self.audit,
            journal=journal_entry2,
            amount=6000,
            date=timezone.datetime(2025, 1, 1, 14, 0, 0),
            request_status=PaymentRequestStatus.PENDING,
        )

        # Test Action
        self.audit.update_tax_accounts(force_refresh=False)

        # Expected Results
        self.assertSetEqual(
            set(
                self.audit.ts_corporation_payments.values_list(
                    "journal__entry_id", flat=True
                )
            ),
            {journal_entry.entry_id, journal_entry2.entry_id},
        )
        obj = self.audit.ts_corporation_payments.get(
            journal__entry_id=journal_entry.entry_id
        )
        self.assertEqual(obj.amount, 1000)
        self.assertEqual(obj.request_status, PaymentRequestStatus.APPROVED)

        obj = self.audit.ts_corporation_payments.get(
            journal__entry_id=journal_entry2.entry_id
        )
        self.assertEqual(obj.amount, 6000)
        self.assertEqual(obj.request_status, PaymentRequestStatus.NEEDS_APPROVAL)

    @patch(f"{MODULE_PATH}.logger")
    def test_update_tax_accounts_mark_as_missing(self, mock_logger):
        """Test should mark tax account as missing.

        Results:
            1. Mark a tax account as MISSING when the user is no longer in the corporation.
        """
        # Test Data
        missing_user = UserMainFactory()
        missing_user_character = missing_user.profile.main_character
        tax_account = CorporationTaxAccountFactory(
            name=missing_user_character.character_name,
            owner=self.audit,
            user=missing_user,
            status=AccountStatus.ACTIVE,
            deposit=0,
            last_paid=(timezone.now() - timezone.timedelta(days=30)),
        )

        # Test Action
        self.audit.update_tax_accounts(force_refresh=False)

        # Expected Results
        tax_account = CorporationPaymentAccount.objects.get(user=missing_user)
        self.assertEqual(tax_account.status, AccountStatus.MISSING)
        mock_logger.info.assert_any_call(
            "Marked Tax Account %s as MISSING",
            tax_account.name,
        )

    @patch(f"{MODULE_PATH}.logger")
    def test_update_tax_accounts_mark_as_missing_when_user_moved_corporation(
        self, mock_logger
    ):
        """
        Test should mark tax account as missing in old corporation and keep separate account in new corporation.

        Results:
            1. Old corporation account is marked as MISSING (exempt).
            2. New corporation gets its own independent account for the user.
        """
        # Test Data
        missing_user = UserMainFactory()
        missing_user_character = missing_user.profile.main_character
        audit_2 = CorporationOwnerFactory(user=missing_user)
        CorporationTaxAccountFactory(
            name=missing_user_character.character_name,
            owner=self.audit,
            user=missing_user,
            status=AccountStatus.ACTIVE,
            deposit=0,
            last_paid=(timezone.now() - timezone.timedelta(days=30)),
        )

        # Test Action
        self.audit.update_tax_accounts(force_refresh=False)
        audit_2.update_tax_accounts(force_refresh=False)

        # Expected Results
        old_acc = CorporationPaymentAccount.objects.get(
            owner=self.audit, user=missing_user
        )
        self.assertEqual(old_acc.status, AccountStatus.MISSING)
        self.assertTrue(old_acc.is_exempt)
        self.assertTrue(old_acc.is_tax_free)

        new_acc = CorporationPaymentAccount.objects.get(
            owner=audit_2, user=missing_user
        )
        self.assertEqual(new_acc.status, AccountStatus.ACTIVE)
        self.assertEqual(new_acc.owner, audit_2)

    def test_unique_constraint_prevents_duplicate_account_in_same_corporation(self):
        """Test that a user cannot have two accounts in the same corporation."""
        # Test Data
        user = UserMainFactory()

        # Test Action & Expected Result
        CorporationTaxAccountFactory(owner=self.audit, user=user)
        with self.assertRaises(IntegrityError):
            CorporationPaymentAccount.objects.create(
                name="Duplicate",
                owner=self.audit,
                user=user,
                status=AccountStatus.ACTIVE,
            )

    def test_user_can_have_distinct_accounts_in_multiple_corporations(self):
        """Test that a user can have independent accounts in different corporations."""
        # Test Data
        user = UserMainFactory()
        audit_2 = CorporationOwnerFactory()

        # Test Action
        acc1 = CorporationTaxAccountFactory(owner=self.audit, user=user, deposit=500)
        acc2 = CorporationTaxAccountFactory(owner=audit_2, user=user, deposit=1200)

        # Expected Results
        self.assertEqual(CorporationPaymentAccount.objects.filter(user=user).count(), 2)
        self.assertEqual(acc1.owner, self.audit)
        self.assertEqual(acc2.owner, audit_2)
        self.assertEqual(acc1.deposit, 500)
        self.assertEqual(acc2.deposit, 1200)

    def test_user_with_only_alt_in_corporation_should_receive_inactive_account(self):
        """Test that a user with only alt characters in a corporation gets an INACTIVE account."""
        # Test Data
        other_user = UserMainFactory()
        alt_char = EveCharacterFactory(corporation=self.audit.eve_corporation)
        add_character_to_user(user=other_user, character=alt_char, is_main=False)

        # Test Action
        self.audit.update_tax_accounts(force_refresh=False)

        # Expected Results
        account = CorporationPaymentAccount.objects.get(
            owner=self.audit, user=other_user
        )
        self.assertEqual(account.status, AccountStatus.INACTIVE)
        self.assertFalse(account.is_main)
        self.assertTrue(account.is_tax_free)
        self.assertTrue(account.has_paid)

    def test_user_changing_main_to_corporation_should_activate_account(self):
        """Test that changing user main character to this corporation activates an INACTIVE account."""
        # Test Data
        user = UserMainFactory()
        alt_char = EveCharacterFactory(corporation=self.audit.eve_corporation)
        add_character_to_user(user=user, character=alt_char, is_main=False)
        self.audit.update_tax_accounts(force_refresh=False)
        account = CorporationPaymentAccount.objects.get(owner=self.audit, user=user)
        self.assertEqual(account.status, AccountStatus.INACTIVE)

        # Test Action
        user.profile.main_character = alt_char
        user.profile.save()
        self.audit.update_tax_accounts(force_refresh=False)

        # Expected Results
        account.refresh_from_db()
        self.assertEqual(account.status, AccountStatus.ACTIVE)
        self.assertTrue(account.is_main)
        self.assertIsNotNone(account.last_paid)
        self.assertTrue(account.has_paid)

    def test_new_member_should_start_with_a_free_first_period(self):
        """
        Test that a new member counts as paid before the first deadlines run.

        Results:
            - The new ACTIVE account has last_paid set, is paid and has a next due date.
        """
        # Test Data
        user = UserMainFactory()
        char = EveCharacterFactory(corporation=self.audit.eve_corporation)
        add_character_to_user(user=user, character=char, is_main=True)

        # Test Action
        self.audit.update_tax_accounts(force_refresh=False)

        # Expected Results
        account = CorporationPaymentAccount.objects.get(owner=self.audit, user=user)
        self.assertEqual(account.status, AccountStatus.ACTIVE)
        self.assertIsNotNone(account.last_paid)
        self.assertTrue(account.has_paid)
        self.assertEqual(
            account.next_due,
            account.last_paid + timezone.timedelta(days=self.audit.tax_period),
        )

    @patch(f"{MODULE_PATH}.logger")
    def test_update_tax_accounts_reset_a_returning_user(self, mock_logger):
        """
        Test should reset a tax account after a user returning to previous corporation.

        Results:
            1. Reset a tax account when the user was missing and has returned to the previous corporation.
        """
        # Test Data
        tax_account = CorporationTaxAccountFactory(
            name=self.user_character.character_name,
            owner=self.audit,
            user=self.user,
            status=AccountStatus.MISSING,
            deposit=10000,
            last_paid=(timezone.now() - timezone.timedelta(days=30)),
        )

        # Test Action
        self.audit.update_tax_accounts(force_refresh=False)

        # Expected Results
        tax_account = CorporationPaymentAccount.objects.get(user=self.user)
        self.assertEqual(tax_account.deposit, 0)
        self.assertEqual(tax_account.status, AccountStatus.ACTIVE)
        self.assertEqual(tax_account.owner, self.audit)
        self.assertTrue(tax_account.has_paid)
        self.assertGreater(
            tax_account.last_paid, timezone.now() - timezone.timedelta(days=1)
        )
        mock_logger.info.assert_any_call(
            "Reset Tax Account %s",
            tax_account.name,
        )

    def test_payment_deadlines(self):
        """
        Test payment deadlines processing for corporation tax accounts.
        This test should process the payment deadlines for corporation tax accounts, deducting the tax amount from the deposit.

        Results:
            1. Tax Account deposit is reduced by the tax amount on payment deadlines.
            2. New users within the free period are not charged.
        """
        # Test Data
        self.audit.tax_amount = 1000
        tax_account = CorporationTaxAccountFactory(
            name=self.user_character.character_name,
            owner=self.audit,
            user=self.user,
            status=AccountStatus.ACTIVE,
            deposit=1000,
            last_paid=(timezone.now() - timezone.timedelta(days=60)),
        )

        new_user = UserMainFactory()
        # 1 Month is free for new users
        tax_account_2 = CorporationTaxAccountFactory(
            name=new_user.profile.main_character.character_name,
            owner=self.audit,
            user=new_user,
            status=AccountStatus.ACTIVE,
            deposit=1000,
            last_paid=None,
        )

        tax_free_user = UserMainFactory()
        # Tax Free Account
        test_group = Group.objects.create(name="Test Group")
        test_group.user_set.add(tax_free_user)
        CorporationGroupFactory(owner=self.audit, groups=[test_group])
        tax_account_3 = CorporationTaxAccountFactory(
            name=tax_free_user.profile.main_character.character_name,
            owner=self.audit,
            user=tax_free_user,
            status=AccountStatus.ACTIVE,
            deposit=1000,
            last_paid=(timezone.now() - timezone.timedelta(days=60)),
        )

        # Test Action
        self.audit.update_deadlines(force_refresh=False)

        # Expected Results
        tax_account = CorporationPaymentAccount.objects.get(user=self.user)
        self.assertEqual(tax_account.deposit, 0)
        tax_account_2 = CorporationPaymentAccount.objects.get(user=new_user)
        self.assertEqual(tax_account_2.deposit, 1000)
        tax_account_3 = CorporationPaymentAccount.objects.get(name=tax_account_3.name)
        self.assertEqual(tax_account_3.deposit, 1000)

    @patch(MODULE_PATH + ".EveEntity.objects.bulk_resolve_names")
    @patch(MODULE_PATH + ".logger")
    @pook.on
    def test_update_members(self, mock_logger, mock_bulk_resolve):
        """
        Test update corporation members.
        This test should update or create corporation members based on ESI data.

        Results:
            1. Existing member is updated.
            2. New members are created based on ESI data.
            3. Missing members are identified.

            2 New Members created, 1 Existing updated, 1 Missing
        """
        # Test Data
        MembersFactory(
            owner=self.audit,
            character_id=1001,
            character_name="Member 1",
            status=Members.States.ACTIVE,
        )

        MembersFactory(
            owner=self.audit,
            character_id=1004,
            character_name="Member 4",
            status=Members.States.ACTIVE,
        )

        # Mock ESI response for roles
        pook.get(
            url=f"https://esi.evetech.net/characters/{self.user_character.character_id}/roles",
            reply=HTTPStatus.OK,
            response_json={
                "character_id": 1001,
                "roles": ["Director", "Accountant"],
                "grantable_roles": ["Director", "Accountant"],
            },
        )

        # Mock ESI response for corporation members
        pook.get(
            url=f"https://esi.evetech.net/corporations/{self.audit.eve_corporation.corporation_id}/membertracking",
            reply=HTTPStatus.OK,
            response_json=[
                {
                    "base_id": 1001,
                    "character_id": 1001,
                    "location_id": 30004783,
                    "logoff_date": "2025-05-21T21:42:41Z",
                    "logon_date": "2025-05-21T17:46:43Z",
                    "ship_type_id": 603,
                    "start_date": "2017-10-28T12:45:00Z",
                },
                {
                    "base_id": 1002,
                    "character_id": 1002,
                    "location_id": 30004783,
                    "logoff_date": "2025-04-16T21:09:26Z",
                    "logon_date": "2025-04-16T21:08:43Z",
                    "ship_type_id": 670,
                    "start_date": "2019-07-14T19:39:00Z",
                },
                {
                    "base_id": 1003,
                    "character_id": 1003,
                    "location_id": 30004783,
                    "logoff_date": "2025-04-16T21:12:51Z",
                    "logon_date": "2025-04-16T21:11:46Z",
                    "ship_type_id": 670,
                    "start_date": "2019-07-25T14:27:00Z",
                },
            ],
        )

        mock_bulk_resolve.return_value.to_name.side_effect = (
            "Member 1",
            "Member 2",
            "Member 3",
        )

        # Test Action
        self.audit.update_members(force_refresh=False)

        # Expected Results
        obj = Members.objects.get(character_id=1001)
        self.assertEqual(obj.character_name, "Member 1")
        obj = Members.objects.get(character_id=1002)
        self.assertEqual(obj.character_name, "Member 2")
        obj = Members.objects.get(character_id=1003)
        self.assertEqual(obj.character_name, "Member 3")

        mock_logger.info.assert_called_with(
            "%s - Old Members: %s, New Members: %s, Missing: %s",
            self.audit.eve_corporation.corporation_name,
            1,
            2,
            1,
        )

    def test_update_payments(self):
        """
        Test update corporation payments.
        This test should update or create corporation payments based on wallet journal entries.

        Results:
            1. Existing payment is updated.
            2. New payments are created based on wallet journal entries.
        """
        # Test Data
        CorporationTaxAccountFactory(
            name=self.user_character.character_name,
            owner=self.audit,
            user=self.user,
            status=AccountStatus.ACTIVE,
            deposit=0,
            last_paid=(timezone.now() - timezone.timedelta(days=30)),
        )
        journal_entry = CorporationJournalFactory(
            division=self.division,
            amount=1000,
            ref_type="player_donation",
        )

        journal_entry2 = CorporationJournalFactory(
            division=self.division,
            amount=1000,
            ref_type="player_donation",
        )
        # Test Action
        self.audit.update_payments(force_refresh=False)

        # Expected Results
        obj = self.audit.ts_corporation_payments.get(
            journal__entry_id=journal_entry.entry_id
        )
        self.assertEqual(obj.amount, 1000)
        self.assertEqual(obj.request_status, PaymentRequestStatus.PENDING)

        # The second journal entry should not create a payment because it doesn't have a first_party
        with self.assertRaises(CorporationPayments.DoesNotExist):
            self.audit.ts_corporation_payments.get(
                journal__entry_id=journal_entry2.entry_id
            )

    def test_update_payments_should_not_query_per_account(self):
        """Test that reading the alt IDs does not need a query per tax account."""
        # Test Data
        CorporationTaxAccountFactory(
            owner=self.audit, user=self.user, status=AccountStatus.ACTIVE
        )
        with CaptureQueriesContext(connection) as baseline:
            CorporationPayments.objects._update_or_create_objs(self.audit)
        accounts = [
            CorporationTaxAccountFactory(
                owner=self.audit, user=UserMainFactory(), status=AccountStatus.ACTIVE
            )
            for _ in range(4)
        ]

        # Test Action
        with self.assertNumQueries(len(baseline.captured_queries)):
            CorporationPayments.objects._update_or_create_objs(self.audit)

        # Expected Result
        self.assertEqual(
            sorted(account.get_alt_ids()[0] for account in accounts),
            sorted(
                account.user.profile.main_character.character_id for account in accounts
            ),
        )
        self.assertFalse(self.audit.ts_corporation_payments.exists())

    def test_update_members_should_not_query_per_account(self):
        """Test that reading the alts does not need a query per auth account."""

        # Test Data
        def _create_account() -> int:
            user = UserMainFactory(
                main_character__character=EveCharacterFactory(
                    corporation=self.audit.eve_corporation
                )
            )
            alt = EveCharacterFactory(corporation=self.audit.eve_corporation)
            add_character_to_user(user=user, character=alt, is_main=False)
            MembersFactory(
                owner=self.audit,
                character_id=alt.character_id,
                character_name=alt.character_name,
                status=Members.States.ACTIVE,
            )
            return alt.character_id

        with CaptureQueriesContext(connection) as baseline:
            Members.objects._update_members(self.audit, [])
        alt_ids = [_create_account() for _ in range(4)]

        # Test Action
        # Only the status update per found alt is allowed to grow
        with self.assertNumQueries(len(baseline.captured_queries) + len(alt_ids)):
            Members.objects._update_members(self.audit, list(alt_ids))

        # Expected Result
        self.assertEqual(
            Members.objects.filter(
                owner=self.audit,
                character_id__in=alt_ids,
                status=Members.States.IS_ALT,
            ).count(),
            4,
        )
