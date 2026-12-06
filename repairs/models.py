from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Item(models.Model):
    """A broken thing someone wants to bring to a repair event."""

    class Status(models.TextChoices):
        WAITING = 'waiting', 'Waiting for a slot'
        BOOKED = 'booked', 'Booked into an event'
        FIXED = 'fixed', 'Fixed'
        NOT_FIXABLE = 'not_fixable', 'Could not be fixed'

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='items')
    title = models.CharField(max_length=100)
    description = models.TextField(max_length=1000)
    photo = models.ImageField(upload_to='items/', blank=True)
    weight_kg = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)],
    )
    skills_needed = models.ManyToManyField('skills.Skill', blank=True, related_name='items')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.WAITING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('repairs:item_detail', args=[self.pk])


class Booking(models.Model):
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='bookings')
    event = models.ForeignKey('events.RepairEvent', on_delete=models.CASCADE, related_name='bookings')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['event__starts_at']
        constraints = [models.UniqueConstraint(fields=['item', 'event'], name='unique_item_per_event')]

    def __str__(self):
        return f'{self.item} → {self.event}'

    def get_absolute_url(self):
        return reverse('repairs:booking_list')

    @property
    def owner(self):
        return self.item.owner

    def clean(self):
        if not self.event_id:
            return
        if self.event.starts_at <= timezone.now():
            raise ValidationError({'event': 'This event has already started.'})
        if self.event.bookings.exclude(pk=self.pk).count() >= self.event.capacity:
            raise ValidationError({'event': 'This event is fully booked.'})


class RepairLog(models.Model):
    class Outcome(models.TextChoices):
        FIXED = 'fixed', 'Fixed'
        PARTLY = 'partly', 'Partly fixed'
        NOT_FIXABLE = 'not_fixable', 'Could not be fixed'

    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='log')
    fixer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='repair_logs')
    outcome = models.CharField(max_length=20, choices=Outcome.choices)
    notes = models.TextField(blank=True, max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Log for {self.booking.item}: {self.get_outcome_display()}'

    def get_absolute_url(self):
        return reverse('repairs:log_detail', args=[self.pk])

    def clean(self):
        if self.booking_id and self.fixer_id and not self.booking.event.volunteers.filter(pk=self.fixer_id).exists():
            raise ValidationError({'fixer': 'Only volunteers of this event can log its repairs.'})
