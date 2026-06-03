from django.contrib import admin
from .models import UserProfile, Location, Order

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'sustainability_score', 'phone_number']
    list_filter = ['role']

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ['name', 'location_id', 'small_box_stock', 'medium_box_stock', 'large_box_stock']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['pk', 'user', 'location', 'status', 'collection_code', 'order_date']
    list_filter = ['status', 'location']
    search_fields = ['user__username', 'collection_code']
