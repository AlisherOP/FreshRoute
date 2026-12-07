from django import template

from orders.money import format_som

register = template.Library()


@register.filter
def som(value):
    """{{ order.total_amount|som }} -> "1 250 сом"."""
    return format_som(value)
