from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from events.models import RepairCafe, RepairEvent
from skills.models import Skill

from .forms import ItemSearchForm
from .models import Booking, Item, RepairLog


class RepairsTests(TestCase):
    def setUp(self):
        self.vera = User.objects.create_user('vera', 'vera@example.com', 'S3cure-pass-123')
        self.fred = User.objects.create_user('fred', 'fred@example.com', 'S3cure-pass-123')
        cafe = RepairCafe.objects.create(name='Fixit', address='Main St 1', city='Munich', owner=self.fred)
        start = timezone.now() + timedelta(days=2)
        self.event = RepairEvent.objects.create(cafe=cafe, title='Morning', starts_at=start,
                                                ends_at=start + timedelta(hours=3), capacity=1)
        self.item = Item.objects.create(owner=self.vera, title='Toaster', description='Does not heat')

    def test_booking_rejected_when_event_full(self):
        Booking.objects.create(item=self.item, event=self.event)
        lamp = Item.objects.create(owner=self.vera, title='Lamp', description='Flickers')
        with self.assertRaisesMessage(ValidationError, 'This event is fully booked.'):
            Booking(item=lamp, event=self.event).full_clean()

    def test_same_item_cannot_be_booked_twice_into_one_event(self):
        Booking.objects.create(item=self.item, event=self.event)
        with self.assertRaises(IntegrityError):
            Booking.objects.create(item=self.item, event=self.event)

    def test_only_event_volunteers_can_log_repairs(self):
        log = RepairLog(booking=Booking.objects.create(item=self.item, event=self.event), fixer=self.fred, outcome='fixed')
        with self.assertRaisesMessage(ValidationError, 'Only volunteers of this event can log its repairs.'):
            log.full_clean()
        self.event.volunteers.add(self.fred)
        log.full_clean()

    def test_non_owner_cannot_edit_or_delete_item(self):
        self.client.force_login(self.fred)
        self.assertEqual(self.client.get(reverse('repairs:item_update', args=[self.item.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('repairs:item_delete', args=[self.item.pk])).status_code, 403)

    def test_anonymous_user_redirected_to_login_for_item_create(self):
        response = self.client.get(reverse('repairs:item_create'))
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={reverse('repairs:item_create')}")

    def test_owner_creates_and_deletes_item(self):
        self.client.force_login(self.vera)
        self.client.post(reverse('repairs:item_create'), {'title': 'Radio', 'description': 'No sound', 'status': 'fixed'})
        radio = Item.objects.get(title='Radio')
        self.assertEqual((radio.owner, radio.status), (self.vera, Item.Status.WAITING))  # status field is read-only
        response = self.client.post(reverse('repairs:item_delete', args=[radio.pk]))
        self.assertRedirects(response, reverse('repairs:item_list'))
        self.assertFalse(Item.objects.filter(pk=radio.pk).exists())

    def test_item_search_filters_by_text_and_skill(self):
        electrics = Skill.objects.create(name='Electrics', slug='electrics')
        self.item.skills_needed.add(electrics)
        Item.objects.create(owner=self.vera, title='Jacket', description='Torn sleeve')
        self.assertQuerySetEqual(ItemSearchForm({'q': 'heat'}).filter(Item.objects.all()), [self.item])
        self.assertQuerySetEqual(ItemSearchForm({'skill': electrics.pk}).filter(Item.objects.all()), [self.item])
