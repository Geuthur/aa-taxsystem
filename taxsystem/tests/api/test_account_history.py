# Standard Library
import json
from http import HTTPStatus

# Django
from django.urls import reverse

# AA TaxSystem
from taxsystem.models.corporation import CorporationAccountHistory
from taxsystem.models.helpers.textchoices import (
    AccountHistoryReason,
    AccountHistoryType,
    PaymentRequestStatus,
)
from taxsystem.tests import AuthTestCase
from taxsystem.tests.testdata.factory import (
    CorporationOwnerFactory,
    CorporationPaymentsFactory,
    CorporationTaxAccountFactory,
    UserMainFactory,
)

API_URL = "taxsystem:api"


class TestAccountHistoryApi(AuthTestCase):
    """Test the account history endpoint and the logging of payment actions."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user_character = cls.user.profile.main_character
        cls.owner_id = cls.user_character.corporation_id
        cls.audit = CorporationOwnerFactory(user=cls.user)
        cls.account = CorporationTaxAccountFactory(
            owner=cls.audit, user=cls.user, deposit=0
        )
        cls.other_user = UserMainFactory()
        cls.other_account = CorporationTaxAccountFactory(
            owner=cls.audit, user=cls.other_user, deposit=0
        )

    def _history_url(self, owner_id=None):
        return reverse(
            f"{API_URL}:get_account_history",
            kwargs={"owner_id": owner_id or self.owner_id},
        )

    def _entry(self, account, **kwargs):
        defaults = {
            "account": account,
            "entry_type": AccountHistoryType.TAX_DEDUCTED,
            "amount": 1000,
            "deposit_before": 1500,
            "deposit_after": 500,
        }
        defaults.update(kwargs)
        return CorporationAccountHistory.objects.create(**defaults)

    def _payment_action(self, payment, action):
        url = reverse(
            f"{API_URL}:manage_payment_action",
            kwargs={"owner_id": self.owner_id, "payment_pk": payment.pk},
        )
        self.client.force_login(self.superuser)
        return self.client.post(
            path=url,
            data=json.dumps({"action": action, "comment": "API test"}),
            content_type="application/json",
        )

    def test_get_account_history_should_return_own_entries(self):
        own = self._entry(self.account)
        self._entry(self.other_account, amount=777)
        self.client.force_login(self.user)

        response = self.client.get(self._history_url())

        self.assertEqual(response.status_code, HTTPStatus.OK)
        data = response.json()
        self.assertEqual([e["history_id"] for e in data], [own.pk])
        self.assertEqual(data[0]["entry_type"], AccountHistoryType.TAX_DEDUCTED)
        self.assertEqual(data[0]["deposit_before"], 1500)
        self.assertEqual(data[0]["deposit_after"], 500)
        self.assertEqual(data[0]["performed_by"], "System")

    def test_get_account_history_should_return_not_deducted_reason(self):
        self._entry(
            self.account,
            entry_type=AccountHistoryType.TAX_NOT_DEDUCTED,
            reason=AccountHistoryReason.TAX_FREE,
            deposit_after=1500,
        )
        self.client.force_login(self.user)

        data = self.client.get(self._history_url()).json()

        self.assertEqual(data[0]["reason"], AccountHistoryReason.TAX_FREE)
        self.assertEqual(data[0]["reason_label"], "Tax-free group")

    def test_get_account_history_for_character_should_work_for_managers(self):
        entry = self._entry(self.other_account)
        self.client.force_login(self.superuser)

        response = self.client.get(
            self._history_url(),
            {"character_id": self.other_user.profile.main_character.character_id},
        )

        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertEqual([e["history_id"] for e in response.json()], [entry.pk])

    def test_get_account_history_for_foreign_character_should_403(self):
        self._entry(self.other_account)
        self.client.force_login(self.user)

        response = self.client.get(
            self._history_url(),
            {"character_id": self.other_user.profile.main_character.character_id},
        )

        self.assertEqual(response.status_code, HTTPStatus.FORBIDDEN)
        self.assertEqual(response.json(), {"error": "Permission Denied."})

    def test_get_account_history_should_404_for_unknown_owner(self):
        self.client.force_login(self.user)

        response = self.client.get(self._history_url(owner_id=999999))

        self.assertEqual(response.status_code, HTTPStatus.NOT_FOUND)

    def test_approve_and_undo_should_log_credit_and_reversal(self):
        account = CorporationTaxAccountFactory(owner=self.audit, deposit=100)
        payment = CorporationPaymentsFactory(
            name="Manual",
            owner=self.audit,
            account=account,
            journal=None,
            amount=1000,
            request_status=PaymentRequestStatus.PENDING,
        )

        self.assertEqual(self._payment_action(payment, "approve").status_code, 200)
        self.assertEqual(self._payment_action(payment, "undo").status_code, 200)

        credit, reversal = CorporationAccountHistory.objects.filter(
            account=account
        ).order_by("pk")
        self.assertEqual(credit.entry_type, AccountHistoryType.PAYMENT_CREDITED)
        self.assertEqual((credit.deposit_before, credit.deposit_after), (100, 1100))
        self.assertEqual(credit.user, self.superuser)
        self.assertEqual(credit.payment, payment)
        self.assertEqual(reversal.entry_type, AccountHistoryType.PAYMENT_REVERSED)
        self.assertEqual((reversal.deposit_before, reversal.deposit_after), (1100, 100))

    def test_delete_approved_payment_should_log_reversal(self):
        account = CorporationTaxAccountFactory(owner=self.audit, deposit=1000)
        payment = CorporationPaymentsFactory(
            name="Manual",
            owner=self.audit,
            account=account,
            journal=None,
            amount=1000,
            request_status=PaymentRequestStatus.APPROVED,
        )

        self.assertEqual(self._payment_action(payment, "delete").status_code, 200)

        entry = CorporationAccountHistory.objects.get(account=account)
        self.assertEqual(entry.entry_type, AccountHistoryType.PAYMENT_REVERSED)
        self.assertEqual((entry.deposit_before, entry.deposit_after), (1000, 0))
        self.assertIsNone(entry.payment)

    def test_add_payment_should_log_credit(self):
        account = CorporationTaxAccountFactory(owner=self.audit, deposit=-500)
        url = reverse(
            f"{API_URL}:add_payment",
            kwargs={"owner_id": self.owner_id, "account_pk": account.pk},
        )
        self.client.force_login(self.superuser)

        response = self.client.post(
            path=url,
            data=json.dumps({"amount": 2000, "comment": "Cash"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, HTTPStatus.OK)
        entry = CorporationAccountHistory.objects.get(account=account)
        self.assertEqual(entry.entry_type, AccountHistoryType.PAYMENT_CREDITED)
        self.assertEqual((entry.deposit_before, entry.deposit_after), (-500, 1500))
        self.assertEqual(entry.comment, "Cash")
