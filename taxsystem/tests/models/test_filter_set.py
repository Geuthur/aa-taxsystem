# AA TaxSystem
from taxsystem.models.alliance import AlliancePayments
from taxsystem.models.corporation import CorporationPayments
from taxsystem.tests import NoSocketsTestCase
from taxsystem.tests.testdata.factory import (
    AllianceFilterSetFactory,
    AlliancePaymentsFactory,
    CorporationFilterFactory,
    CorporationFilterSetFactory,
    CorporationOwnerFactory,
    CorporationPaymentsFactory,
)


class TestCorporationFilterSet(NoSocketsTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = CorporationOwnerFactory()
        cls.payment_match = CorporationPaymentsFactory(
            owner=cls.owner, amount=100, reason="tax payment"
        )
        cls.payment_other = CorporationPaymentsFactory(
            owner=cls.owner, amount=100, reason="donation"
        )

    def test_filter_should_return_none_without_filters(self):
        filter_set = CorporationFilterSetFactory(owner=self.owner, name="Empty")

        result = filter_set.filter(CorporationPayments.objects.all())

        self.assertFalse(result.exists())

    def test_filter_should_combine_filters_with_and(self):
        filter_set = CorporationFilterSetFactory(owner=self.owner, name="Tax")
        CorporationFilterFactory(
            filter_set=filter_set, filter_type="amount", match_type="exact", value="100"
        )
        CorporationFilterFactory(
            filter_set=filter_set,
            filter_type="reason",
            match_type="contains",
            value="tax",
        )

        result = filter_set.filter(CorporationPayments.objects.all())

        self.assertEqual(list(result), [self.payment_match])


class TestAllianceFilterSet(NoSocketsTestCase):
    def test_filter_should_return_none_without_filters(self):
        payment = AlliancePaymentsFactory()
        filter_set = AllianceFilterSetFactory(owner=payment.owner, name="Empty")

        result = filter_set.filter(AlliancePayments.objects.all())

        self.assertFalse(result.exists())
