from django import forms
from django.contrib.auth import get_user_model

from .models import RepairCafe, RepairEvent

DATETIME_WIDGET = forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M')


class RepairCafeForm(forms.ModelForm):
    class Meta:
        model = RepairCafe
        fields = ('name', 'address', 'city', 'image')
        labels = {'name': 'Café name', 'image': 'Photo of the venue'}
        help_texts = {'image': 'Optional. A photo helps visitors find the place.'}
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Repair Café Schwabing'}),
            'address': forms.TextInput(attrs={'placeholder': 'Street and number'}),
            'city': forms.TextInput(attrs={'placeholder': 'e.g. Munich or Sofia'}),
        }
        error_messages = {'name': {'required': 'Give your café a name.'}}

    def clean_city(self):
        return self.cleaned_data['city'].strip().title()


class RepairEventForm(forms.ModelForm):
    class Meta:
        model = RepairEvent
        fields = ('cafe', 'title', 'starts_at', 'ends_at', 'capacity', 'volunteers')
        labels = {'cafe': 'Repair café', 'starts_at': 'Starts', 'ends_at': 'Ends', 'volunteers': 'Volunteer fixers'}
        help_texts = {'volunteers': 'Only members of the Fixers group are listed.'}
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Saturday Repair Morning'}),
            'starts_at': DATETIME_WIDGET,
            'ends_at': DATETIME_WIDGET,
            'volunteers': forms.CheckboxSelectMultiple,
        }
        error_messages = {'capacity': {'min_value': 'At least one item must fit in.'}}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cafe'].queryset = RepairCafe.objects.filter(owner=user)
        self.fields['volunteers'].queryset = get_user_model().objects.filter(groups__name='Fixers')
        if self.instance.pk:
            # Moving an event to another café would orphan its bookings' context, so it is fixed after creation.
            self.fields['cafe'].disabled = True


class EventFilterForm(forms.Form):
    SORTS = {'soon': 'starts_at', 'late': '-starts_at', 'city': 'cafe__city'}

    city = forms.CharField(required=False, widget=forms.TextInput(attrs={'placeholder': 'e.g. Munich or Sofia'}))
    date = forms.DateField(label='On or after', required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    sort = forms.ChoiceField(choices=[('soon', 'Soonest first'), ('late', 'Latest first'), ('city', 'City')], required=False)

    def filter(self, events):
        if not self.is_valid():
            return events
        data = self.cleaned_data
        if data['city']:
            events = events.filter(cafe__city__iexact=data['city'].strip())
        if data['date']:
            events = events.filter(starts_at__date__gte=data['date'])
        return events.order_by(self.SORTS.get(data['sort'], 'starts_at'))
