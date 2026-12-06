from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Skill


class FixerDirectoryTests(TestCase):
    def test_lists_only_fixers_and_filters_by_skill(self):
        fixers = Group.objects.get(name='Fixers')
        electrics = Skill.objects.create(name='Electrics', slug='electrics')
        ida = User.objects.create_user('ida', 'ida@example.com', 'S3cure-pass-123')
        tom = User.objects.create_user('tom', 'tom@example.com', 'S3cure-pass-123')
        User.objects.create_user('vic', 'vic@example.com', 'S3cure-pass-123')  # visitor, never listed
        ida.groups.add(fixers)
        tom.groups.add(fixers)
        ida.profile.skills.add(electrics)
        url = reverse('skills:fixer_list')
        self.assertQuerySetEqual(self.client.get(url).context['fixers'], [ida, tom])
        self.assertQuerySetEqual(self.client.get(url, {'skill': 'electrics'}).context['fixers'], [ida])
