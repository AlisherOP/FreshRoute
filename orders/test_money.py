from decimal import Decimal

from django.template import Context, Template
from django.test import SimpleTestCase

from orders.money import format_som


class SomFormattingTests(SimpleTestCase):
    def test_format(self):
        self.assertEqual(format_som(Decimal("1250.00")), "1 250 сом")
        self.assertEqual(format_som(Decimal("99.50")), "99.50 сом")
        self.assertEqual(format_som(0), "0 сом")
        self.assertEqual(format_som(None), "0 сом")
        self.assertEqual(format_som(1234567), "1 234 567 сом")

    def test_template_filter_needs_no_load(self):
        self.assertEqual(Template("{{ price|som }}").render(Context({"price": Decimal("380")})), "380 сом")
