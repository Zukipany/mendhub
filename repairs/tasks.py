from datetime import timedelta

from celery import shared_task
from django.core.mail import send_mail
from django.utils import timezone

from .models import Booking


@shared_task
def send_booking_confirmation(booking_id):
    booking = Booking.objects.select_related('item__owner', 'event__cafe').get(pk=booking_id)
    event = booking.event
    send_mail(
        subject=f'Booked: {booking.item} at {event.title}',
        message=(f'Hi {booking.item.owner},\n\nyour {booking.item} is booked into "{event.title}" at {event.cafe}, '
                 f'{event.cafe.address}, on {timezone.localtime(event.starts_at):%A %d %B, %H:%M}.\n\nSee you there!\nMendhub'),
        from_email=None,
        recipient_list=[booking.item.owner.email],
    )


@shared_task
def send_event_reminders():
    """Runs daily (CELERY_BEAT_SCHEDULE): reminds owners whose items are booked into an event tomorrow."""
    tomorrow = timezone.localdate() + timedelta(days=1)
    bookings = Booking.objects.filter(event__starts_at__date=tomorrow).select_related('item__owner', 'event__cafe')
    for booking in bookings:
        send_mail(
            subject=f'Tomorrow: {booking.event.title}',
            message=(f'Hi {booking.item.owner},\n\nreminder: bring your {booking.item} to {booking.event.cafe} '
                     f'tomorrow at {timezone.localtime(booking.event.starts_at):%H:%M}.\n\nMendhub'),
            from_email=None,
            recipient_list=[booking.item.owner.email],
        )
    return bookings.count()
