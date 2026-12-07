from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group

from .models import Profile, User

ROLE_GROUPS = {'fixer': 'Fixers', 'organiser': 'Organisers'}


class RegisterForm(UserCreationForm):
    role = forms.ChoiceField(
        label='I want to',
        choices=[('visitor', 'Bring broken items'), ('fixer', 'Fix things as a volunteer'),
                 ('organiser', 'Organise repair events')],
        initial='visitor', required=False, widget=forms.RadioSelect,
    )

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

    def save(self, commit=True):
        user = super().save(commit=commit)
        group = ROLE_GROUPS.get(self.cleaned_data.get('role'))
        if commit and group:
            user.groups.add(Group.objects.get(name=group))
        return user


class ProfileForm(forms.ModelForm):
    username = forms.CharField(disabled=True, required=False, help_text='Usernames cannot be changed.')

    class Meta:
        model = Profile
        fields = ('username', 'bio', 'city', 'phone', 'avatar', 'skills')
        labels = {'bio': 'About you', 'skills': 'Repair skills'}
        help_texts = {'skills': 'Fixers: tick what you can repair so organisers can match items to you.'}
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3, 'placeholder': 'e.g. Retired electrician, happy to help with lamps.'}),
            'city': forms.TextInput(attrs={'placeholder': 'e.g. Munich or Sofia'}),
            'phone': forms.TextInput(attrs={'placeholder': '+49 151 2345678'}),
            'skills': forms.CheckboxSelectMultiple,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].initial = self.instance.user.username
