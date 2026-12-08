from django.test import Client, TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Booking, Room, UserProfile
from .views import _rooms_available_for_stay

class AuthenticationTestCase(TestCase):

    def test_signup_creates_user_and_profile(self):
        """Test that submitting the signup form creates a User and a UserProfile."""
        signup_url = reverse('signup')  # Matches path name in urls.py
        
        # Simulate form data submission
        form_data = {
            'username': 'charlotte',
            'fullname': 'Charlotte Hamilton',
            'email': 'charlotte@example.com',
            'password1': 'SecurePass123!',
            'password2': 'SecurePass123!',
        }
        
        response = self.client.post(signup_url, form_data)
        
        # Django redirects on successful form submission (status code 302)
        self.assertEqual(response.status_code, 302)
        
        # Verify the Django User was created in SQLite
        self.assertTrue(User.objects.filter(username='charlotte').exists())
        
        # Verify the UserProfile was created and linked correctly via OneToOneField
        user = User.objects.get(username='charlotte')
        profile = UserProfile.objects.get(user=user)
        self.assertEqual(profile.fullname, 'Charlotte Hamilton')
        self.assertEqual(profile.email, 'charlotte@example.com')

    def test_login_success(self):
        """Test that a registered user can log in successfully."""
        # 1. Pre-create a test user in the database
        user = User.objects.create_user(username='charlotte', password='SecurePass123!')
        
        login_url = reverse('login')
        
        # 2. Simulate posting credentials to login view
        credentials = {
            'username': 'charlotte',
            'password': 'SecurePass123!'
        }
        response = self.client.post(login_url, credentials)
        
        # 3. Successful login redirects the user (status code 302)
        self.assertEqual(response.status_code, 302)
        
        # 4. Verify the client session now flags the user as authenticated
        self.assertTrue('_auth_user_id' in self.client.session)

    def test_login_failure_wrong_password(self):
        """Test that login fails with incorrect credentials and stays on the login page."""
        User.objects.create_user(username='charlotte', password='SecurePass123!')
        
        login_url = reverse('login')
        credentials = {
            'username': 'charlotte',
            'password': 'WrongPassword!'
        }
        response = self.client.post(login_url, credentials)
        
        # Should NOT redirect (status 200 means it re-rendered the form with errors)
        self.assertEqual(response.status_code, 200)
        
        # Verify user is NOT authenticated in the session
        self.assertFalse('_auth_user_id' in self.client.session)
class RetainedFixTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="guest", password="Password123!")
        self.room = Room.objects.create(name="Room", room_number=77, capacity=2, price_per_night=100)

    def test_overlapping_reservation_is_excluded(self):
        start = timezone.localdate() + timedelta(days=10)
        end = start + timedelta(days=2)
        Booking.objects.create(
            user=self.user, venue=self.room,
            booking_date=timezone.make_aware(datetime.combine(start, datetime.min.time())),
            checkout_date=timezone.make_aware(datetime.combine(end, datetime.min.time())),
        )
        available = _rooms_available_for_stay(Room.objects.all(), start + timedelta(days=1), end + timedelta(days=1))
        self.assertFalse(available.filter(pk=self.room.pk).exists())

    def test_staff_status_toggle_requires_post_and_csrf(self):
        staff = User.objects.create_user(username="staff", password="Password123!", is_staff=True)
        client = Client(enforce_csrf_checks=True)
        client.force_login(staff)
        url = reverse("toggle_room", args=[self.room.pk])
        self.assertEqual(client.get(url).status_code, 405)
        self.assertEqual(client.post(url).status_code, 403)
        dashboard = client.get(reverse("custom_admin"))
        token = dashboard.cookies["csrftoken"].value
        response = client.post(url, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 302)
        self.room.refresh_from_db()
        self.assertFalse(self.room.is_available)