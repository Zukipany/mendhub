from datetime import timedelta

from django.contrib.auth.models import Group
from django.core import mail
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
from .tasks import send_event_reminders


class RepairsSetup:
    def setUp(self):
        self.vera = User.objects.create_user('vera', 'vera@example.com', 'S3cure-pass-123')
        self.fred = User.objects.create_user('fred', 'fred@example.com', 'S3cure-pass-123')
        cafe = RepairCafe.objects.create(name='Fixit', address='Main St 1', city='Munich', owner=self.fred)
        start = timezone.now() + timedelta(days=2)
        self.event = RepairEvent.objects.create(cafe=cafe, title='Morning', starts_at=start,
                                                ends_at=start + timedelta(hours=3), capacity=1)
        self.item = Item.objects.create(owner=self.vera, title='Toaster', description='Does not heat')


class RepairsTests(RepairsSetup, TestCase):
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


class BookingViewTests(RepairsSetup, TestCase):
    def test_booking_sets_item_status_and_shows_in_my_bookings(self):
        self.client.force_login(self.vera)
        response = self.client.post(reverse('repairs:booking_create'), {'item': self.item.pk, 'event': self.event.pk})
        self.assertRedirects(response, reverse('repairs:booking_list'))
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, Item.Status.BOOKED)
        self.assertContains(self.client.get(reverse('repairs:booking_list')), 'Toaster')

    def test_cannot_book_someone_elses_item(self):
        self.client.force_login(self.fred)
        response = self.client.post(reverse('repairs:booking_create'), {'item': self.item.pk, 'event': self.event.pk})
        self.assertEqual(response.status_code, 200)  # form re-shown with an error
        self.assertFalse(Booking.objects.exists())

    def test_only_owner_can_cancel_and_item_returns_to_waiting(self):
        booking = Booking.objects.create(item=self.item, event=self.event)
        Item.objects.filter(pk=self.item.pk).update(status=Item.Status.BOOKED)
        self.client.force_login(self.fred)
        self.assertEqual(self.client.post(reverse('repairs:booking_cancel', args=[booking.pk])).status_code, 403)
        self.client.force_login(self.vera)
        self.client.post(reverse('repairs:booking_cancel', args=[booking.pk]))
        self.item.refresh_from_db()
        self.assertEqual((Booking.objects.count(), self.item.status), (0, Item.Status.WAITING))

    def test_deleting_event_returns_booked_item_to_waiting(self):
        Booking.objects.create(item=self.item, event=self.event)
        Item.objects.filter(pk=self.item.pk).update(status=Item.Status.BOOKED)
        self.client.force_login(self.fred)
        self.client.post(reverse('events:event_delete', args=[self.event.pk]))
        self.item.refresh_from_db()
        self.assertEqual((Booking.objects.count(), self.item.status), (0, Item.Status.WAITING))

    def test_cancelling_second_booking_after_partial_repair_returns_item_to_waiting(self):
        first = Booking.objects.create(item=self.item, event=self.event)
        RepairLog.objects.create(booking=first, fixer=self.fred, outcome='partly')
        start = self.event.starts_at + timedelta(days=7)
        later = RepairEvent.objects.create(cafe=self.event.cafe, title='Later', starts_at=start, ends_at=start + timedelta(hours=1))
        second = Booking.objects.create(item=self.item, event=later)
        Item.objects.filter(pk=self.item.pk).update(status=Item.Status.BOOKED)
        self.client.force_login(self.vera)
        self.client.post(reverse('repairs:booking_cancel', args=[second.pk]))
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, Item.Status.WAITING)

    def test_booking_with_repair_log_cannot_be_cancelled(self):
        booking = Booking.objects.create(item=self.item, event=self.event)
        RepairLog.objects.create(booking=booking, fixer=self.fred, outcome='fixed')
        self.client.force_login(self.vera)
        self.assertEqual(self.client.post(reverse('repairs:booking_cancel', args=[booking.pk])).status_code, 404)
        self.assertTrue(RepairLog.objects.exists())

    def test_item_page_shows_repair_history_once(self):
        self.assertContains(self.client.get(self.item.get_absolute_url()), 'Repair history', count=1)


class RepairLogViewTests(RepairsSetup, TestCase):
    def setUp(self):
        super().setUp()
        self.booking = Booking.objects.create(item=self.item, event=self.event)
        self.fred.groups.add(Group.objects.get(name='Fixers'))
        self.url = reverse('repairs:log_create', args=[self.booking.pk])

    def test_volunteer_logs_repair_and_item_becomes_fixed(self):
        self.event.volunteers.add(self.fred)
        self.client.force_login(self.fred)
        response = self.client.post(self.url, {'outcome': 'fixed', 'notes': 'New fuse'})
        log = RepairLog.objects.get()
        self.assertRedirects(response, log.get_absolute_url())
        self.item.refresh_from_db()
        self.assertEqual((log.fixer, self.item.status), (self.fred, Item.Status.FIXED))
        self.assertContains(self.client.get(log.get_absolute_url()), 'New fuse')

    def test_fixer_who_is_not_a_volunteer_gets_403(self):
        self.client.force_login(self.fred)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_visitor_without_permission_gets_403(self):
        self.event.volunteers.add(self.vera)
        self.client.force_login(self.vera)
        self.assertEqual(self.client.get(self.url).status_code, 403)


class ListAndImpactTests(RepairsSetup, TestCase):
    def test_item_list_sorts_by_title(self):
        Item.objects.create(owner=self.vera, title='Amp', description='Hums')
        response = self.client.get(reverse('repairs:item_list'), {'sort': 'title'})
        self.assertEqual([i.title for i in response.context['object_list']], ['Amp', 'Toaster'])

    def test_impact_page_counts_fixed_items_and_weight(self):
        Item.objects.filter(pk=self.item.pk).update(status=Item.Status.FIXED, weight_kg='1.50')
        response = self.client.get(reverse('repairs:impact'))
        self.assertContains(response, '1.5 kg')


class EmailTaskTests(RepairsSetup, TestCase):
    def test_booking_sends_confirmation_email(self):
        self.client.force_login(self.vera)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('repairs:booking_create'), {'item': self.item.pk, 'event': self.event.pk})
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['vera@example.com'])
        self.assertIn('Toaster', mail.outbox[0].subject)

    def test_reminders_only_for_tomorrows_events(self):
        Booking.objects.create(item=self.item, event=self.event)  # in two days: no reminder
        tomorrow = timezone.localtime() + timedelta(days=1)
        soon = RepairEvent.objects.create(cafe=self.event.cafe, title='Tomorrow', starts_at=tomorrow,
                                          ends_at=tomorrow + timedelta(hours=1))
        lamp = Item.objects.create(owner=self.vera, title='Lamp', description='Flickers')
        Booking.objects.create(item=lamp, event=soon)
        self.assertEqual(send_event_reminders(), 1)
        self.assertEqual(mail.outbox[0].subject, 'Tomorrow: Tomorrow')


class PaginationTests(RepairsSetup, TestCase):
    def test_next_link_keeps_filters_and_replaces_page(self):
        for n in range(13):
            Item.objects.create(owner=self.vera, title=f'Lamp {n}', description='Flickers')
        response = self.client.get(reverse('repairs:item_list'), {'q': 'lamp', 'page': 1})
        self.assertContains(response, 'href="?q=lamp&amp;page=2"')
