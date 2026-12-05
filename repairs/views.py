from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from mendhub.mixins import OwnerRequiredMixin

from .forms import ItemForm, ItemSearchForm
from .models import Item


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
