from django.urls import path

from . import views

app_name = 'repairs'

urlpatterns = [
    path('', views.ItemListView.as_view(), name='item_list'),
    path('new/', views.ItemCreateView.as_view(), name='item_create'),
    path('<int:pk>/', views.ItemDetailView.as_view(), name='item_detail'),
    path('<int:pk>/edit/', views.ItemUpdateView.as_view(), name='item_update'),
    path('<int:pk>/delete/', views.ItemDeleteView.as_view(), name='item_delete'),
    path('bookings/', views.MyBookingsView.as_view(), name='booking_list'),
    path('bookings/new/', views.BookingCreateView.as_view(), name='booking_create'),
    path('bookings/<int:pk>/cancel/', views.BookingCancelView.as_view(), name='booking_cancel'),
    path('bookings/<int:pk>/log/', views.RepairLogCreateView.as_view(), name='log_create'),
    path('logs/<int:pk>/', views.RepairLogDetailView.as_view(), name='log_detail'),
    path('impact/', views.ImpactView.as_view(), name='impact'),
]
