from django import template
from django.utils import timezone

from events.models import RepairEvent
from repairs.models import Item

register = template.Library()


@register.filter
def kg_saved(items):
    """Total weight of the given items, e.g. "12.5 kg". Items without a weight count as 0."""
    total = sum((item.weight_kg or 0) for item in items)
    return f'{float(total):g} kg'


@register.inclusion_tag('partials/upcoming_events.html')
def upcoming_events(limit=3):
    return {
        'events': RepairEvent.objects.filter(starts_at__gt=timezone.now())[:limit],
        'fixed_items': Item.objects.filter(status=Item.Status.FIXED).only('weight_kg'),
    }
