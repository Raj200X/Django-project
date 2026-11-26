from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django import forms
from django.contrib.auth import authenticate, password_validation
from django.core.exceptions import ValidationError

from .models import User


class RegistrationForm(forms.Form):
    display_name = forms.CharField(max_length=80, label="Name", widget=forms.TextInput(attrs={"autocomplete": "name"}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password1 = forms.CharField(label="Password", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password2 = forms.CharField(label="Confirm password", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def clean_email(self):
        email = User.objects.normalize_email(self.cleaned_data["email"]).strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email already exists.")
        return email

    def clean_password1(self):
        password = self.cleaned_data["password1"]
        password_validation.validate_password(password)
        return password

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password1") and cleaned.get("password2") and cleaned["password1"] != cleaned["password2"]:
            self.add_error("password2", "The passwords do not match.")
        return cleaned

    def save(self):
        return User.objects.create_user(
            email=self.cleaned_data["email"],
            password=self.cleaned_data["password1"],
            display_name=self.cleaned_data["display_name"].strip(),
        )


class EmailAuthenticationForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password = forms.CharField(strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("email") and cleaned.get("password"):
            self.user = authenticate(
                self.request,
                username=cleaned["email"].strip().lower(),
                password=cleaned["password"],
            )
            if self.user is None:
                raise ValidationError("Email or password is incorrect.")
            if not self.user.is_active:
                raise ValidationError("This account is unavailable.")
        return cleaned

    def get_user(self):
        return self.user


class ProfileForm(forms.Form):
    display_name = forms.CharField(max_length=80)
    timezone = forms.CharField(max_length=64, help_text="Use an IANA timezone such as Asia/Kolkata or UTC.")
    email_notifications = forms.BooleanField(required=False)

    def clean_timezone(self):
        zone = self.cleaned_data["timezone"].strip()
        try:
            ZoneInfo(zone)
        except ZoneInfoNotFoundError as exc:
            raise ValidationError("Choose a valid IANA timezone.") from exc
        return zone
