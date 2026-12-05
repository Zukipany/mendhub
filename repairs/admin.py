from django.contrib import admin

from .models import Booking, Item, RepairLog


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'status', 'created_at')
    list_filter = ('status', 'skills_needed')
    search_fields = ('title', 'description')
    filter_horizontal = ('skills_needed',)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('item', 'event', 'created_at')
    list_select_related = ('item', 'event')


@admin.register(RepairLog)
class RepairLogAdmin(admin.ModelAdmin):
    list_display = ('booking', 'fixer', 'outcome', 'created_at')
    list_filter = ('outcome',)
