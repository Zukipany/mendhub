from django.contrib import admin

from .models import RepairCafe, RepairEvent


class RepairEventInline(admin.TabularInline):
    model = RepairEvent
    extra = 0
    fields = ('title', 'starts_at', 'ends_at', 'capacity')


@admin.register(RepairCafe)
class RepairCafeAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'owner')
    list_filter = ('city',)
    search_fields = ('name', 'city', 'address')
    inlines = [RepairEventInline]


@admin.register(RepairEvent)
class RepairEventAdmin(admin.ModelAdmin):
    list_display = ('title', 'cafe', 'starts_at', 'capacity')
    list_filter = ('cafe__city',)
    date_hierarchy = 'starts_at'
    filter_horizontal = ('volunteers',)
