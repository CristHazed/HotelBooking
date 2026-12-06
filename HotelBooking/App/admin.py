from django.contrib import admin

# Register your models here.
from django.contrib import admin
from django.utils.html import format_html_join
from .models import Room, Booking, UserProfile, Itinerarie, RoomVariantImage, RoomCalendar

import calendar
from datetime import date
from django.template.response import TemplateResponse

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
    
@admin.register(RoomCalendar)
class RoomCalendarAdmin(admin.ModelAdmin):
    change_list_template = "page/room_calendar.html"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        today = date.today()
        try:
            year = int(request.GET.get("year", today.year))
            month = int(request.GET.get("month", today.month))
        except (TypeError, ValueError):
            year, month = today.year, today.month

        if month < 1:
            month, year = 12, year - 1
        elif month > 12:
            month, year = 1, year + 1

        rooms = list(Room.objects.order_by("room_type", "room_number", "name"))
        selected_room_id = request.GET.get("room")
        selected_room = next(
            (r for r in rooms if str(r.id) == str(selected_room_id)),
            rooms[0] if rooms else None,
        )

        booked_dates = set()
        booked_ranges = []
        if selected_room:
            schedule = selected_room.get_booked_dates()
            booked_dates = set(schedule["booked_dates"])
            booked_ranges = schedule["booked_ranges"]

        cal = calendar.Calendar(firstweekday=6)
        month_weeks = []
        for week in cal.monthdatescalendar(year, month):
            row = []
            for d in week:
                row.append({
                    "date": d,
                    "day": d.day,
                    "in_month": d.month == month,
                    "is_booked": d in booked_dates,
                    "is_today": d == today,
                })
            month_weeks.append(row)

        prev_month, prev_year = (12, year - 1) if month == 1 else (month - 1, year)
        next_month, next_year = (1, year + 1) if month == 12 else (month + 1, year)

        context = {
            **self.admin_site.each_context(request),
            "title": "Room Availability Calendar",
            "rooms": rooms,
            "selected_room": selected_room,
            "booked_ranges": booked_ranges,
            "month_weeks": month_weeks,
            "month_name": f"{calendar.month_name[month]} {year}",
            "year": year,
            "month": month,
            "prev_year": prev_year,
            "prev_month": prev_month,
            "next_year": next_year,
            "next_month": next_month,
        }
        return TemplateResponse(request, self.change_list_template, context)
            
admin.site.register(Booking)
admin.site.register(UserProfile)
admin.site.register(Itinerarie)
