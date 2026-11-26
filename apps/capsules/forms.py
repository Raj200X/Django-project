from datetime import datetime, timezone as datetime_timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django import forms
from django.core.exceptions import ValidationError
from django.utils.dateparse import parse_datetime
from django.utils import timezone

from .models import Capsule


class CapsuleLocalDateTimeField(forms.Field):
    widget = forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")

    def __init__(self, *args, timezone_name="UTC", **kwargs):
        self.timezone_name = timezone_name
        super().__init__(*args, **kwargs)

    def to_python(self, value):
        if value in self.empty_values:
            return None
        parsed = value if isinstance(value, datetime) else parse_datetime(str(value))
        if parsed is None and isinstance(value, str):
            for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"):
                try:
                    parsed = datetime.strptime(value, fmt)
                    break
                except ValueError:
                    continue
        if parsed is None:
            raise ValidationError("Enter a valid date and time.", code="invalid")
        if timezone.is_aware(parsed):
            return parsed.astimezone(datetime_timezone.utc)
        try:
            zone = ZoneInfo(self.timezone_name)
        except ZoneInfoNotFoundError as exc:
            raise ValidationError("Choose a valid timezone before entering dates.") from exc
        candidates = []
        for fold in (0, 1):
            candidate = parsed.replace(tzinfo=zone, fold=fold)
            round_trip = candidate.astimezone(datetime_timezone.utc).astimezone(zone).replace(tzinfo=None)
            if round_trip == parsed:
                candidates.append(candidate.astimezone(datetime_timezone.utc))
        unique = {candidate for candidate in candidates}
        if not unique:
            raise ValidationError("This local time does not exist because of a daylight-saving change.", code="nonexistent")
        if len(unique) > 1:
            raise ValidationError("This local time occurs twice. Choose a different time to avoid ambiguity.", code="ambiguous")
        return next(iter(unique))


class CapsuleCreateForm(forms.ModelForm):
    contribution_deadline = CapsuleLocalDateTimeField()
    unlock_at = CapsuleLocalDateTimeField()

    class Meta:
        model = Capsule
        fields = ("kind", "title", "description", "display_timezone", "contribution_deadline", "unlock_at")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "title": forms.TextInput(attrs={"maxlength": 120}),
            "display_timezone": forms.TextInput(attrs={"placeholder": "Asia/Kolkata"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if user and not self.initial.get("display_timezone"):
            self.fields["display_timezone"].initial = getattr(getattr(user, "profile", None), "timezone", "UTC")
        timezone_name = self.data.get("display_timezone") if self.is_bound else self.initial.get("display_timezone")
        if not timezone_name and user:
            timezone_name = getattr(getattr(user, "profile", None), "timezone", "UTC")
        for field_name in ("contribution_deadline", "unlock_at"):
            self.fields[field_name].timezone_name = timezone_name or "UTC"

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise ValidationError("Give this capsule a name.")
        return title

    def clean_display_timezone(self):
        value = self.cleaned_data["display_timezone"].strip()
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValidationError("Enter a valid IANA timezone, such as Asia/Kolkata.") from exc
        return value

    def clean(self):
        cleaned = super().clean()
        deadline, unlock = cleaned.get("contribution_deadline"), cleaned.get("unlock_at")
        if deadline and unlock:
            if deadline <= timezone.now():
                self.add_error("contribution_deadline", "Choose a deadline in the future.")
            if unlock <= deadline:
                self.add_error("unlock_at", "The reveal must be after the contribution deadline.")
        return cleaned


class CapsuleMetadataForm(forms.ModelForm):
    contribution_deadline = CapsuleLocalDateTimeField()
    unlock_at = CapsuleLocalDateTimeField()

    class Meta:
        model = Capsule
        fields = ("title", "description", "contribution_deadline", "unlock_at")
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        zone_name = self.instance.display_timezone or "UTC"
        for field_name in ("contribution_deadline", "unlock_at"):
            self.fields[field_name].timezone_name = zone_name
        if self.instance and self.instance.pk and not self.is_bound:
            try:
                zone = ZoneInfo(zone_name)
                for field_name in ("contribution_deadline", "unlock_at"):
                    value = getattr(self.instance, field_name)
                    self.initial[field_name] = timezone.localtime(value, zone).strftime("%Y-%m-%dT%H:%M")
            except ZoneInfoNotFoundError:
                pass

    def clean_title(self):
        value = self.cleaned_data["title"].strip()
        if not value:
            raise ValidationError("Give this capsule a name.")
        return value

    def clean(self):
        cleaned = super().clean()
        deadline, unlock = cleaned.get("contribution_deadline"), cleaned.get("unlock_at")
        if deadline and deadline <= timezone.now():
            self.add_error("contribution_deadline", "Choose a deadline in the future.")
        if deadline and unlock and unlock <= deadline:
            self.add_error("unlock_at", "The reveal must be after the contribution deadline.")
        return cleaned
