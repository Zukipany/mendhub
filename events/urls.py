from django.urls import path

from . import views

app_name = 'events'

urlpatterns = [
    path('', views.EventListView.as_view(), name='event_list'),
    path('new/', views.EventCreateView.as_view(), name='event_create'),
    path('<int:pk>/', views.EventDetailView.as_view(), name='event_detail'),
    path('<int:pk>/edit/', views.EventUpdateView.as_view(), name='event_update'),
    path('<int:pk>/delete/', views.EventDeleteView.as_view(), name='event_delete'),
    path('cafes/', views.CafeListView.as_view(), name='cafe_list'),
    path('cafes/new/', views.CafeCreateView.as_view(), name='cafe_create'),
    path('cafes/<int:pk>/', views.CafeDetailView.as_view(), name='cafe_detail'),
    path('cafes/<int:pk>/edit/', views.CafeUpdateView.as_view(), name='cafe_update'),
    path('cafes/<int:pk>/delete/', views.CafeDeleteView.as_view(), name='cafe_delete'),
]
