from django.views.generic import ListView

from accounts.models import User

from .models import Skill


class FixerDirectoryView(ListView):
    """Volunteer fixers (members of the Fixers group), optionally only those with one skill (?skill=<slug>)."""

    template_name = 'skills/fixer_list.html'
    context_object_name = 'fixers'
    paginate_by = 20

    def get_queryset(self):
        fixers = User.objects.filter(groups__name='Fixers').select_related('profile').prefetch_related('profile__skills')
        self.skill = Skill.objects.filter(slug=self.request.GET.get('skill')).first()
        if self.skill:
            fixers = fixers.filter(profile__skills=self.skill)
        return fixers.order_by('username')

    def get_context_data(self, **kwargs):
        return super().get_context_data(skills=Skill.objects.all(), current_skill=self.skill, **kwargs)
