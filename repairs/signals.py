from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Booking, Item


@receiver(post_delete, sender=Booking)
def release_item(sender, instance, **kwargs):
    """A booked item goes back to waiting, also when its event or café was deleted and took the booking with it."""
    if not Booking.objects.filter(item_id=instance.item_id, log__isnull=True).exists():
        Item.objects.filter(pk=instance.item_id, status=Item.Status.BOOKED).update(status=Item.Status.WAITING)
