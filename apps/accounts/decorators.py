from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def verified_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.email_verified_at:
            messages.info(request, "Verify your email before creating or joining capsules.")
            return redirect("accounts:verification_notice")
        return view(request, *args, **kwargs)
    return wrapped
