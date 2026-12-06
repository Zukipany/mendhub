from datetime import timedelta

from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

from .models import RepairCafe, RepairEvent


def make_user(name, group=None):
    user = User.objects.create_user(name, f'{name}@example.com', 'S3cure-pass-123')
    if group:
        user.groups.add(Group.objects.get(name=group))
    return user


class EventModelTests(TestCase):
    def setUp(self):
        self.cafe = RepairCafe.objects.create(name='Fixit', address='Main St 1', city='Munich', owner=make_user('olga'))
        self.start = timezone.now() + timedelta(days=2)

    def test_event_must_end_after_start(self):
        event = RepairEvent(cafe=self.cafe, title='Morning', starts_at=self.start, ends_at=self.start - timedelta(hours=1))
        with self.assertRaisesMessage(ValidationError, 'The event must end after it starts.'):
            event.full_clean()

    def test_new_event_must_be_in_future(self):
        past = timezone.now() - timedelta(days=1)
        event = RepairEvent(cafe=self.cafe, title='Past', starts_at=past, ends_at=past + timedelta(hours=2))
        with self.assertRaisesMessage(ValidationError, 'New events must start in the future.'):
            event.full_clean()


class GroupPermissionTests(TestCase):
    def test_groups_created_by_migration_with_distinct_permissions(self):
        organisers = set(Group.objects.get(name='Organisers').permissions.values_list('codename', flat=True))
        fixers = set(Group.objects.get(name='Fixers').permissions.values_list('codename', flat=True))
        self.assertIn('add_repaircafe', organisers)
        self.assertNotIn('add_repaircafe', fixers)
        self.assertIn('add_repairlog', fixers)
        self.assertNotIn('add_repairlog', organisers)

    def test_only_organisers_can_create_cafes(self):
        self.client.force_login(make_user('fred', 'Fixers'))
        self.assertEqual(self.client.get(reverse('events:cafe_create')).status_code, 403)

        self.client.force_login(make_user('olga', 'Organisers'))
        response = self.client.post(reverse('events:cafe_create'), {'name': 'Fixit', 'address': 'Main St 1', 'city': 'munich'})
        cafe = RepairCafe.objects.get()
        self.assertRedirects(response, cafe.get_absolute_url())
        self.assertEqual((cafe.owner.username, cafe.city), ('olga', 'Munich'))

    def test_organiser_cannot_edit_someone_elses_event(self):
        cafe = RepairCafe.objects.create(name='Fixit', address='Main St 1', city='Munich', owner=make_user('olga', 'Organisers'))
        start = timezone.now() + timedelta(days=2)
        event = RepairEvent.objects.create(cafe=cafe, title='Morning', starts_at=start, ends_at=start + timedelta(hours=3))
        self.client.force_login(make_user('otto', 'Organisers'))
        self.assertEqual(self.client.get(reverse('events:event_update', args=[event.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('events:event_delete', args=[event.pk])).status_code, 403)
        self.assertTrue(RepairEvent.objects.filter(pk=event.pk).exists())

    def test_event_form_only_offers_own_cafes(self):
        olga = make_user('olga', 'Organisers')
        RepairCafe.objects.create(name='Mine', address='A 1', city='Munich', owner=olga)
        RepairCafe.objects.create(name='Theirs', address='B 2', city='Munich', owner=make_user('otto', 'Organisers'))
        self.client.force_login(olga)
        response = self.client.get(reverse('events:event_create'))
        self.assertContains(response, 'Mine')
        self.assertNotContains(response, 'Theirs')


class TemplateTagTests(TestCase):
    def test_kg_saved_sums_weights_and_skips_missing(self):
        from decimal import Decimal
        from types import SimpleNamespace

        from .templatetags.mendhub_tags import kg_saved
        items = [SimpleNamespace(weight_kg=Decimal('10.25')), SimpleNamespace(weight_kg=Decimal('2.25')), SimpleNamespace(weight_kg=None)]
        self.assertEqual(kg_saved(items), '12.5 kg')

    def test_home_shows_only_next_three_upcoming_events(self):
        cafe = RepairCafe.objects.create(name='Fixit', address='Main St 1', city='Munich', owner=make_user('olga'))
        for day in range(1, 5):
            start = timezone.now() + timedelta(days=day)
            RepairEvent.objects.create(cafe=cafe, title=f'Event {day}', starts_at=start, ends_at=start + timedelta(hours=2))
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'Event 3')
        self.assertNotContains(response, 'Event 4')
        self.assertContains(response, '0 kg kept out of the landfill')


class EventFilterTests(TestCase):
    def test_filter_by_city_and_sort_latest_first(self):
        owner = make_user('olga')
        munich = RepairCafe.objects.create(name='A', address='x', city='Munich', owner=owner)
        berlin = RepairCafe.objects.create(name='B', address='y', city='Berlin', owner=owner)
        start = timezone.now() + timedelta(days=1)
        first = RepairEvent.objects.create(cafe=munich, title='First', starts_at=start, ends_at=start + timedelta(hours=2))
        later = RepairEvent.objects.create(cafe=munich, title='Later', starts_at=start + timedelta(days=3),
                                           ends_at=start + timedelta(days=3, hours=2))
        RepairEvent.objects.create(cafe=berlin, title='Elsewhere', starts_at=start, ends_at=start + timedelta(hours=2))
        response = self.client.get(reverse('events:event_list'), {'city': 'munich', 'sort': 'late'})
        self.assertEqual(list(response.context['object_list']), [later, first])
