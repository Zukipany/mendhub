from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from .models import Profile, User


class AccountTests(TestCase):
    def test_profile_created_with_user(self):
        user = User.objects.create_user('ana', 'ana@example.com', 'S3cure-pass-123')
        self.assertTrue(Profile.objects.filter(user=user).exists())

    def test_register_logs_user_in_and_redirects(self):
        response = self.client.post(reverse('accounts:register'), {
            'username': 'ben', 'email': 'ben@example.com',
            'password1': 'S3cure-pass-123', 'password2': 'S3cure-pass-123',
        })
        self.assertRedirects(response, reverse('home'))
        self.assertEqual(int(self.client.session['_auth_user_id']), User.objects.get(username='ben').pk)

    def test_register_rejects_duplicate_email_case_insensitive(self):
        User.objects.create_user('ana', 'ana@example.com', 'S3cure-pass-123')
        response = self.client.post(reverse('accounts:register'), {
            'username': 'ana2', 'email': 'ANA@example.com',
            'password1': 'S3cure-pass-123', 'password2': 'S3cure-pass-123',
        })
        self.assertContains(response, 'An account with this email already exists.')

    def test_register_as_fixer_joins_fixers_group(self):
        self.client.post(reverse('accounts:register'), {
            'username': 'fred', 'email': 'fred@example.com', 'role': 'fixer',
            'password1': 'S3cure-pass-123', 'password2': 'S3cure-pass-123',
        })
        self.assertQuerySetEqual(User.objects.get(username='fred').groups.all(), [Group.objects.get(name='Fixers')])
