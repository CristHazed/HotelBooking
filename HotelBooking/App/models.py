import uuid
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta, datetime, time
from django.db import models
from django.contrib.auth.models import User

import math
from .exceptions import (
    HotelBookingError,
    InvalidPackError,
    InvalidPackQuantityError,
    InvalidStayDurationError,
    InvalidParticipantsCount,
    InvalidRoomSelectionError,
    OccupiedRoomBookingError,
    CancellationWindowExpiredError,
    )


# Create your models here.

# Users Information
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    fullname = models.CharField(max_length=150)
    email = models.EmailField(max_length=254)
    phone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.fullname} ({self.user_id})"

# Room Models
class Room(models.Model):
    ROOM_TYPES = [
        ('Standard', 'Standard Room'),
        ('Deluxe', 'Deluxe / Suite'),
        ('VIP', 'Important Guest'),
    ]
    name = models.CharField(max_length=150)                                                     # Name of the Room
    room_number = models.IntegerField(default=200)                                              # Room number
    room_type = models.CharField(max_length=50, choices=ROOM_TYPES, default='Standard')         # ROOM_TYPES
    capacity = models.IntegerField()                                                            # Capacity (1-4)
    extra_guest = models.IntegerField(default=0, editable=False)                                # Extra guest count
    is_available = models.BooleanField(default=True)                                            # Room availability
    price_per_night = models.IntegerField(default=0)                                            # Room Price
    room_description = models.TextField(max_length=5000, default='Failed to load description')  # Room Description
    image = models.ImageField(upload_to='rooms/', null=True, blank=True)                   # Room Images

    @property
    def gallery_images(self):
        return RoomVariantImage.objects.filter(
            room_type=self.room_type,
            capacity=self.capacity,
        )

    # Books the rooms
    def book(self):
        if self.is_available:
            self.is_available = False
            self.save()
            return True
        return False

    # Cancellation room status update
    def release(self):
        self.is_available = True
        self.save()

    def __str__(self):
        status = "Available" if self.is_available else "Booked"
        return f"{self.name} (Capacity: {self.capacity}) : [{status}]"
    
    def get_recommended_extra_guest(self):
        if not self.capacity or self.capacity < 1:
            return 0
        return self.capacity // 3
        
    def validate_extra_guest(self):
        if self.capacity is None or self.capacity < 1:
            raise InvalidRoomSelectionError("Room capacity must be at least 1.")
        
        self.extra_guest = self.get_recommended_extra_guest()
    
    def save(self, *args, **kwargs):
        self.validate_extra_guest()
        super().save(*args, **kwargs)

    def calculate_rate(self, stay_duration, guest_count):
        proxy_map = {
            'Standard': (StandardRoom, 'calculate_StandardRate'),
            'Deluxe': (DeluxeRoom, 'calculate_DeluxeRate'),
            'VIP': (VIPRoom, 'calculate_VIPRate'),
        }
        
        proxy_cls, method_name = proxy_map.get(self.room_type, (StandardRoom, 'calculate_StandardRate'),)
        
        proxy_room = proxy_cls(
            id=self.id,
            name=self.name,
            room_number=self.room_number,
            room_type=self.room_type,
            capacity=self.capacity,
            extra_guest=self.extra_guest,
            price_per_night=self.price_per_night,
        )
        return getattr(proxy_room, method_name)(stay_duration, guest_count)
    
    def get_booked_dates(self):
        bookings = (
            self.booking_set
            .exclude(status__iexact="Cancelled")
            .select_related("user")
            .order_by("booking_date")
        )
        
        booked_ranges = []
        booked_dates = set()
        
        for booking in bookings:
            start_date = booking.booking_date.date()
            end_date = booking.checkout_date.date()
            
            booked_ranges.append({
                "reservation_number": booking.reservation_number,
                "guest": booking.user.get_full_name() or booking.user.username,
                "check_in": start_date,
                "check_out": end_date,
                "status": booking.current_status,
            })
            
            current = start_date
            while current < end_date:
                booked_dates.add(current)
                current += timedelta(days=1)
                
            if start_date == end_date:
                booked_dates.add(start_date)
        
        return {
            "room": self,
            "booked_ranges": booked_ranges,
            "booked_dates": sorted(booked_dates),
            "is_currently_booked": len(booked_ranges) > 0,
        }
    
    @classmethod
    def get_all_rooms_schedule(cls):
        rooms = cls.objects.prefetch_related("booking_set__user").order_by("room_type", "room_number")
        return [room.get_booked_dates() for room in rooms]
        
class StandardRoom(Room):
    class Meta:
        proxy = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.extra_guest_fee = Decimal('300.00')
        if not self.pk:
            self.room_type = 'Standard'
            if self.capacity is None:
                self.capacity = 1

    def calculate_StandardRate(self, stay_duration, guest_count):
        if stay_duration <= 0:
            raise InvalidStayDurationError("Stay duration must be greater than 0.")
        if guest_count < 1:
            raise InvalidParticipantsCount("Guest count must be at least 1.")
        
        max_guests = self.capacity + self.extra_guest
        if guest_count > max_guests:
            raise InvalidParticipantsCount(f"Standard room allows up to {max_guests} guests ({self.capacity} base  + {self.extra_guest} extra).")

        total_rate = Decimal(self.price_per_night) * stay_duration
        
        if guest_count > self.capacity:
            extra_guest = guest_count - self.capacity
            total_rate += extra_guest * self.extra_guest_fee
            
        return total_rate
        
class DeluxeRoom(Room):
    class Meta:
        proxy = True
            
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.extra_guest_fee = Decimal('75.00')
        if not self.pk:
            self.room_type = 'Deluxe'
            if self.capacity is None:
                self.capacity = 3
        
    def calculate_DeluxeRate(self, stay_duration, guest_count):
        if stay_duration <= 0:
            raise InvalidStayDurationError("Stay duration must be greater than 0.")
        if guest_count < 1:
            raise InvalidParticipantsCount("Guest count must be at least 1.")
        
        max_guest = self.capacity + self.extra_guest
        if guest_count > max_guest:
            raise InvalidParticipantsCount(f"Deluxe room allows up to {max_guest} guests ({self.capacity} base + {self.extra_guest} extra).")
        
        total_rate = Decimal(self.price_per_night) * stay_duration
        
        if guest_count > self.capacity:
            extra_guest = guest_count - self.capacity
            total_rate += extra_guest * self.extra_guest_fee
            
        return total_rate
    
class VIPRoom(Room):
    class Meta:
        proxy = True
            
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.extra_guest_fee = Decimal('100.00')
        if not self.pk:
            self.room_type = 'VIP'
            if self.capacity is None:
                self.capacity = 4
        
    def calculate_VIPRate(self, stay_duration, guest_count):
        if stay_duration <= 0:
            raise InvalidStayDurationError("Stay duration must be greater than 0.")
        if guest_count < 1:
            raise InvalidParticipantsCount("Guest count must be at least 1.")
        
        max_guests = self.capacity + self.extra_guest
        if guest_count > max_guests:
            raise InvalidParticipantsCount(f"VIP room allows up to {max_guests} guests ({self.capacity} base + {self.extra_guest} extra).")
        
        total_rate = Decimal(self.price_per_night) * stay_duration
        
        if guest_count > self.capacity:
            extra_guest = guest_count - self.capacity
            total_rate += extra_guest * self.extra_guest_fee
            
        return total_rate

class RoomVariantImage(models.Model):
    room_type = models.CharField(max_length=50, choices=Room.ROOM_TYPES)
    capacity = models.IntegerField()
    image = models.ImageField(upload_to='rooms/variants/')
    caption = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['room_type', 'capacity', 'id']

    def __str__(self):
        return f"{self.get_room_type_display()} (Cap: {self.capacity}) - {self.caption or self.image.name}"

class RoomImage(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='rooms/gallery/')

    def __str__(self):
        return f"Image for {self.room.name}"
    
class RoomCalendar(Room):
    class Meta:
        proxy = True
        verbose_name = "Room Calendar"
        verbose_name_plural = "Room Calendars"
    
class Itinerarie(models.Model):
    CATEGORIES = [
        ("adventure", "Adventure"),
        ("wellness", "Wellness"),
        ("dining", "Dining"),
        ("leisure", "Leisure"),
    ]

    PACKAGE = [
        ('Per person', 'Person'),
        ('Per group', 'Group'),
    ]

    pack_id = models.CharField(max_length=30, default='None')
    pack_name = models.CharField(max_length=50)
    pack_category = models.CharField(max_length=20, choices=CATEGORIES, default='Unassigned')
    price = models.IntegerField(default=0)
    summary = models.CharField(max_length=500, default='After-hours Observatory Deck and guided telescope')
    inclusions = models.JSONField(default=list, null=True, blank=True)
    price_note = models.CharField(max_length=20, choices=PACKAGE, default='Per person')
    participants = models.IntegerField(default=0)
    itinerary_total = models.IntegerField(default=0)

    def calculate_total(self, participant_count):
        if participant_count < 1:
            raise InvalidParticipantsCount
        if self.price_note == "Per group":
            return self.price * math.ceil(participant_count / 6)
        return self.price * participant_count

    def calc_itinerary_cost(self):
        self.itinerary_total = self.calculate_total(self.participants)
        return self.itinerary_total
    def __str__(self):
            return self.pack_name
    

# Booking Structure / Booking Handler
class Booking(models.Model):
    reservation_number = models.CharField(max_length=20, unique=True, blank=True)   # Unique Reservations number generated from UUID
    user = models.ForeignKey(User, on_delete=models.CASCADE)                        # Tracks the current active / logged in user
    venue = models.ForeignKey(Room, on_delete=models.CASCADE)                       # Selects the room info the user chose
    booking_date = models.DateTimeField()                                           # The reservation date selected by user
    checkout_date = models.DateTimeField()                                          # Check_out date selected by user
    status = models.CharField(max_length=50, default='Confirmed')                   # Status of the booking
    created_at = models.DateTimeField(auto_now_add=True)                            # Uploads when the booking was created
    itineraries = models.ManyToManyField(Itinerarie,blank=True)
    total_cost = models.IntegerField(default=0)
    guest_count = models.PositiveIntegerField(default=1)
    itinerary_participants = models.JSONField(default=dict, blank=True)

    # Custom save function to save ref number or reservation number
    def save(self, *args, **kwargs):
        if not self.reservation_number:
            unique_code = uuid.uuid4().hex[:8].upper()
            self.reservation_number = f"RES-{unique_code}"

        # saves the booking and checkout date and defaults the time to standard 11pm checkout and 2pm checkin
        if self.booking_date:
            if not isinstance(self.booking_date, datetime):
                self.booking_date = datetime.combine(self.booking_date, time(14, 0, 0))

        if self.checkout_date:
            if not isinstance(self.checkout_date, datetime):
                self.checkout_date = datetime.combine(self.checkout_date, time(11, 0, 0))
        super().save(*args, **kwargs)
        
    @property
    def can_cancel(self):
        if self.status.lower() in ['completed', 'cancelled']:
            return False
        now = timezone.now()
        booking_dt = self.booking_date
        if timezone.is_naive(booking_dt):
            booking_dt = timezone.make_aware(booking_dt)
        return (booking_dt - now) >= timedelta(hours=72)

    @property
    def can_cancel(self):
        if self.status.casefold() in {"completed", "cancelled"}:
            return False
        booking_dt = self.booking_date
        if timezone.is_naive(booking_dt):
            booking_dt = timezone.make_aware(booking_dt)
        return booking_dt - timezone.now() >= timedelta(hours=72)
    # Function if cancellation is requested
    def cancellation(self):
        if not self.can-self.can_cancel:
            raise CancellationWindowExpiredError("Bookings can only be cancelled at least 72 hours before check-in.")
        self.status = 'Cancelled'
        self.venue.release()        # release() is taken from Room object
        self.save()

    @property
    def total_price(self):
        nights = max(
            (self.checkout_date.date() - self.booking_date.date()).days,
            0,
        )
        guests = getattr(self, "guest_count", self.venue.capacity)
        room_cost = self.venue.calculate_rate(nights, guests)
        itinerary_cost = sum(
            itinerary.calculate_total(int(participant_counts.get(str(itinerary.pk), 1)))
            for itinerary in self.itineraries.all()
        )
        return room_cost + itinerary_cost
    @property
    def current_status(self):
        now = timezone.now()
        
        # If already completed or cancelled, keep that status
        if self.status.casefold() in {'completed', 'cancelled'}:
            return self.status.title()
            
        # If the checkout time has passed -> Completed
        if now > self.checkout_date:
            return 'Completed'
            
        # If booking date is within the next 24 hours or now -> Upcoming
        elif now <= self.booking_date <= (now + timedelta(hours=24)):
            return 'Upcoming'
            
        # default back to Confirmed
        return self.status

    def __str__(self):
        return f"[{self.reservation_number}] {self.user.username} booked {self.venue.name}"

# GUEST MODEL
class Guest:
    def __init__(self, name):
        if not name or not name.strip():
            raise ValueError("Guest name cannot be empty.")
        self.name = name.strip()
