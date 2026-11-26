import hashlib
import os
import re
import uuid
from pathlib import PurePath

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage


ALLOWED = {
    ".jpg": ("image/jpeg", lambda b: b.startswith(b"\xff\xd8\xff")),
    ".jpeg": ("image/jpeg", lambda b: b.startswith(b"\xff\xd8\xff")),
    ".png": ("image/png", lambda b: b.startswith(b"\x89PNG\r\n\x1a\n")),
    ".gif": ("image/gif", lambda b: b.startswith((b"GIF87a", b"GIF89a"))),
    ".webp": ("image/webp", lambda b: len(b) >= 12 and b[:4] == b"RIFF" and b[8:12] == b"WEBP"),
    ".pdf": ("application/pdf", lambda b: b.startswith(b"%PDF-")),
}
# `clean` means extension and signature validation passed. It is not an antivirus verdict.


def private_storage():
    os.makedirs(settings.PRIVATE_MEDIA_ROOT, exist_ok=True)
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT, base_url=None)


def validate_upload(upload):
    if upload.size <= 0 or upload.size > settings.MAX_ATTACHMENT_BYTES:
        raise ValidationError("Each file must be between 1 byte and 10 MB.")
    filename = PurePath(upload.name.replace("\\", "/")).name
    ext = PurePath(filename).suffix.lower()
    spec = ALLOWED.get(ext)
    if not spec:
        raise ValidationError("Choose a JPG, PNG, GIF, WebP, or PDF file.")
    mime, signature_check = spec
    head = upload.read(32)
    upload.seek(0)
    if not signature_check(head):
        raise ValidationError("The file contents do not match the selected file type.")
    safe_name = re.sub(r"[^A-Za-z0-9._ -]", "_", filename).strip(" .")[:180] or f"memory{ext}"
    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    return safe_name, ext, mime, digest.hexdigest()


def save_private_upload(upload, extension):
    key = f"attachments/{uuid.uuid4().hex}{extension}"
    stored = private_storage().save(key, upload)
    return stored
