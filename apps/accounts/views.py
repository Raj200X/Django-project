from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import PasswordResetView
from django.core import signing
from django.core.mail import send_mail
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from apps.core.time import database_now

from .forms import EmailAuthenticationForm, ProfileForm, RegistrationForm
from .models import User

VERIFY_SALT = "timecapsule.email-verification"


def _send_verification(request, user):
    token = signing.dumps({"uid": str(user.pk), "email": user.email}, salt=VERIFY_SALT)
    url = request.build_absolute_uri(reverse("accounts:verify_email", kwargs={"token": token}))
    send_mail(
        "Verify your TimeCapsule email",
        f"Confirm your email address to accept capsule invitations: {url}\n\nIf you did not create this account, you can ignore this message.",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=True,
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        _send_verification(request, user)
        messages.success(request, "Your account is ready. Check the email backend output to verify your address.")
        return redirect("accounts:login")
    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    form = EmailAuthenticationForm(request, request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        next_url = request.POST.get("next") or request.GET.get("next")
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect("core:dashboard")
    return render(request, "accounts/login.html", {"form": form, "next": request.GET.get("next", "")})


def verify_email(request, token):
    try:
        data = signing.loads(token, salt=VERIFY_SALT, max_age=60 * 60 * 24)
        user = User.objects.get(pk=data["uid"], email=data["email"])
    except (signing.BadSignature, signing.SignatureExpired, KeyError, ValueError):
        raise Http404("Verification link is invalid or expired")
    except User.DoesNotExist as exc:
        raise Http404("Verification link is invalid or expired") from exc
    if not user.email_verified_at:
        user.email_verified_at = database_now()
        user.save(update_fields=("email_verified_at",))
    if request.user.is_anonymous:
        login(request, user)
    messages.success(request, "Your email address is verified.")
    return redirect("core:dashboard")


@login_required
def verification_notice(request):
    if request.user.email_verified_at:
        return redirect("core:dashboard")
    if request.method == "POST":
        _send_verification(request, request.user)
        messages.success(request, "A verification link was sent to your email address.")
    return render(request, "accounts/verification_notice.html")


@login_required
def profile(request):
    instance = request.user.profile
    initial = {
        "display_name": request.user.display_name,
        "timezone": instance.timezone,
        "email_notifications": instance.email_notifications,
    }
    form = ProfileForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        request.user.display_name = form.cleaned_data["display_name"].strip()
        request.user.save(update_fields=("display_name",))
        instance.timezone = form.cleaned_data["timezone"]
        instance.email_notifications = form.cleaned_data["email_notifications"]
        instance.save(update_fields=("timezone", "email_notifications", "updated_at"))
        messages.success(request, "Your profile is saved.")
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"form": form})


@login_required
def change_password(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Your password has been updated.")
        return redirect("accounts:profile")
    return render(request, "accounts/change_password.html", {"form": form})


class SafePasswordResetView(PasswordResetView):
    template_name = "accounts/password_reset_form.html"
    email_template_name = "accounts/password_reset_email.txt"
    subject_template_name = "accounts/password_reset_subject.txt"
    success_url = "/accounts/password-reset/done/"
