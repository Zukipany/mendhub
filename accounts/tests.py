from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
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

    def test_form_help_errors_and_radio_group_are_labelled_for_screen_readers(self):
        response = self.client.post(reverse('accounts:register'), {})
        self.assertContains(response, 'aria-describedby="id_username_helptext id_username_error"')
        self.assertContains(response, ' id="id_username_helptext"')
        self.assertContains(response, ' id="id_username_error"')
        self.assertContains(response, '<legend class="form-label fs-6">I want to</legend>')
        self.assertNotContains(response, 'for=""')


class ErrorPageTests(TestCase):
    @override_settings(DEBUG=False)
    def test_missing_url_uses_custom_404(self):
        response = self.client.get('/no-such-page/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')
        self.assertContains(response, 'Page not found', status_code=404)


class ProfilePageTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user('ana', 'ana@example.com', 'S3cure-pass-123')

    def test_profile_page_is_public(self):
        self.ana.profile.city = 'Munich'
        self.ana.profile.save()
        response = self.client.get(reverse('accounts:profile', args=['ana']))
        self.assertContains(response, 'Munich')

    def test_edit_changes_own_profile_only_and_username_is_read_only(self):
        self.client.force_login(self.ana)
        response = self.client.post(reverse('accounts:profile_edit'), {'username': 'hacker', 'bio': 'Fixes lamps'})
        self.assertRedirects(response, reverse('accounts:profile', args=['ana']))
        self.ana.refresh_from_db()
        self.assertEqual((self.ana.username, self.ana.profile.bio), ('ana', 'Fixes lamps'))

    def test_edit_requires_login(self):
        self.assertEqual(self.client.get(reverse('accounts:profile_edit')).status_code, 302)
