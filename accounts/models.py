from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse


class User(AbstractUser):
    """Extends the built-in user. Email is required and unique so it can be used for notifications."""

    email = models.EmailField(unique=True)

    def __str__(self):
        return self.get_full_name() or self.username

    def get_absolute_url(self):
        return reverse('accounts:profile', args=[self.username])


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True, max_length=500)
    city = models.CharField(max_length=80, blank=True)
    phone = models.CharField(
        max_length=20,
        blank=True,
        validators=[RegexValidator(r'^\+?[0-9 ]{6,20}$', 'Enter a valid phone number, e.g. +49 151 2345678.')],
    )
    avatar = models.ImageField(upload_to='avatars/', blank=True)
    skills = models.ManyToManyField('skills.Skill', blank=True, related_name='profiles')

    def __str__(self):
        return f'Profile of {self.user}'

    def get_absolute_url(self):
        return reverse('accounts:profile', args=[self.user.username])
