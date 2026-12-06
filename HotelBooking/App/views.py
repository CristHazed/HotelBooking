from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from .forms import CustomSignUpForm
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.contrib import messages
from .forms import BookingForm
from django.db import IntegrityError, transaction
from types import SimpleNamespace
from urllib.parse import urlencode
from datetime import datetime
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from django.contrib.admin.views.decorators import staff_member_required
from .models import UserProfile, Room, Booking, RoomVariantImage, Itinerarie
from django.db.models import Count, Min
from collections import defaultdict
from .exceptions import InvalidPackError, InvalidPackQuantityError, InvalidStayDurationError, InvalidParticipantsCount, HotelBookingError

from django.db.models import Q                                              # Allow for complex queries with OR conditions
from django.utils.dateparse import parse_date                               # Parse date strings into Python date objects
from django.utils import timezone                                           # Handle timezone-aware datetime objects

# Create your views here.

def _selected_itinerary_items(itineraries, participant_counts=None):
    participant_counts = participant_counts or {}
    selections = []
    for itinerary in itineraries:
        try:
            participants = max(1, int(participant_counts.get(str(itinerary.pk), 1)))
        except (TypeError, ValueError):
            participants = 1
        itinerary.selected_participants = participants
        itinerary.calculated_total = itinerary.calculate_cost_for(participants)
        selections.append(itinerary)
    return selections

def _itinerary_participants_from_query(raw_values, itinerary_ids):
    allowed_ids = {str(item_id) for item_id in itinerary_ids}
    participants = {item_id: 1 for item_id in allowed_ids}
    for raw_value in raw_values:
        item_id, separator, raw_count = raw_value.partition(":")
        if not separator or item_id not in allowed_ids:
            continue
        try:
            participants[item_id] = max(1, int(raw_count))
        except (TypeError, ValueError):
            continue
    return participants

# Landing Page Template
def landing_page(request):
    available_rooms = Room.objects.filter(is_available=True)
    room_groups = []

    for room_type, label in Room.ROOM_TYPES:
        count = available_rooms.filter(room_type=room_type).count()
        if count:
            room_groups.append({
                "value": room_type,
                "label": label,
                "count": count,
            })

    booking_form = BookingForm()
    booking_form.fields["venue"].queryset = (
        available_rooms.order_by("room_type", "name")
    )

    return render(request, "page/landing.html", {
        "booking_form": booking_form,
        "room_groups": room_groups,
    })

def room_detail(request, room_type, capacity):
    room_type_labels = dict(Room.ROOM_TYPES)
    if room_type not in room_type_labels:
        return render(request, "page/room_detail.html", {"not_found": True}, status=404)

    matching_rooms = Room.objects.filter(
        room_type=room_type,
        capacity=capacity,
        is_available=True,
    ).order_by("room_number", "id")

    sample_room = matching_rooms.first()
    if not sample_room:
        sample_room = get_object_or_404(
            Room.objects.filter(room_type=room_type, capacity=capacity).order_by("room_number", "id")
        )

    gallery_images = list(
        RoomVariantImage.objects.filter(
            room_type=room_type,
            capacity=capacity,
        ).order_by("id")
    )

    extra_guest_count = sample_room.get_recommended_extra_guest()

    context = {
        "room_type": room_type,
        "class_label": room_type_labels[room_type],
        "capacity": capacity,
        "extra_guest_count": extra_guest_count,
        "maximum_guest_count": capacity + extra_guest_count,
        "available_count": matching_rooms.count(),
        "sample_room": sample_room,
        "gallery_images": gallery_images,
        "first_image": gallery_images[0] if gallery_images else None,
    }
    return render(request, "page/room_detail.html", context)

# Sign Up Template
def signup_view(request):
    next_url = _safe_next_url(request, "homepage")

    if request.method == "POST":
        form = CustomSignUpForm(request.POST)

        if form.is_valid():
            try:
                form.save()
            except IntegrityError:
                form.add_error(
                    None,
                    "We couldn't create your account. Please check your details and try again.",
                )
            else:
                messages.success(
                    request,
                    "Your account was created successfully. Please sign in.",
                )
                login_url = reverse("login")
                query = urlencode({"next": next_url})
                return redirect(f"{login_url}?{query}")
    else:
        form = CustomSignUpForm()

    return render(
        request,
        "page/signup.html",
        {"form": form, "next_url": next_url},
    )
# Login Page Template
def login_view(request):
    next_url = _safe_next_url(request, "homepage")

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect(next_url)
    else:
        form = AuthenticationForm()

    return render(
        request,
        "page/login.html",
        {"form": form, "next_url": next_url},
    )
# Log In required Templates
def homepage(request):
    available_rooms = Room.objects.filter(is_available=True)
    room_type_labels = dict(Room.ROOM_TYPES)

    # Sidebar counts by room_type
    room_groups = []
    for room_type, label in Room.ROOM_TYPES:
        count = available_rooms.filter(room_type=room_type).count()
        if count:
            room_groups.append({
                "value": room_type,
                "label": label,
                "count": count,
            })

    # Group cards by class (room_type) and capacity
    grouped_rooms_qs = (
        available_rooms
        .values("room_type", "capacity")
        .annotate(available_count=Count("id"), min_price=Min("price_per_night"))
        .order_by("room_type", "capacity")
    )

    variant_images_by_key = defaultdict(list)
    for variant_img in RoomVariantImage.objects.order_by("room_type", "capacity", "id"):
        variant_images_by_key[(variant_img.room_type, variant_img.capacity)].append(variant_img)

    rooms = [
        {
            "room_type": item["room_type"],
            "class_label": room_type_labels.get(item["room_type"], item["room_type"]),
            "capacity": item["capacity"],
            "min_price": item["min_price"],
            "available_count": item["available_count"],
            "gallery_images": variant_images_by_key.get((item["room_type"], item["capacity"]), []),
        }
        for item in grouped_rooms_qs
    ]

    booking_form = BookingForm()
    booking_form.fields["venue"].queryset = (
        available_rooms.order_by("room_type", "name")
    )

    return render(request, "page/home.html", {
        "booking_form": booking_form,
        "room_groups": room_groups,
        "available_rooms_count": available_rooms.count(),
        "rooms": rooms,
    })


def _safe_next_url(request, fallback_name="user_info"):
    """Return a same-site next URL or fall back to a named route."""
    candidate = request.POST.get("next") or request.GET.get("next")

    if candidate and url_has_allowed_host_and_scheme(
        candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate

    return reverse(fallback_name)


def booking_auth_required(request):
    next_url = _safe_next_url(request)

    if request.user.is_authenticated:
        return redirect(next_url)

    return render(
        request,
        "page/user_auth.html",
        {"next_url": next_url},
    )


@login_required(login_url="booking_auth_required")
def payment(request):
    draft = request.session.get("booking_draft")
    guest = request.session.get("booking_guest", {})

    if not draft or not guest:
        messages.error(request, "Complete your room and guest details first.")
        return redirect("homepage")
    
    guest_count = int(draft.get("guest_count", 1))

    if request.method == "POST":
        with transaction.atomic():
            # Lock the room while creating the booking so it can't be booked
            # twice at the same time.
            room = get_object_or_404(
                Room.objects.select_for_update(),
                pk=draft["venue_id"],
                is_available=True,
            )

            checkin = datetime.fromisoformat(draft["booking_date"])
            checkout = datetime.fromisoformat(draft["checkout_date"])

            itineraries = _selected_itinerary_items(
                Itinerarie.objects.filter(pk__in=draft.get("itinerary_ids", [])),
                draft.get("itinerary_participants", {}),
            )

            nights = max((checkout.date() - checkin.date()).days, 1)
            room_total_with_extra = room.calculate_rate(nights, guest_count)
            itinerary_subtotal = sum(item.calculated_total for item in itineraries)
            total = room_total_with_extra + itinerary_subtotal

            booking = Booking.objects.create(
                user=request.user,
                venue=room,
                guest_count=guest_count,
                itinerary_participants={
                    str(item.pk): item.selected_participants for item in itineraries
                },
                booking_date=checkin,
                checkout_date=checkout,
                status="Confirmed",
                total_cost=total,
            )
            booking.itineraries.set(itineraries)

            room.is_available = False
            room.save(update_fields=["is_available"])

        # Clear this draft only after the booking has been saved.
        request.session.pop("booking_draft", None)
        request.session.pop("booking_guest", None)

        return redirect("booking_success",reservation_number=booking.reservation_number)

    # GET request: display the demo payment screen and booking summary.
    room = get_object_or_404(
        Room,
        pk=draft["venue_id"],
        is_available=True,
    )

    checkin = datetime.fromisoformat(draft["booking_date"])
    checkout = datetime.fromisoformat(draft["checkout_date"])
    selected_itineraries = _selected_itinerary_items(
        Itinerarie.objects.filter(pk__in=draft.get("itinerary_ids", [])),
        draft.get("itinerary_participants", {}),
    )

    nights = max((checkout.date() - checkin.date()).days, 1)
    room_subtotal = room.price_per_night * nights
    room_total_with_extra = room.calculate_rate(nights, guest_count)
    extra_guest_fee = room_total_with_extra - room_subtotal
    extra_guest_count = max(guest_count - room.capacity, 0)
    included_guest_count = min(guest_count, room.capacity)
    itinerary_subtotal = sum(item.calculated_total for item in selected_itineraries)
    estimated_total = room_total_with_extra + itinerary_subtotal

    booking_summary = SimpleNamespace(
        venue=room,
        booking_date=checkin,
        checkout_date=checkout,
        itineraries=selected_itineraries,
        total_cost=estimated_total,
    )

    return render(request, "page/payment_page.html", {
        "booking": booking_summary,
        "selected_itineraries": selected_itineraries,
        "room_subtotal": room_subtotal,
        "extra_guest_fee": extra_guest_fee,
        "extra_guest_count": extra_guest_count,
        "included_guest_count": included_guest_count,
        "itinerary_subtotal": itinerary_subtotal,
        "estimated_total": estimated_total,
        "guest": guest,
        "guest_count": guest_count,
        "demo_payment": True,
    })

def create_booking_view(request):
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            venue = booking.venue

    form = BookingForm(request.POST)
    form.fields["venue"].queryset = Room.objects.filter(is_available=True)

    if not form.is_valid():
        messages.error(request, "Please check your room and stay dates.")
        return redirect("homepage")

    data = form.cleaned_data
    checkin = data["booking_date"]
    checkout = data["checkout_date"]

    if checkout.date() <= checkin.date():
        messages.error(request, "Check-out must be after check-in.")
        return redirect("homepage")

    request.session["booking_draft"] = {
        "venue_id": data["venue"].pk,
        "booking_date": checkin.isoformat(),
        "checkout_date": checkout.isoformat(),
        "itinerary_ids": list(
            data["itineraries"].values_list("pk", flat=True)
        ),
        "guest_count": request.POST.get("guests", "1"),
    }
    return redirect("base")


@login_required(login_url="booking_auth_required")
def booking_user_info(request):
    draft = request.session.get("booking_draft")

    if not draft:
        messages.error(request, "Choose a room before entering guest details.")
        return redirect("homepage")

    # The packs page adds selected IDs as ?itineraries=1&itineraries=2.
    # Skipping experiences clears any IDs carried over from the room form.
    itinerary_ids = request.GET.getlist("itineraries")
    if request.GET.get("skip_itinerary") == "1":
        draft["itinerary_ids"] = []
        draft["itinerary_participants"] = {}
        request.session["booking_draft"] = draft
    elif itinerary_ids:
        draft["itinerary_ids"] = itinerary_ids
        draft["itinerary_participants"] = _itinerary_participants_from_query(
            request.GET.getlist("itinerary_participants"), itinerary_ids
        )
        request.session["booking_draft"] = draft

    room = get_object_or_404(
        Room,
        pk=draft["venue_id"],
        is_available=True,
    )

    checkin = datetime.fromisoformat(draft["booking_date"])
    checkout = datetime.fromisoformat(draft["checkout_date"])

    selected_itineraries = _selected_itinerary_items(
        Itinerarie.objects.filter(pk__in=draft.get("itinerary_ids", [])),
        draft.get("itinerary_participants", {}),
    )

    nights = max((checkout.date() - checkin.date()).days, 1)
    room_subtotal = room.price_per_night * nights
    guest_count = int(draft.get("guest_count", 1))
    room_total_with_extra = room.calculate_rate(nights, guest_count)
    extra_guest_fee = room_total_with_extra - room_subtotal
    extra_guest_count = max(guest_count - room.capacity, 0)
    included_guest_count = min(guest_count, room.capacity)
    itinerary_subtotal = sum(pack.calculated_total for pack in selected_itineraries)
    estimated_total = room_total_with_extra + itinerary_subtotal

    booking_summary = SimpleNamespace(
        venue=room,
        booking_date=checkin,
        checkout_date=checkout,
        itineraries=selected_itineraries,
        total_cost=estimated_total,
    )

    if request.method == "POST":
        request.session["booking_guest"] = {
            "first_name": request.POST.get("first_name", "").strip(),
            "last_name": request.POST.get("last_name", "").strip(),
            "email": request.POST.get("email", "").strip(),
            "phone": request.POST.get("phone", "").strip(),
            "country": request.POST.get("country", "").strip(),
            "preferences": request.POST.get("preferences", "").strip(),
        }
        return redirect("payment")

    return render(request, "page/user_info.html", {
        "booking": booking_summary,
        "selected_itineraries": selected_itineraries,
        "room_subtotal": room_subtotal,
        "extra_guest_fee": extra_guest_fee,
        "extra_guest_count": extra_guest_count,
        "included_guest_count": included_guest_count,
        "itinerary_subtotal": itinerary_subtotal,
        "estimated_total": estimated_total,
        "guest_count": guest_count,
    })

def user_auth_before_book(request):
    return render(request, 'page/user_auth.html')


@login_required
def booking_success_view(request, reservation_number):
    booking = get_object_or_404(
        Booking.objects.select_related("venue", "user").prefetch_related("itineraries"),
        reservation_number=reservation_number,
        user=request.user,
    )
    selected_itineraries = _selected_itinerary_items(
        booking.itineraries.all(), booking.itinerary_participants
    )

    nights = max(
        (booking.checkout_date.date() - booking.booking_date.date()).days,
        1,
    )
    room_subtotal = booking.venue.price_per_night * nights
    extra_guest_fee = booking.venue.calculate_rate(nights, booking.guest_count) - room_subtotal
    extra_guest_count = max(booking.guest_count - booking.venue.capacity, 0)
    included_guest_count = min(booking.guest_count, booking.venue.capacity)

    return render(request, "page/confirmation.html", {
        "booking": booking,
        "room_subtotal": room_subtotal,
        "extra_guest_fee": extra_guest_fee,
        "extra_guest_count": extra_guest_count,
        "included_guest_count": included_guest_count,
        "selected_itineraries": selected_itineraries,
    })

# My Bookings Template
@login_required
def my_bookings_view(request):
    user_bookings = Booking.objects.filter(user=request.user)
    for booking in user_bookings:
        nights = max(
            (booking.checkout_date.date() - booking.booking_date.date()).days,
            1,
        )
        room_subtotal = booking.venue.price_per_night * nights
        booking.extra_guest_fee = (
            booking.venue.calculate_rate(nights, booking.guest_count) - room_subtotal
        )
        booking.extra_guest_count = max(booking.guest_count - booking.venue.capacity, 0)
        booking.included_guest_count = min(booking.guest_count, booking.venue.capacity)
        booking.selected_itineraries = _selected_itinerary_items(
            booking.itineraries.all(), booking.itinerary_participants
        )

    context = {
        'recent_bookings': user_bookings,
    }
    return render(request, 'page/my_bookings.html', context)

# Renders receipt or confirmation and the ref number
@login_required
def receipt(request, reservation_number):
    booking = get_object_or_404(
        Booking.objects.select_related("venue", "user").prefetch_related("itineraries"),
        reservation_number=reservation_number,
        user=request.user,
    )

    nights = max(
        (booking.checkout_date.date() - booking.booking_date.date()).days,
        1,
    )
    room_subtotal = booking.venue.price_per_night * nights
    extra_guest_fee = booking.venue.calculate_rate(nights, booking.guest_count) - room_subtotal
    extra_guest_count = max(booking.guest_count - booking.venue.capacity, 0)
    selected_itineraries = _selected_itinerary_items(
        booking.itineraries.all(), booking.itinerary_participants
    )

    return render(request, "page/receipt.html", {
        "booking": booking,
        "room_subtotal": room_subtotal,
        "extra_guest_fee": extra_guest_fee,
        "extra_guest_count": extra_guest_count,
        "selected_itineraries": selected_itineraries,
    })


def base(request):
    itineraries = Itinerarie.objects.all()
    try:
        packs = Itinerarie
    except HotelBookingError as error:
        messages.error(request, str(error))
    return render(request, "page/packs.html", {"packs": itineraries})

def packs(request):
    itineraries = Itinerarie.objects.all()
    return render(request, "page/packs.html", {"packs": itineraries})


# helps Route staff to manual booking for walk in customers
def manual_book(request):
    return render(request, 'page/manual_book.html')

# Admin dashboard login
@staff_member_required
def custom_admin_dashboard(request):
    profiles = UserProfile.objects.all()
    rooms = Room.objects.all()
    bookings = Booking.objects.all()

    context = {
        'profiles': profiles,
        'rooms': rooms,
        'bookings': bookings,
    }
    return render(request, 'page/admin_dashboard.html', context)

# Function to change room status : Overrides status if issues occur
@staff_member_required
def toggle_room_status(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    room.is_available = not room.is_available
    room.save()
    return redirect('custom_admin')

# Reference number search 
@staff_member_required
def verify_reservation_view(request):
    booking = None
    query = request.GET.get('q')
    if query:
        # Search by reservation code or username
        booking = Booking.objects.filter(reservation_number__iexact=query).first()
    
    return render(request, 'page/verify_reservation.html', {'booking': booking, 'query': query})

def search_rooms(request):
    query = request.GET.get("search", "").strip()
    room_type = request.GET.get("room_type", "")
    guests = request.GET.get("guests", "")
    check_in = request.GET.get("check_in", "")
    check_out = request.GET.get("check_out", "")
    
    
    
    rooms = Room.objects.all()
    errors = []
    
    # 1. Keyword Search
    if query:
        rooms = rooms.filter(
            Q(name__icontains=query) | Q(room_type__icontains=query)
        )
    
    # 2. Room Type Filter
    if room_type:
        rooms = rooms.filter(room_type=room_type)
    
    # 3. Guest Capacity Filter    
    if guests:
        try:
            guest_count = int(guests)
            
            if guest_count < 1:
                errors.append("Number of guests must be greater than 1.")
            else:
                rooms = rooms.filter(capacity__gte=guest_count)
        except ValueError:
            errors.append("Invalid number of guests.")
            
    # 4. Date Availability Filter
    if check_in or check_out:
        
        start_date = parse_date(check_in)
        end_date = parse_date(check_out)
        
        if not start_date or not end_date:
            errors.append("Invalid check-in or check-out date format.")
        elif start_date >= end_date:
            errors.append("Check-out date must be after check-in date.")
        elif start_date < timezone.localdate():
            errors.append("Check-in date cannot be in the past.")
        else:
            # Find rooms with overlapping active bookings
            occupied_rooms = Booking.objects.filter(
                booking_date__date__lt=end_date,
                checkout__date__date__gt=start_date,
            ).exclude(status="Cancelled").values_list("venue_id", flat=True)
            
            # Exclude occupied rooms from the available rooms
            rooms = rooms.exclude(id__in=occupied_rooms)
    else:
        # Without selected dates, show currently available rooms
        rooms = rooms.filter(is_available=True)
    
    # 5. Room Type Grouping for Display
    room_groups = [
        {
            "value": value,
            "label": label,
            "count": Room.objects.filter(room_type=value, is_available=True).count(),
        }
        for value, label in Room.ROOM_TYPES
    ]
    
    # 6. Context
    context = {
        "available_rooms": rooms,
        "room_groups": room_groups,
        "search_query": query,
        "selected_type": room_type,
        "guests": guests,
        "check_in": check_in,
        "check_out": check_out,
        "errors": errors,
    }
    
    return render(request, "page/search_results.html", context)

@login_required
def profile(request):
    profile = UserProfile.objects.filter(user=request.user).first()

    bookings = (
        Booking.objects
        .filter(user=request.user)
        .select_related("venue")
        .order_by("-created_at")
    )

    type_counts = (
        Room.objects
        .filter(is_available=True)
        .values("room_type")
        .annotate(count=Count("id"))
        .order_by("room_type")
    )
    type_labels = dict(Room.ROOM_TYPES)

    room_type_summary = [
        {
            "label": type_labels.get(row["room_type"], row["room_type"]),
            "count": row["count"],
        }
        for row in type_counts
    ]

    context = {
        "profile": profile,
        "recent_bookings": bookings[:5],
        "booking_count": bookings.count(),
        "available_room_count": Room.objects.filter(is_available=True).count(),
        "room_type_summary": room_type_summary,
    }
    return render(request, "page/profile.html", context)
