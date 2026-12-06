from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from mendhub.mixins import OwnerRequiredMixin

from .forms import EventFilterForm, RepairCafeForm, RepairEventForm
from .models import RepairCafe, RepairEvent


class CafeListView(ListView):
    model = RepairCafe
    paginate_by = 12


class CafeDetailView(DetailView):
    model = RepairCafe


class CafeCreateView(PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    model = RepairCafe
    form_class = RepairCafeForm
    permission_required = 'events.add_repaircafe'
    template_name = 'form_page.html'
    extra_context = {'noun': 'repair café'}
    success_message = 'Café "%(name)s" created.'

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class CafeUpdateView(OwnerRequiredMixin, SuccessMessageMixin, UpdateView):
    model = RepairCafe
    form_class = RepairCafeForm
    template_name = 'form_page.html'
    success_message = 'Café updated.'


class CafeDeleteView(OwnerRequiredMixin, SuccessMessageMixin, DeleteView):
    model = RepairCafe
    template_name = 'confirm_delete.html'
    extra_context = {'warning': 'All its events and their bookings will be deleted too.'}
    success_url = reverse_lazy('events:cafe_list')
    success_message = 'Café deleted.'


class EventListView(ListView):
    model = RepairEvent
    paginate_by = 12

    def get_queryset(self):
        self.filter_form = EventFilterForm(self.request.GET or None)
        return self.filter_form.filter(RepairEvent.objects.filter(ends_at__gte=timezone.now()).select_related('cafe'))

    def get_context_data(self, **kwargs):
        return super().get_context_data(filter_form=self.filter_form, **kwargs)


class EventDetailView(DetailView):
    model = RepairEvent
    queryset = RepairEvent.objects.select_related('cafe').prefetch_related('volunteers')


class EventFormMixin:
    model = RepairEvent
    form_class = RepairEventForm
    template_name = 'form_page.html'

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), 'user': self.request.user}


class EventCreateView(PermissionRequiredMixin, SuccessMessageMixin, EventFormMixin, CreateView):
    permission_required = 'events.add_repairevent'
    extra_context = {'noun': 'repair event'}
    success_message = 'Event "%(title)s" created.'


class EventUpdateView(OwnerRequiredMixin, SuccessMessageMixin, EventFormMixin, UpdateView):
    success_message = 'Event updated.'


class EventDeleteView(OwnerRequiredMixin, SuccessMessageMixin, DeleteView):
    model = RepairEvent
    template_name = 'confirm_delete.html'
    extra_context = {'warning': 'All bookings for this event will be cancelled.'}
    success_url = reverse_lazy('events:event_list')
    success_message = 'Event deleted.'
