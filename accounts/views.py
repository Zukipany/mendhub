from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, UpdateView

from .forms import ProfileForm, RegisterForm
from .models import User


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = 'accounts/register.html'
    success_url = reverse_lazy('home')

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, 'Welcome to Mendhub!')
        return response


class ProfileDetailView(DetailView):
    """Public profile page; looked up by username so URLs are readable."""

    model = User
    slug_field = slug_url_kwarg = 'username'
    context_object_name = 'member'
    template_name = 'accounts/profile_detail.html'
    queryset = User.objects.select_related('profile').prefetch_related('profile__skills', 'groups')


class ProfileUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    """Edit your own profile. The object always comes from request.user, so no pk in the URL can be tampered with."""

    form_class = ProfileForm
    template_name = 'form_page.html'
    success_message = 'Profile updated.'

    def get_object(self, queryset=None):
        return self.request.user.profile
