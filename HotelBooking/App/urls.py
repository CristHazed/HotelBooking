from django.urls import path
from django.contrib.auth.views import LogoutView
from . import views

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view,name='signup'),
    path('profile/', views.profile, name='profile'),
    path('home/', views.homepage, name='homepage'),
    path("rooms/<str:room_type>/<int:capacity>/", views.room_detail, name="room_detail"),
    path("booking/userinfo", views.booking_user_info, name='user_info'),
    path('book/', views.create_booking_view, name='book_venue'),
    path('book/success/', views.booking_success_view, name='booking_success'),
    path('staff_book', views.manual_book, name='staff_book'),
    path("receipt/<str:reservation_number>/", views.receipt, name="confirmation"),
    path('my-admin/', views.custom_admin_dashboard, name='custom_admin'),
    path('my-admin/room/<int:room_id>/toggle/', views.toggle_room_status, name='toggle_room'),
    path('verify/', views.verify_reservation_view, name='verify_reservation'),
    path('my_bookings/', views.my_bookings_view, name="my_bookings"),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('search/', views.search_rooms, name='search_rooms'),
]