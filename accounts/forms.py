from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')
        help_texts = {'username': 'Letters, digits and @/./+/-/_ only. Shown on your repair logs.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].widget.attrs['placeholder'] = 'you@example.com'
        self.fields['first_name'].widget.attrs['placeholder'] = 'Optional'
        self.fields['last_name'].widget.attrs['placeholder'] = 'Optional'

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email
