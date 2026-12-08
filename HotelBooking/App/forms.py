from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django import forms
from .models import UserProfile, Booking

class CustomSignUpForm(UserCreationForm):
    fullname = forms.CharField(
        max_length=150, 
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Charlotte Hamilton'})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'charlotte@example.com'})
    )
    phone = forms.CharField(max_length=20, required=False,
        widget=forms.TextInput(attrs={"class": "form-input", "placeholder": "+65 8123 4567"}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')

    def save(self, commit=True):
        # 1. Let the parent form save the core Django User first
        user = super().save(commit=commit)
        
        if commit:
            # 2. Automatically create and link your UserProfile
            UserProfile.objects.create(
                user=user,
                fullname=self.cleaned_data['fullname'],
                email=self.cleaned_data['email'],
                phone=self.cleaned_data['phone']
            )
        return user

class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['venue', 'booking_date', 'checkout_date', 'itineraries']
        widgets = {
            'venue': forms.Select(attrs={'class': 'form-input'}),
            'booking_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-input'}),
            'checkout_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-input'}),
            'itineraries': forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        }
class ProfileDetailsForm(forms.Form):
    fullname = forms.CharField(
        label="Full name",
        max_length=150,
        widget=forms.TextInput(attrs={"class": "profile-input", "autocomplete": "name"}),
    )
    email = forms.EmailField(
        label="Email address",
        max_length=254,
        widget=forms.EmailInput(attrs={"class": "profile-input", "autocomplete": "email"}),
    )
    phone = forms.CharField(
        label="Phone number",
        max_length=20,
        required=False,
        widget=forms.TelInput(attrs={"class": "profile-input", "autocomplete": "tel"}),
    )
    username = forms.CharField(
        label="Account username",
        max_length=150,
        widget=forms.TextInput(attrs={"class": "profile-input", "autocomplete": "username"}),
    )

    def __init__(self, *args, user=None, edit_mode=False, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if not edit_mode:
            for field in self.fields.values():
                field.widget.attrs["readonly"] = "readonly"
                field.widget.attrs["aria-readonly"] = "true"

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        matches = User.objects.filter(username__iexact=username)
        if self.user:
            matches = matches.exclude(pk=self.user.pk)
        if matches.exists():
            raise forms.ValidationError("That username is already in use.")
        return username
