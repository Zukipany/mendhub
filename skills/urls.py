from django.urls import path

from .views import FixerDirectoryView

app_name = 'skills'

urlpatterns = [
    path('', FixerDirectoryView.as_view(), name='fixer_list'),
]
