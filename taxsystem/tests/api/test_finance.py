# Standard Library
from datetime import timedelta
from decimal import Decimal
from http import HTTPStatus

# Django
from django.urls import reverse

# AA TaxSystem
from taxsystem.api.helpers.finance import get_finance_category, get_month_starts
from taxsystem.models.helpers.textchoices import (
    AccountHistoryType,
    AccountStatus,
    PaymentRequestStatus,
)
from taxsystem.tests import AuthTestCase
from taxsystem.tests.testdata.factory import (
    AllianceOwnerFactory,
    CorporationJournalFactory,
    CorporationOwnerFactory,
    CorporationPaymentsFactory,
    CorporationTaxAccountFactory,
    DivisionFactory,
    EveEntityFactory,
    UserMainFactory,
)

API_URL = "taxsystem:api"
BASIC = "taxsystem.basic_access"


class TestFinanceCategory(AuthTestCase):
    def test_get_finance_category_should_map_known_ref_types(self):
        self.assertEqual(get_finance_category("bounty_prizes"), "bounties")
        self.assertEqual(get_finance_category("ess_escrow_transfer"), "ess")
        self.assertEqual(get_finance_category("brokers_fee"), "market")

    def test_get_finance_category_should_map_prefixes(self):
        self.assertEqual(get_finance_category("contract_price"), "contracts")
        self.assertEqual(get_finance_category("industry_job_tax"), "industry")

    def test_get_finance_category_should_fall_back_to_other(self):
        self.assertEqual(get_finance_category("unknown_ref_type"), "other")


class TestFinanceReportEndpoint(AuthTestCase):
    """Test 'api:get_finance_report'."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = UserMainFactory(
            permissions__=[BASIC, "taxsystem.manage_own_corp"]
        )
        cls.owner = CorporationOwnerFactory(user=cls.manager, tax_amount=1000)
        cls.division = DivisionFactory(
            corporation=cls.owner, balance=Decimal(5000), division_id=1, name="Main"
        )
        cls.division_two = DivisionFactory(
            corporation=cls.owner, balance=Decimal(2000), division_id=2, name=""
        )

        starts = get_month_starts(2)
        cls.this_month = starts[1] + timedelta(hours=1)
        cls.last_month = starts[0] + timedelta(hours=1)

        def journal(amount, ref_type, date, **kwargs):
            return CorporationJournalFactory(
                division=kwargs.pop("division", cls.division),
                amount=Decimal(amount),
                ref_type=ref_type,
                date=date,
                **kwargs,
            )

        journal(1000, "bounty_prizes", cls.this_month)
        journal(-400, "market_escrow", cls.this_month)
        journal(500, "bounty_prizes", cls.last_month)
        journal(-300, "contract_price", cls.last_month, division=cls.division_two)
        # Far outside of the default period of 12 months
        journal(9999, "bounty_prizes", starts[0] - timedelta(days=800))
        # Transfer between two divisions of the corporation itself
        corp = EveEntityFactory(
            id=cls.owner.eve_corporation.corporation_id,
            name=cls.owner.name,
            category="corporation",
        )
        journal(
            -700,
            "corporation_account_withdrawal",
            cls.this_month,
            first_party=corp,
            second_party=corp,
        )
        journal(
            700,
            "corporation_account_withdrawal",
            cls.this_month,
            division=cls.division_two,
            first_party=corp,
            second_party=corp,
        )

        cls.paid = CorporationTaxAccountFactory(
            owner=cls.owner,
            user=UserMainFactory(),
            status=AccountStatus.ACTIVE,
            deposit=Decimal(1500),
        )
        cls.unpaid = CorporationTaxAccountFactory(
            owner=cls.owner,
            user=UserMainFactory(),
            status=AccountStatus.ACTIVE,
            deposit=Decimal(-200),
        )
        CorporationTaxAccountFactory(
            owner=cls.owner,
            user=UserMainFactory(),
            status=AccountStatus.DEACTIVATED,
            deposit=Decimal(-50),
        )
        CorporationPaymentsFactory(
            owner=cls.owner,
            account=cls.paid,
            amount=Decimal(300),
            date=cls.this_month,
            request_status=PaymentRequestStatus.APPROVED,
            journal=journal(300, "player_donation", cls.this_month),
        )
        CorporationPaymentsFactory(
            owner=cls.owner,
            account=cls.paid,
            amount=Decimal(800),
            date=cls.this_month,
            request_status=PaymentRequestStatus.REJECTED,
            journal=journal(800, "player_donation", cls.last_month),
        )
        entry = cls.unpaid.history_entry(
            AccountHistoryType.TAX_DEDUCTED, Decimal(1000), Decimal(800)
        )
        entry.date = cls.this_month
        entry.save()

    def _url(self, owner_id):
        return reverse(f"{API_URL}:get_finance_report", kwargs={"owner_id": owner_id})

    def test_get_finance_report_should_return_monthly_result(self):
        self.client.force_login(self.manager)

        response = self.client.get(self._url(self.owner.eve_id))

        self.assertEqual(response.status_code, HTTPStatus.OK)
        data = response.json()
        self.assertEqual(data["owner"]["owner_type"], "corporation")
        self.assertEqual(len(data["months"]), 12)
        current, previous = data["months"][-1], data["months"][-2]
        self.assertEqual(current["income"], 1300)
        self.assertEqual(current["expenses"], 400)
        self.assertEqual(current["net"], 900)
        self.assertEqual(current["tax_collected"], 300)
        self.assertEqual(current["tax_due"], 1000)
        self.assertEqual(previous["income"], 1300)
        self.assertEqual(previous["expenses"], 300)
        self.assertEqual(previous["tax_collected"], 0)

    def test_get_finance_report_should_group_categories(self):
        self.client.force_login(self.manager)

        data = self.client.get(self._url(self.owner.eve_id)).json()

        categories = {c["category"]: c for c in data["categories"]}
        self.assertEqual(categories["bounties"]["income"], 1500)
        self.assertEqual(categories["market"]["expenses"], 400)
        self.assertEqual(categories["contracts"]["expenses"], 300)
        self.assertEqual(categories["donations"]["income"], 1100)
        self.assertNotIn("transfers", categories)

    def test_get_finance_report_should_return_divisions(self):
        self.client.force_login(self.manager)

        data = self.client.get(self._url(self.owner.eve_id)).json()

        self.assertEqual(data["total_balance"], 7000)
        self.assertEqual(
            data["divisions"],
            [
                {"name": "Main", "balance": 5000, "net": 2200},
                {"name": "2. Division", "balance": 2000, "net": -300},
            ],
        )
        self.assertEqual(
            sum(division["net"] for division in data["divisions"]),
            sum(month["net"] for month in data["months"]),
        )

    def test_get_finance_report_should_limit_division_net_to_period(self):
        self.client.force_login(self.manager)

        data = self.client.get(self._url(self.owner.eve_id), {"months": 1}).json()

        self.assertEqual([d["net"] for d in data["divisions"]], [900, 0])

    def test_get_finance_report_should_group_tax_accounts(self):
        self.client.force_login(self.manager)

        data = self.client.get(self._url(self.owner.eve_id)).json()

        buckets = {b["status"]: b for b in data["tax_accounts"]}
        self.assertEqual(
            buckets["paid"], {"status": "paid", "accounts": 1, "deposit": 1500}
        )
        self.assertEqual(buckets["unpaid"]["accounts"], 1)
        self.assertEqual(buckets["inactive"]["deposit"], -50)
        self.assertEqual(buckets["tax_free"]["accounts"], 0)
        self.assertEqual(data["outstanding"], 200)
        self.assertEqual(data["outstanding_accounts"], 1)

    def test_get_finance_report_should_limit_months(self):
        self.client.force_login(self.manager)

        many = self.client.get(self._url(self.owner.eve_id), {"months": 100}).json()
        none = self.client.get(self._url(self.owner.eve_id), {"months": 0}).json()

        self.assertEqual(len(many["months"]), 24)
        self.assertEqual(len(none["months"]), 1)

    def test_get_finance_report_should_deny_user_without_manage_access(self):
        self.client.force_login(self.user)

        response = self.client.get(self._url(self.owner.eve_id))

        self.assertEqual(response.status_code, HTTPStatus.FORBIDDEN)
        self.assertEqual(response.json()["error"], "Permission Denied.")

    def test_get_finance_report_should_return_not_found_for_unknown_owner(self):
        self.client.force_login(self.superuser)

        response = self.client.get(self._url(123))

        self.assertEqual(response.status_code, HTTPStatus.NOT_FOUND)

    def test_get_finance_report_should_use_holding_wallet_for_alliance(self):
        alliance = AllianceOwnerFactory(user=self.manager)
        self.client.force_login(self.superuser)

        data = self.client.get(self._url(alliance.eve_id)).json()

        self.assertEqual(data["owner"]["owner_type"], "alliance")
        self.assertTrue(data["wallet_visible"])
        self.assertEqual(data["total_balance"], 7000)
        self.assertEqual(data["months"][-1]["income"], 1300)
        self.assertEqual(data["tax_accounts"][0]["accounts"], 0)

    def test_get_finance_report_should_hide_holding_wallet_without_corp_access(self):
        # Test Data
        alliance = AllianceOwnerFactory(user=self.manager)
        alliance_manager = UserMainFactory(
            permissions__=[BASIC, "taxsystem.manage_alliances"]
        )
        self.client.force_login(alliance_manager)

        # Test Action
        response = self.client.get(self._url(alliance.eve_id))

        # Expected Result
        self.assertEqual(response.status_code, HTTPStatus.OK)
        data = response.json()
        self.assertFalse(data["wallet_visible"])
        self.assertIsNone(data["data_since"])
        self.assertEqual(data["total_balance"], 0)
        self.assertEqual(data["divisions"], [])
        self.assertEqual(data["categories"], [])
        self.assertEqual(data["months"][-1]["income"], 0)
        self.assertEqual(len(data["tax_accounts"]), 4)

    def test_get_finance_report_should_deny_corp_manager_for_foreign_alliance(self):
        # Test Data
        alliance = AllianceOwnerFactory(user=self.manager)
        self.client.force_login(self.manager)

        # Test Action
        response = self.client.get(self._url(alliance.eve_id))

        # Expected Result
        self.assertEqual(response.status_code, HTTPStatus.FORBIDDEN)
