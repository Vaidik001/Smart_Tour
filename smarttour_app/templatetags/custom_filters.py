from django import template

register = template.Library()


@register.filter
def subtract(value, arg):
    """Subtract arg from value."""
    try:
        return float(value) - float(arg)
    except (ValueError, TypeError):
        return 0


@register.filter
def display_image(obj):
    """Return uploaded media URL or professional fallback. Works for any model with get_image_url()."""
    getter = getattr(obj, 'get_image_url', None)
    if callable(getter):
        return getter()
    image = getattr(obj, 'image', None)
    if image:
        try:
            return image.url
        except (ValueError, OSError):
            pass
    return ''


@register.filter
def restaurant_budget_display(value):
    """Return standardized Restaurant Budget display label (Budget - ₹, Moderate - ₹₹, Premium - ₹₹₹)."""
    if not value:
        return '—'
    from smarttour_app.models import RESTAURANT_BUDGET_MAP
    return RESTAURANT_BUDGET_MAP.get(str(value).strip(), str(value))
