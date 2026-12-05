from django.contrib.auth.mixins import UserPassesTestMixin


class OwnerRequiredMixin(UserPassesTestMixin):
    """Only the object's owner may continue: anonymous users go to login, others get 403."""

    def test_func(self):
        return self.get_object().owner == self.request.user
