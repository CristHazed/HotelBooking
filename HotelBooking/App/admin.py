from django.contrib import admin

# Register your models here.
from django.contrib import admin
from django.utils.safestring import mark_safe
from .models import Room, Booking, UserProfile, Itinerarie, RoomVariantImage

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'room_number', 'room_type', 'capacity', 'price_per_night', 'is_available')
    list_filter = ('room_type', 'capacity', 'is_available')
    search_fields = ('name', 'room_number')
    readonly_fields = ('extra_guest',)

    class Media:
        js = ('JSFile/auto_extra_guest.js',)

@admin.register(RoomVariantImage)
class RoomVariantImageAdmin(admin.ModelAdmin):
    list_display = ('room_type', 'capacity', 'caption', 'image')
    list_filter = ('room_type', 'capacity')
    ordering = ('room_type', 'capacity', 'id')

    
admin.site.register(Booking)
admin.site.register(UserProfile)
admin.site.register(Itinerarie)