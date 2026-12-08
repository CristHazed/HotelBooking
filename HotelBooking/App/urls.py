from django.urls import path
from django.contrib.auth.views import LogoutView
from . import views

urlpatterns = [
    path("", views.landing_page, name="landing"),
    path("login/", views.login_view, name="login"),
    path("signup/", views.signup_view, name="signup"),
    path("profile/", views.profile, name="profile"),
    path("home/", views.homepage, name="homepage"),

    path("rooms/<str:room_type>/<int:capacity>/",views.room_detail,name="room_detail"),

    # Booking flow
    path("book/", views.create_booking_view, name="book_venue"),
    path("base/", views.base, name="base"),  # itinerary packs
    path("booking/userinfo/", views.booking_user_info, name="user_info"),
    path("booking/auth-required/",views.booking_auth_required,name="booking_auth_required"),
    path("payment/", views.payment, name="payment"),
    path("book/success/<str:reservation_number>/",views.booking_success_view,name="booking_success"),

    # Other pages
    path("staff_book/", views.manual_book, name="staff_book"),
    path("termsofuse/", views.terms, name="terms"),
    path("about/", views.about, name="about"),
    path("receipt/<str:reservation_number>/",views.receipt,name="confirmation"),
    path("my_bookings/", views.my_bookings_view, name="my_bookings"),
    path("my_bookings/cancel/<str:reservation_number>/", views.cancel_booking, name="cancel_booking"),
    path("my-admin/", views.custom_admin_dashboard, name="custom_admin"),
    path("my-admin/room/<int:room_id>/toggle/",views.toggle_room_status,name="toggle_room",),
    path("verify/", views.verify_reservation_view, name="verify_reservation"),
    path("logout/", LogoutView.as_view(), name="logout"),
]