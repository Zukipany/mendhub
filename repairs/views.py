from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView

from events.models import RepairCafe
from mendhub.mixins import OwnerRequiredMixin

from .forms import BookingForm, ItemForm, ItemSearchForm, RepairLogForm
from .models import Booking, Item, RepairLog
from .tasks import send_booking_confirmation


class ItemListView(ListView):
    model = Item
    paginate_by = 12

    def get_queryset(self):
        self.search_form = ItemSearchForm(self.request.GET or None)
        return self.search_form.filter(Item.objects.select_related('owner').prefetch_related('skills_needed'))

    def get_context_data(self, **kwargs):
        return super().get_context_data(search_form=self.search_form, **kwargs)


class ItemDetailView(DetailView):
    model = Item


class ItemCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Item
    form_class = ItemForm
    template_name = 'form_page.html'
    extra_context = {'noun': 'item'}
    success_message = '"%(title)s" added. Book it into a repair event next.'

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class ItemUpdateView(OwnerRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Item
    form_class = ItemForm
    template_name = 'form_page.html'
    success_message = 'Item updated.'


class ItemDeleteView(OwnerRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Item
    template_name = 'confirm_delete.html'
    extra_context = {'warning': 'Its bookings and repair logs will be deleted too.'}
    success_url = reverse_lazy('repairs:item_list')
    success_message = 'Item deleted.'


class BookingCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Booking
    form_class = BookingForm
    template_name = 'form_page.html'
    extra_context = {'noun': 'booking'}
    success_message = 'Booked! See you at the event.'

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), 'user': self.request.user}

    def get_initial(self):
        return {'item': self.request.GET.get('item'), 'event': self.request.GET.get('event')}

    def form_valid(self, form):
        response = super().form_valid(form)
        Item.objects.filter(pk=self.object.item_id).update(status=Item.Status.BOOKED)
        booking_id = self.object.pk
        transaction.on_commit(lambda: send_booking_confirmation.delay(booking_id))  # only once the booking is saved
        return response


class MyBookingsView(LoginRequiredMixin, ListView):
    template_name = 'repairs/booking_list.html'

    def get_queryset(self):
        return Booking.objects.filter(item__owner=self.request.user).select_related('item', 'event__cafe', 'log')


class BookingCancelView(OwnerRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Booking
    template_name = 'confirm_delete.html'
    extra_context = {'warning': 'Your item goes back to "waiting" so you can book it elsewhere.'}
    success_url = reverse_lazy('repairs:booking_list')
    success_message = 'Booking cancelled.'

    def form_valid(self, form):
        item = self.get_object().item
        response = super().form_valid(form)
        if not item.bookings.exists():
            item.status = Item.Status.WAITING
            item.save(update_fields=['status'])
        return response


class RepairLogCreateView(PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    """A volunteer fixer of the booking's event writes the log; the item's status follows the outcome."""

    model = RepairLog
    form_class = RepairLogForm
    permission_required = 'repairs.add_repairlog'
    template_name = 'form_page.html'
    extra_context = {'noun': 'repair log'}
    success_message = 'Repair logged. Thank you!'
    ITEM_STATUS = {
        RepairLog.Outcome.FIXED: Item.Status.FIXED,
        RepairLog.Outcome.PARTLY: Item.Status.WAITING,  # can be booked again to finish the job
        RepairLog.Outcome.NOT_FIXABLE: Item.Status.NOT_FIXABLE,
    }

    def has_permission(self):
        self.booking = get_object_or_404(Booking.objects.select_related('event', 'item'), pk=self.kwargs['pk'], log__isnull=True)
        return super().has_permission() and self.booking.event.volunteers.filter(pk=self.request.user.pk).exists()

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), 'instance': RepairLog(booking=self.booking, fixer=self.request.user)}

    def form_valid(self, form):
        response = super().form_valid(form)
        Item.objects.filter(pk=self.booking.item_id).update(status=self.ITEM_STATUS[self.object.outcome])
        return response


class RepairLogDetailView(DetailView):
    model = RepairLog
    queryset = RepairLog.objects.select_related('booking__item__owner', 'booking__event__cafe', 'fixer')


class ImpactView(TemplateView):
    """Community statistics: what was repaired and how much was kept out of the landfill."""

    template_name = 'repairs/impact.html'

    def get_context_data(self, **kwargs):
        labels = dict(RepairLog.Outcome.choices)
        outcomes = RepairLog.objects.values('outcome').annotate(total=Count('id')).order_by('-total')
        return super().get_context_data(
            fixed_items=Item.objects.filter(status=Item.Status.FIXED).only('weight_kg'),
            outcomes=[(labels[row['outcome']], row['total']) for row in outcomes],
            top_cafes=RepairCafe.objects.annotate(
                repairs=Count('events__bookings__log'),
            ).filter(repairs__gt=0).order_by('-repairs')[:5],
            item_count=Item.objects.count(),
            **kwargs,
        )
