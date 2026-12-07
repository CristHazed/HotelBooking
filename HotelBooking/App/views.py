from collections import defaultdict
from datetime import datetime, timedelta
from types import SimpleNamespace
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, F, Min, OuterRef, Q
from django.db.models import Count, Exists, F, Min, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from django.contrib.admin.views.decorators import staff_member_required
from .forms import BookingForm, CustomSignUpForm, ProfileDetailsForm
from .models import Booking, Itinerarie, Room, RoomVariantImage, UserProfile
from .models import UserProfile, Room, Booking, RoomVariantImage, Itinerarie
from django.db.models import Count, Min
from collections import defaultdict
from .exceptions import (
    InvalidPackError,
    InvalidPackQuantityError,
    InvalidStayDurationError,
    InvalidParticipantsCount,
    HotelBookingError,
    CancellationWindowExpiredError,
)

from django.db.models import Exists, OuterRef, Q                            # Allow for complex queries with OR conditions
from django.utils.dateparse import parse_date                               # Parse date strings into Python date objects
from django.utils import timezone                                           # Handle timezone-aware datetime objects

# Create your views here.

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

    check_in_value = request.GET.get("check_in", "").strip()
    check_out_value = request.GET.get("check_out", "").strip()
    check_in = parse_date(check_in_value) if check_in_value else None
    check_out = parse_date(check_out_value) if check_out_value else None
    matching_rooms = Room.objects.filter(
        room_type=room_type,
        capacity=capacity,
    )
    date_filter_active = bool(check_in and check_out and check_out > check_in)
    if date_filter_active:
        matching_rooms = _rooms_available_for_stay(matching_rooms, check_in, check_out)
    matching_rooms = matching_rooms.order_by("room_number", "id")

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

    variant_rooms = list(Room.objects.filter(room_type=room_type, capacity=capacity).order_by("room_number", "id"))
    variant_room_count = len(variant_rooms)
    booked_room_ids_by_date = defaultdict(set)
    active_bookings = (
        Booking.objects
        .filter(venue__room_type=room_type, venue__capacity=capacity)
        .exclude(status__iexact="Cancelled")
        .values_list("venue_id", "booking_date", "checkout_date")
    )
    for room_id, booking_start, booking_end in active_bookings:
        booked_date = booking_start.date()
        while booked_date < booking_end.date():
            booked_room_ids_by_date[booked_date].add(room_id)
            booked_date += timedelta(days=1)

    unavailable_dates = sorted(
        day.isoformat()
        for day, room_ids in booked_room_ids_by_date.items()
        if day >= timezone.localdate() and len(room_ids) >= variant_room_count
    )


    room_unavailable_dates = {
        str(room.pk): sorted(
            day.isoformat() for day, room_ids in booked_room_ids_by_date.items()
            if day >= timezone.localdate() and room.pk in room_ids
        )
        for room in variant_rooms
    }

    context = {
        "room_type": room_type,
        "class_label": room_type_labels[room_type],
        "capacity": capacity,
        "extra_guest_count": extra_guest_count,
        "maximum_guest_count": capacity + extra_guest_count,
        "variant_room_count": variant_room_count,
        "available_count": matching_rooms.count(),
        "sample_room": sample_room,
        "variant_rooms": variant_rooms,
        "room_unavailable_dates": room_unavailable_dates,
        "gallery_images": gallery_images,
        "first_image": gallery_images[0] if gallery_images else None,
        "check_in": check_in_value,
        "check_out": check_out_value,
        "date_filter_active": date_filter_active,
        "unavailable_dates": unavailable_dates,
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
def _rooms_available_for_stay(rooms, check_in, check_out):
    """Return rooms without an active booking during [check-in, check-out)."""
    overlapping_bookings = Booking.objects.filter(
        venue_id=OuterRef("pk"),
        booking_date__date__lt=check_out,
        checkout_date__date__gt=check_in,
    ).exclude(status__iexact="Cancelled")
    return rooms.exclude(Exists(overlapping_bookings))


def _available_room_in_variant(selected_room, check_in, check_out):
    """Keep the chosen unit when free, or select another free unit in its class."""
    variant_rooms = Room.objects.filter(
        room_type=selected_room.room_type,
        capacity=selected_room.capacity,
    )
    available_variant = _rooms_available_for_stay(variant_rooms, check_in, check_out)
    return (
        available_variant.filter(pk=selected_room.pk).first()
        or available_variant.order_by("room_number", "id").first()
    )


def _normalized_guest_count(room, value):
    try:
        guest_count = int(value or 1)
    except (TypeError, ValueError):
        raise InvalidParticipantsCount("Enter a valid number of guests.")
    maximum = room.capacity + room.get_recommended_extra_guest()
    if guest_count < 1 or guest_count > maximum:
        raise InvalidParticipantsCount(f"This room allows 1 to {maximum} guests.")
    return guest_count


def _selected_itinerary_summaries(itinerary_ids, participant_counts=None, max_participants=None):
    participant_counts = participant_counts or {}
    selected = list(Itinerarie.objects.filter(pk__in=itinerary_ids))
    for itinerary in selected:
        try:
            participants = int(participant_counts.get(str(itinerary.pk), 1))
        except (TypeError, ValueError):
            participants = 1
        participants = max(participants, 1)
        if max_participants is not None:
            participants = min(participants, max(int(max_participants), 1))
        itinerary.selected_participants = participants
        itinerary.calculated_total = itinerary.calculate_total(itinerary.selected_participants)
    return selected


def _stay_cost_context(room, checkin, checkout, guest_count, selected_itineraries):
    nights = max((checkout.date() - checkin.date()).days, 1)
    base_room_subtotal = room.price_per_night * nights
    calculated_room_total = room.calculate_rate(nights, guest_count)
    itinerary_subtotal = sum(item.calculated_total for item in selected_itineraries)
    return {
        "nights": nights,
        "room_subtotal": base_room_subtotal,
        "extra_guest_fee": calculated_room_total - base_room_subtotal,
        "extra_guest_count": max(guest_count - room.capacity, 0),
        "included_guest_count": min(guest_count, room.capacity),
        "itinerary_subtotal": itinerary_subtotal,
        "estimated_total": calculated_room_total + itinerary_subtotal,
    }

def _availability_search_url(check_in, check_out, capacity):
    query = urlencode({
        "check_in": check_in.date().isoformat(),
        "check_out": check_out.date().isoformat(),
        "capacity": capacity,
    })
    return f"{reverse('homepage')}?{query}"


# Log In required Templates
def homepage(request):
    check_in_value = request.GET.get("check_in", "").strip()
    check_out_value = request.GET.get("check_out", "").strip()
    capacity_value = request.GET.get("capacity", "").strip()
    check_in = parse_date(check_in_value) if check_in_value else None
    check_out = parse_date(check_out_value) if check_out_value else None
    filter_errors = []
    has_date_filter = bool(check_in_value or check_out_value)

    if has_date_filter and (not check_in or not check_out):
        filter_errors.append("Enter both a valid check-in and check-out date.")
    elif check_in and check_out and check_out <= check_in:
        filter_errors.append("Check-out must be after check-in.")
    elif check_in and check_in < timezone.localdate():
        filter_errors.append("Check-in cannot be in the past.")

    try:
        selected_capacity = int(capacity_value) if capacity_value else None
        if selected_capacity is not None and selected_capacity < 1:
            raise ValueError
    except ValueError:
        selected_capacity = None
        filter_errors.append("Choose a valid room capacity.")

    # Room.is_available is a legacy current-booked flag. For a date search,
    # determine availability from booking ranges so past/future stays can be
    # offered when they do not overlap an existing reservation.
    if has_date_filter and not filter_errors:
        available_rooms = _rooms_available_for_stay(Room.objects.all(), check_in, check_out)
    else:
        # Before dates are selected, let guests browse every room type.
        # Availability is only restricted after a valid stay is entered.
        available_rooms = Room.objects.all()

    if selected_capacity:
        available_rooms = available_rooms.filter(capacity=selected_capacity)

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
        "check_in": check_in_value,
        "check_out": check_out_value,
        "selected_capacity": capacity_value,
        "capacities": Room.objects.order_by("capacity").values_list("capacity", flat=True).distinct(),
        "filter_errors": filter_errors,
        "date_filter_active": has_date_filter and not filter_errors,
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

    room = get_object_or_404(Room, pk=draft.get("venue_id"))
    try:
        guest_count = _normalized_guest_count(room, draft.get("guest_count", 1))
        checkin = datetime.fromisoformat(draft["booking_date"])
        checkout = datetime.fromisoformat(draft["checkout_date"])
        if checkout.date() <= checkin.date():
            raise ValueError("Check-out must be after check-in.")
    except (InvalidParticipantsCount, KeyError, TypeError, ValueError) as error:
        messages.error(request, str(error) or "Please choose valid stay dates and guest numbers.")
        return redirect("homepage")

    participant_counts = draft.get("itinerary_participants", {})
    selected_itineraries = _selected_itinerary_summaries(
        draft.get("itinerary_ids", []), participant_counts, max_participants=guest_count
    )
    costs = _stay_cost_context(room, checkin, checkout, guest_count, selected_itineraries)

    if request.method == "POST":
        with transaction.atomic():
            # SQLite ignores select_for_update(); acquire its write lock before checking availability.
            Room.objects.filter(pk=draft["venue_id"]).update(is_available=F("is_available"))
            room = get_object_or_404(Room.objects.select_for_update(), pk=draft["venue_id"])
            try:
                guest_count = _normalized_guest_count(room, draft.get("guest_count", 1))
            except InvalidParticipantsCount as error:
                messages.error(request, str(error))
                return redirect("homepage")

            available_room = _available_room_in_variant(room, checkin.date(), checkout.date())
            if not available_room:
                messages.error(
                    request,
                    f"All {room.get_room_type_display()} rooms for {room.capacity} guest(s) are booked for those dates. Please choose another room type or different dates.",
                )
                return redirect(_availability_search_url(checkin, checkout, room.capacity))
            if available_room.pk != room.pk:
                messages.info(
                    request,
                    f"The selected unit was booked for those dates, so Room #{available_room.room_number} in the same class and capacity was selected.",
                )
                room = available_room
                draft["venue_id"] = room.pk
                request.session["booking_draft"] = draft

            itineraries = list(
                Itinerarie.objects.filter(
                    pk__in=draft.get("itinerary_ids", [])
                )
            )

            nights = max((checkout.date() - checkin.date()).days, 1)
            room_total_with_extra = room.calculate_rate(nights, guest_count)
            itinerary_subtotal = sum(item.price for item in itineraries)
            total = room_total_with_extra + itinerary_subtotal

            booking = Booking.objects.create(
                user=request.user,
                venue=room,
                guest_count=guest_count,
                booking_date=checkin,
                checkout_date=checkout,
                status="Confirmed",
                total_cost=int(costs["estimated_total"]),
                guest_count=guest_count,
                itinerary_participants={
                    str(item.pk): item.selected_participants for item in selected_itineraries
                },
            )
            booking.itineraries.set([item.pk for item in selected_itineraries])

            room.is_available = False
            room.save(update_fields=["is_available"])

        request.session.pop("booking_draft", None)
        request.session.pop("booking_guest", None)

        return redirect("booking_success",reservation_number=booking.reservation_number)

    # GET request: display the demo payment screen and booking summary.
    room = get_object_or_404(
        Room,
        pk=draft["venue_id"],
    )

    checkin = datetime.fromisoformat(draft["booking_date"])
    checkout = datetime.fromisoformat(draft["checkout_date"])
    selected_itineraries = Itinerarie.objects.filter(
        pk__in=draft.get("itinerary_ids", [])
    )

    nights = max((checkout.date() - checkin.date()).days, 1)
    room_subtotal = room.price_per_night * nights
    room_total_with_extra = room.calculate_rate(nights, guest_count)
    extra_guest_fee = room_total_with_extra - room_subtotal
    itinerary_subtotal = sum(item.price for item in selected_itineraries)
    estimated_total = room_subtotal + itinerary_subtotal

    booking_summary = SimpleNamespace(
        venue=room,
        booking_date=checkin,
        checkout_date=checkout,
        itineraries=selected_itineraries,
        total_cost=costs["estimated_total"],
        guest_count=guest_count,
    )
    return render(request, "page/payment_page.html", {
        "booking": booking_summary,
        "selected_itineraries": selected_itineraries,
        "room_subtotal": room_subtotal,
        "extra_guest_fee": extra_guest_fee,
        "itinerary_subtotal": itinerary_subtotal,
        "estimated_total": estimated_total,
        "guest": guest,
        "guest_count": guest_count,
        "demo_payment": True,
    })

def create_booking_view(request):
    form = BookingForm(request.POST)
    form.fields["venue"].queryset = Room.objects.all()

    if not form.is_valid():
        messages.error(request, "Please check your room and stay dates.")
        return redirect("homepage")

    data = form.cleaned_data
    checkin = data["booking_date"]
    checkout = data["checkout_date"]
    selected_room = data["venue"]

    if checkout.date() <= checkin.date():
        messages.error(request, "Check-out must be after check-in.")
        return redirect("homepage")

    try:
        guest_count = _normalized_guest_count(selected_room, request.POST.get("guests", 1))
        selected_room.calculate_rate((checkout.date() - checkin.date()).days, guest_count)
    except (InvalidParticipantsCount, InvalidStayDurationError) as error:
        messages.error(request, str(error))
        return redirect(_availability_search_url(checkin, checkout, selected_room.capacity))

    available_room = _available_room_in_variant(selected_room, checkin.date(), checkout.date())
    if not available_room:
        messages.error(
            request,
            f"All {selected_room.get_room_type_display()} rooms for {selected_room.capacity} guest(s) are booked for those dates. Please choose another room type or different dates.",
        )
        return redirect(_availability_search_url(checkin, checkout, selected_room.capacity))
    if available_room.pk != selected_room.pk:
        messages.info(
            request,
            f"The selected unit is booked for those dates, so Room #{available_room.room_number} in the same class and capacity was selected.",
        )

    request.session["booking_draft"] = {
        "venue_id": available_room.pk,
        "booking_date": checkin.isoformat(),
        "checkout_date": checkout.isoformat(),
        "itinerary_ids": list(data["itineraries"].values_list("pk", flat=True)),
        "itinerary_participants": {},
        "guest_count": guest_count,
    }
    return redirect("base")

@login_required(login_url="booking_auth_required")
def booking_user_info(request):
    draft = request.session.get("booking_draft")
    if not draft:
        messages.error(request, "Choose a room before entering guest details.")
        return redirect("homepage")

    itinerary_ids = request.GET.getlist("itineraries")
    if request.GET.get("skip_itinerary") == "1":
        draft["itinerary_ids"] = []
        draft["itinerary_participants"] = {}
    elif itinerary_ids:
        draft["itinerary_ids"] = itinerary_ids
        draft["itinerary_participants"] = {
            str(pk): request.GET.get(f"participants_{pk}", 1)
            for pk in itinerary_ids
        }
    request.session["booking_draft"] = draft

    room = get_object_or_404(Room, pk=draft.get("venue_id"))
    try:
        guest_count = _normalized_guest_count(room, draft.get("guest_count", 1))
        checkin = datetime.fromisoformat(draft["booking_date"])
        checkout = datetime.fromisoformat(draft["checkout_date"])
        if checkout.date() <= checkin.date():
            raise ValueError("Check-out must be after check-in.")
    except (InvalidParticipantsCount, KeyError, TypeError, ValueError) as error:
        messages.error(request, str(error) or "Please choose valid stay dates and guest numbers.")
        return redirect("homepage")

    selected_itineraries = _selected_itinerary_summaries(
        draft.get("itinerary_ids", []),
        draft.get("itinerary_participants", {}),
        max_participants=guest_count,
    )
    costs = _stay_cost_context(room, checkin, checkout, guest_count, selected_itineraries)
    booking_summary = SimpleNamespace(
        venue=room,
        booking_date=checkin,
        checkout_date=checkout,
        itineraries=selected_itineraries,
        total_cost=costs["estimated_total"],
        guest_count=guest_count,
    )

    profile = UserProfile.objects.filter(user=request.user).only("fullname", "email", "phone").first()
    guest_details = {
        "first_name": (profile.fullname if profile and profile.fullname else "") or request.user.get_full_name() or request.user.username,
        "last_name": request.user.username,
        "email": request.user.email or (profile.email if profile else ""),
        "phone": profile.phone if profile else "",
        "preferences": "",
    }
    saved_guest = request.session.get("booking_guest", {})
    guest_details.update({key: saved_guest[key] for key in guest_details if saved_guest.get(key)})

    if request.method == "POST":
        guest = {
            key: request.POST.get(key, "").strip()
            for key in guest_details
        }
        guest_details = guest
        if not all(guest[key] for key in ("first_name", "last_name", "email", "phone")):
            messages.error(request, "Complete the required guest details before continuing.")
        else:
            request.session["booking_guest"] = guest
            return redirect("payment")

    return render(request, "page/user_info.html", {
        "booking": booking_summary,
        "selected_itineraries": selected_itineraries,
        **costs,
        "guest_count": guest_count,
        "guest_details": guest_details,
    })


def _saved_booking_details(booking):
    guest_count = booking.guest_count or 1
    selected_itineraries = _selected_itinerary_summaries(
        booking.itineraries.values_list("pk", flat=True),
        booking.itinerary_participants,
        max_participants=guest_count,
    )
    costs = _stay_cost_context(
        booking.venue,
        booking.booking_date,
        booking.checkout_date,
        guest_count,
        selected_itineraries,
    )
    return {
        "guest_count": guest_count,
        "selected_itineraries": selected_itineraries,
        **costs,
    }


@login_required
def booking_success_view(request, reservation_number):
    booking = get_object_or_404(
        Booking.objects.select_related("venue", "user").prefetch_related("itineraries"),
        reservation_number=reservation_number,
        user=request.user,
    )
    return render(request, "page/confirmation.html", {
        "booking": booking,
        **_saved_booking_details(booking),
    })
# My Bookings Template
@login_required
def my_bookings_view(request):
    user_bookings = list(
        Booking.objects.filter(user=request.user)
        .select_related("venue")
        .prefetch_related("itineraries")
        .order_by("-created_at")
    )

    for booking in user_bookings:
        booking.list_status = booking.current_status

    context = {
        'recent_bookings': user_bookings,
    }
    return render(request, 'page/my_bookings.html', context)

@login_required
@require_POST
def cancel_booking(request, reservation_number):
    booking = get_object_or_404(
        Booking,
        reservation_number=reservation_number,
        user=request.user,
    )
    try:
        booking.cancellation()
    except CancellationWindowExpiredError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"Booking {booking.reservation_number} was successfully cancelled.")
    return redirect("my_bookings")

# Renders receipt or confirmation and the ref number
@login_required
def receipt(request, reservation_number):
    booking = get_object_or_404(
        Booking.objects.select_related("venue", "user").prefetch_related("itineraries"),
        reservation_number=reservation_number,
        user=request.user,
    )
    return render(request, "page/receipt.html", {
        "booking": booking,
        **_saved_booking_details(booking),
    })

def base(request):
    draft = request.session.get("booking_draft", {})
    itineraries = Itinerarie.objects.all()
    try:
        guest_count = int(draft.get("guest_count", 1))
    except (TypeError, ValueError):
        guest_count = 1
    context = {
        "packs": itineraries,
        "guest_count": max(guest_count, 1),
        "itinerary_participants": draft.get("itinerary_participants", {}),
    }
    return render(request, "page/packs.html", context)

def terms(request):
    return render(request, "page/terms.html")

def about(request):
    return render(request, "page/about.html")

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
@require_POST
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
    initial = {
        "fullname": profile.fullname if profile and profile.fullname else request.user.get_full_name() or request.user.username,
        "email": profile.email if profile and profile.email else request.user.email,
        "phone": profile.phone if profile else "",
        "username": request.user.username,
    }
    profile_edit_mode = request.method == "POST"
    form = ProfileDetailsForm(
        request.POST or None,
        user=request.user,
        edit_mode=profile_edit_mode,
        initial=initial,
    )
    if request.method == "POST" and form.is_valid():
        fullname = " ".join(form.cleaned_data["fullname"].split())
        first_name, _, last_name = fullname.partition(" ")
        with transaction.atomic():
            request.user.username = form.cleaned_data["username"]
            request.user.first_name = first_name
            request.user.last_name = last_name
            request.user.email = form.cleaned_data["email"]
            request.user.save(update_fields=["username", "first_name", "last_name", "email"])
            if profile is None:
                profile = UserProfile(user=request.user)
            profile.fullname = fullname
            profile.email = form.cleaned_data["email"]
            profile.phone = form.cleaned_data["phone"]
            profile.save()
        messages.success(request, "Your profile details were successfully changed.")
        return redirect("profile")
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
        "form": form,
        "profile_edit_mode": profile_edit_mode,
        "recent_bookings": bookings[:5],
        "booking_count": bookings.count(),
        "available_room_count": Room.objects.filter(is_available=True).count(),
        "room_type_summary": room_type_summary,
    }
    return render(request, "page/profile.html", context)

@login_required
def cancel_booking(request, reservation_number):
    booking = get_object_or_404(
        Booking,
        reservation_number=reservation_number,
        user=request.user,
    )
    if request.method == "POST":
        try:
            booking.cancellation()
            messages.success(request, f"Booking {booking.reservation_number} has been cancelled.")
        except CancellationWindowExpiredError as e:
            messages.error(request, str(e))
    return redirect("my_bookings")