# Django
from django.test import TestCase
from django.utils.safestring import SafeString

# AA TaxSystem
from taxsystem.models.helpers.textchoices import AccountStatus


class TestAccountStatusHtml(TestCase):
    def test_html_should_render_icon(self):
        # when
        result = AccountStatus.ACTIVE.html()
        # then
        self.assertIsInstance(result, SafeString)
        self.assertEqual(
            result,
            "<span class='btn btn-sm btn-square bg-success' data-bs-tooltip='aa-taxsystem' title='Active'><i class='fas fa-check'></i></span>",
        )

    def test_html_should_render_text_badge(self):
        # when
        result = AccountStatus.MISSING.html(text=True)
        # then
        self.assertIsInstance(result, SafeString)
        self.assertEqual(
            result,
            "<span class='badge bg-info' data-bs-tooltip='aa-taxsystem' title='Missing'>Missing</span>",
        )
