from django import forms
from django.utils import timezone

from skills.models import Skill

from .models import Booking, Item, RepairLog


class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ('title', 'description', 'photo', 'weight_kg', 'skills_needed', 'status')
        labels = {'title': 'What is broken?', 'weight_kg': 'Approximate weight (kg)', 'skills_needed': 'Skills it probably needs'}
        help_texts = {
            'description': 'Describe the fault: what happens, since when, anything you already tried.',
            'weight_kg': 'Optional. Used for the "saved from landfill" statistics.',
            'status': 'Updated automatically when the item is booked or repaired.',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Toaster that does not heat'}),
            'description': forms.Textarea(attrs={'rows': 4}),
            'skills_needed': forms.CheckboxSelectMultiple,
        }
        error_messages = {'title': {'required': 'Tell us what the item is.'}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['status'].disabled = True


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ('item', 'event')
        labels = {'item': 'Your item', 'event': 'Repair event'}
        error_messages = {'item': {'required': 'Pick the item you want to bring.'}}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['item'].queryset = user.items.filter(status=Item.Status.WAITING)
        self.fields['event'].queryset = self.fields['event'].queryset.filter(starts_at__gt=timezone.now())


class RepairLogForm(forms.ModelForm):
    class Meta:
        model = RepairLog
        fields = ('booking', 'outcome', 'notes')
        labels = {'booking': 'Booked item', 'notes': 'What did you do?'}
        help_texts = {'notes': 'Parts replaced, tips for the owner, why it could not be fixed.'}
        widgets = {'notes': forms.Textarea(attrs={'rows': 4})}
        error_messages = {'outcome': {'required': 'Choose how the repair went.'}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['booking'].disabled = True  # the booking is chosen by the page the fixer came from


class ItemSearchForm(forms.Form):
    q = forms.CharField(label='Search', required=False, widget=forms.TextInput(attrs={'placeholder': 'e.g. lamp'}))
    skill = forms.ModelChoiceField(Skill.objects.all(), required=False, empty_label='Any skill')
    status = forms.ChoiceField(choices=[('', 'Any status'), *Item.Status.choices], required=False)
    sort = forms.ChoiceField(choices=[('new', 'Newest first'), ('old', 'Oldest first'), ('title', 'Title A–Z')], required=False)
    SORTS = {'new': '-created_at', 'old': 'created_at', 'title': 'title'}

    def filter(self, items):
        if not self.is_valid():
            return items
        data = self.cleaned_data
        if data['q']:
            items = items.filter(title__icontains=data['q']) | items.filter(description__icontains=data['q'])
        if data['skill']:
            items = items.filter(skills_needed=data['skill'])
        if data['status']:
            items = items.filter(status=data['status'])
        return items.distinct().order_by(self.SORTS.get(data['sort'], '-created_at'))
