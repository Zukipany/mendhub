from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from events.models import RepairCafe, RepairEvent
from repairs.models import Item


class ApiTests(APITestCase):
    def setUp(self):
        self.vera = User.objects.create_user('vera', 'vera@example.com', 'S3cure-pass-123')
        self.fred = User.objects.create_user('fred', 'fred@example.com', 'S3cure-pass-123')
        self.item = Item.objects.create(owner=self.vera, title='Toaster', description='Does not heat')

    def test_events_are_public(self):
        cafe = RepairCafe.objects.create(name='Fixit', address='Main St 1', city='Munich', owner=self.fred)
        start = timezone.now() + timedelta(days=1)
        RepairEvent.objects.create(cafe=cafe, title='Morning', starts_at=start, ends_at=start + timedelta(hours=2))
        response = self.client.get(reverse('api:repairevent-list'))
        self.assertEqual(response.data['results'][0]['city'], 'Munich')

    def test_anonymous_cannot_create_item(self):
        response = self.client.post(reverse('api:item-list'), {'title': 'Lamp', 'description': 'Flickers'})
        self.assertEqual(response.status_code, 403)

    def test_create_sets_owner_and_ignores_status(self):
        self.client.force_authenticate(self.fred)
        response = self.client.post(reverse('api:item-list'), {'title': 'Lamp', 'description': 'Flickers', 'status': 'fixed'})
        self.assertEqual((response.status_code, response.data['owner'], response.data['status']), (201, 'fred', 'waiting'))

    def test_only_owner_can_update_or_delete(self):
        url = reverse('api:item-detail', args=[self.item.pk])
        self.client.force_authenticate(self.fred)
        self.assertEqual(self.client.patch(url, {'title': 'Mine now'}).status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_authenticate(self.vera)
        self.assertEqual(self.client.patch(url, {'title': 'Old toaster'}).status_code, 200)
