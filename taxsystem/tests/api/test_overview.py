# Standard Library
from http import HTTPStatus

# AA TaxSystem
from taxsystem.tests import AuthTestCase
from taxsystem.tests.testdata.factory import (
    CorporationOwnerFactory,
    CorporationTaxAccountFactory,
    UserMainFactory,
)


class TestOverviewApi(AuthTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.api = "/taxsystem/api"
        cls.audit = CorporationOwnerFactory(user=cls.user)

    def test_get_overview_should_return_visible_owners(self):
        # Test Data
        self.client.force_login(self.user)

        # Test Action
        response = self.client.get(f"{self.api}/overview/")

        # Expected Result
        self.assertEqual(response.status_code, HTTPStatus.OK)
        data = response.json()
        self.assertIn("owners", data)
        self.assertGreaterEqual(data["total_count"], 1)
        owner_ids = [o["id"] for o in data["owners"]]
        self.assertIn(self.audit.eve_corporation.corporation_id, owner_ids)

    def test_get_overview_should_return_403_without_basic_access(self):
        # Test Data
        no_access_user = UserMainFactory()
        no_access_user.user_permissions.clear()
        self.client.force_login(no_access_user)

        # Test Action
        response = self.client.get(f"{self.api}/overview/")

        # Expected Result
        self.assertEqual(response.status_code, HTTPStatus.FORBIDDEN)

    def _get_owner(self, owner_id: int) -> dict:
        response = self.client.get(f"{self.api}/overview/")
        self.assertEqual(response.status_code, HTTPStatus.OK)
        return next(o for o in response.json()["owners"] if o["id"] == owner_id)

    def test_get_overview_should_flag_payment_due_for_unpaid_account(self):
        # Test Data
        CorporationTaxAccountFactory(
            owner=self.audit, user=self.user, deposit=-1000, status="active"
        )
        self.client.force_login(self.user)

        # Test Action
        owner = self._get_owner(self.audit.eve_corporation.corporation_id)

        # Expected Result
        self.assertTrue(owner["payment_due"])

    def test_get_overview_should_not_flag_payment_due_for_paid_account(self):
        # Test Data
        CorporationTaxAccountFactory(
            owner=self.audit,
            user=self.user,
            deposit=self.audit.tax_amount,
            status="active",
        )
        self.client.force_login(self.user)

        # Test Action
        owner = self._get_owner(self.audit.eve_corporation.corporation_id)

        # Expected Result
        self.assertFalse(owner["payment_due"])

    def test_get_overview_should_not_flag_payment_due_for_inactive_account(self):
        # Test Data
        CorporationTaxAccountFactory(
            owner=self.audit, user=self.user, deposit=-1000, status="inactive"
        )
        self.client.force_login(self.user)

        # Test Action
        owner = self._get_owner(self.audit.eve_corporation.corporation_id)

        # Expected Result
        self.assertFalse(owner["payment_due"])

    def test_get_overview_should_not_flag_payment_due_without_account(self):
        # Test Data
        self.client.force_login(self.user)

        # Test Action
        owner = self._get_owner(self.audit.eve_corporation.corporation_id)

        # Expected Result
        self.assertFalse(owner["payment_due"])
