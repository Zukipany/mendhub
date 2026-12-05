from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class RepairCafe(models.Model):
    """A venue that hosts repair events."""

    name = models.CharField(max_length=100)
    address = models.CharField(max_length=200)
    city = models.CharField(max_length=80)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cafes')
    image = models.ImageField(upload_to='cafes/', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['city', 'name']
        constraints = [models.UniqueConstraint(fields=['name', 'city'], name='unique_cafe_name_per_city')]

    def __str__(self):
        return f'{self.name} ({self.city})'

    def get_absolute_url(self):
        return reverse('events:cafe_detail', args=[self.pk])


class RepairEvent(models.Model):
    cafe = models.ForeignKey(RepairCafe, on_delete=models.CASCADE, related_name='events')
    title = models.CharField(max_length=120)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    capacity = models.PositiveSmallIntegerField(
        default=10, validators=[MinValueValidator(1), MaxValueValidator(200)],
        help_text='How many items can be booked in.',
    )
    volunteers = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='volunteering_events')

    class Meta:
        ordering = ['starts_at']
        constraints = [
            models.CheckConstraint(condition=models.Q(ends_at__gt=models.F('starts_at')), name='event_ends_after_start'),
        ]

    def __str__(self):
        return f'{self.title} · {timezone.localtime(self.starts_at):%d %b %Y}'

    def get_absolute_url(self):
        return reverse('events:event_detail', args=[self.pk])

    @property
    def owner(self):
        return self.cafe.owner

    @property
    def spots_left(self):
        return max(self.capacity - self.bookings.count(), 0)

    def clean(self):
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({'ends_at': 'The event must end after it starts.'})
        # Only new events must be in the future, so past events stay editable (e.g. fixing a typo).
        if self._state.adding and self.starts_at and self.starts_at <= timezone.now():
            raise ValidationError({'starts_at': 'New events must start in the future.'})
