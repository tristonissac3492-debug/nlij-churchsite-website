"""Public read/submit views and admin-only management API views for NLIJ Church."""
import json
import logging
from functools import wraps

from django.conf import settings
from django.core.mail import send_mail
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import EnquiryForm, PrayerRequestForm
from .models import (
    Announcement,
    Enquiry,
    GalleryImage,
    Leader,
    Ministry,
    PrayerRequest,
    Sermon,
    SiteSettings,
)

logger = logging.getLogger(__name__)


def _file_url(request, field_file):
    if not field_file:
        return None
    try:
        return request.build_absolute_uri(field_file.url)
    except ValueError:
        return None


def _parse_payload(request):
    content_type = request.content_type or ""
    if "application/json" in content_type:
        if not request.body:
            return {}
        try:
            data = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None
        return data if isinstance(data, dict) else None
    return request.POST


def _notify_admin(subject, message):
    recipient = getattr(settings, "CHURCH_NOTIFY_EMAIL", "")
    if not recipient:
        return
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
    except Exception:
        logger.exception("Failed to send admin notification email")


def staff_required_json(view_func):
    """Require an authenticated staff/admin session; return JSON 401/403 otherwise."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Authentication required."}, status=401)
        if not request.user.is_staff:
            return JsonResponse({"error": "Admin access required."}, status=403)
        return view_func(request, *args, **kwargs)

    return wrapper


def _serialize_announcement(request, obj):
    return {
        "id": obj.id,
        "title": obj.title,
        "category": obj.category,
        "summary": obj.summary,
        "content": obj.content,
        "event_date": obj.event_date.isoformat() if obj.event_date else None,
        "event_time": obj.event_time.strftime("%H:%M") if obj.event_time else None,
        "location": obj.location,
        "image_url": _file_url(request, obj.image),
        "is_featured": obj.is_featured,
        "created_at": obj.created_at.isoformat(),
        "updated_at": obj.updated_at.isoformat(),
    }


def _serialize_enquiry(obj):
    return {
        "id": obj.id,
        "name": obj.name,
        "email": obj.email,
        "phone": obj.phone,
        "subject": obj.subject,
        "message": obj.message,
        "status": obj.status,
        "admin_notes": obj.admin_notes,
        "created_at": obj.created_at.isoformat(),
        "updated_at": obj.updated_at.isoformat(),
    }


def _serialize_prayer_request(obj):
    return {
        "id": obj.id,
        "name": "Anonymous" if obj.is_anonymous else obj.name,
        "email": "" if obj.is_anonymous else obj.email,
        "phone": "" if obj.is_anonymous else obj.phone,
        "is_anonymous": obj.is_anonymous,
        "is_confidential": obj.is_confidential,
        "request_text": obj.request_text,
        "status": obj.status,
        "admin_notes": obj.admin_notes,
        "created_at": obj.created_at.isoformat(),
        "updated_at": obj.updated_at.isoformat(),
    }


def _is_safe_google_maps_embed(url):
    if not url:
        return False
    return url.startswith(
        ("https://www.google.com/maps/embed", "https://maps.google.com/maps")
    )


# ---------------------------------------------------------------------------
# Public HTML Pages (no login required)
# ---------------------------------------------------------------------------


def _build_gallery_entries(photos):
    """Group published gallery photos by event_name into album cards and standalone tiles."""
    grouped_map = {}
    ordered_entries = []

    for photo in photos:
        event_name = (photo.event_name or "").strip()
        if event_name:
            key = event_name.lower()
            if key not in grouped_map:
                entry = {
                    "is_group": True,
                    "album_key": f"group-{len(ordered_entries)}",
                    "group_name": event_name,
                    "cover": photo,
                    "photos": [],
                }
                grouped_map[key] = entry
                ordered_entries.append(entry)
            grouped_map[key]["photos"].append(photo)
        else:
            ordered_entries.append(
                {
                    "is_group": False,
                    "album_key": "__standalone__",
                    "cover": photo,
                    "photos": [photo],
                }
            )

    albums_data = {}
    standalone_slides = []
    standalone_index = 0

    for entry in ordered_entries:
        if entry["is_group"] and len(entry["photos"]) > 1:
            entry["count"] = len(entry["photos"])
            albums_data[entry["album_key"]] = [
                {
                    "src": p.image.url,
                    "title": p.title,
                    "caption": p.caption or entry["group_name"],
                    "album": entry["group_name"],
                }
                for p in entry["photos"]
            ]
            entry["start_index"] = 0
        else:
            photo = entry["cover"]
            entry["is_group"] = False
            entry["album_key"] = "__standalone__"
            entry["count"] = 1
            entry["start_index"] = standalone_index
            standalone_slides.append(
                {
                    "src": photo.image.url,
                    "title": photo.title,
                    "caption": photo.caption or photo.event_name,
                    "album": photo.event_name or "",
                }
            )
            standalone_index += 1

    if standalone_slides:
        albums_data["__standalone__"] = standalone_slides

    return ordered_entries, albums_data


@require_GET
@ensure_csrf_cookie
def home_view(request):
    """Render the public-facing NLIJ Church website homepage."""
    site = SiteSettings.get_solo()
    all_gallery = list(GalleryImage.objects.filter(is_published=True))
    gallery_entries, gallery_albums = _build_gallery_entries(all_gallery)
    context = {
        "site": site,
        "map_embed_safe": _is_safe_google_maps_embed(site.map_embed_url),
        "announcements": Announcement.objects.filter(is_published=True)[:12],
        "ministries": Ministry.objects.filter(is_active=True),
        "leaders": Leader.objects.filter(is_active=True),
        "sermons": Sermon.objects.filter(is_published=True)[:6],
        "gallery_images": all_gallery[:12],
        "gallery_entries": gallery_entries,
        "gallery_albums": gallery_albums,
    }
    return render(request, "church/home.html", context)


@require_GET
@ensure_csrf_cookie
def announcement_detail_page(request, pk):
    """Render full details for a single published event or announcement."""
    site = SiteSettings.get_solo()
    item = get_object_or_404(Announcement, pk=pk, is_published=True)
    return render(
        request,
        "church/announcement_detail.html",
        {"site": site, "item": item},
    )


# ---------------------------------------------------------------------------
# Root API Overview & CSRF
# ---------------------------------------------------------------------------


@require_GET
def api_root(request):
    """Overview of available backend endpoints."""
    return JsonResponse(
        {
            "service": "NLIJ Church Backend",
            "admin_panel": request.build_absolute_uri("/admin/"),
            "public_endpoints": {
                "csrf_token": "/api/csrf/",
                "site_info": "/api/site-info/",
                "announcements": "/api/announcements/",
                "ministries": "/api/ministries/",
                "leaders": "/api/leaders/",
                "sermons": "/api/sermons/",
                "gallery": "/api/gallery/",
                "submit_enquiry": "POST /api/enquiries/",
                "submit_prayer_request": "POST /api/prayer-requests/",
            },
            "admin_endpoints": {
                "summary": "GET /api/admin/summary/",
                "enquiries": "GET /api/admin/enquiries/",
                "enquiry_detail": "PATCH|DELETE /api/admin/enquiries/<id>/",
                "prayer_requests": "GET /api/admin/prayer-requests/",
                "prayer_request_detail": "PATCH|DELETE /api/admin/prayer-requests/<id>/",
            },
        }
    )


@require_GET
@ensure_csrf_cookie
def csrf_token_view(request):
    """Return a CSRF token and set the CSRF cookie for form POST requests."""
    return JsonResponse({"csrfToken": get_token(request)})


# ---------------------------------------------------------------------------
# Public Read-Only Content Endpoints (no login required)
# ---------------------------------------------------------------------------


@require_GET
def site_info(request):
    info = SiteSettings.get_solo()
    return JsonResponse(
        {
            "church_name": info.church_name,
            "tagline": info.tagline,
            "about_text": info.about_text,
            "mission": info.mission,
            "vision": info.vision,
            "statement_of_faith": info.statement_of_faith,
            "service_times": info.service_times,
            "address": info.address,
            "phone": info.phone,
            "email": info.email,
            "livestream_url": info.livestream_url,
            "youtube_url": info.youtube_url,
            "facebook_url": info.facebook_url,
            "instagram_url": info.instagram_url,
            "map_embed_url": info.map_embed_url,
            "donation_url": info.donation_url,
            "donation_instructions": info.donation_instructions,
            "logo_url": _file_url(request, info.logo),
            "hero_image_url": _file_url(request, info.hero_image),
            "updated_at": info.updated_at.isoformat(),
        }
    )


@require_GET
def announcement_list(request):
    qs = Announcement.objects.filter(is_published=True)
    category = request.GET.get("category")
    if category in dict(Announcement.Category.choices):
        qs = qs.filter(category=category)
    featured = request.GET.get("featured")
    if featured and featured.lower() in ("1", "true", "yes"):
        qs = qs.filter(is_featured=True)
    return JsonResponse({"results": [_serialize_announcement(request, obj) for obj in qs]})


@require_GET
def announcement_detail(request, pk):
    obj = get_object_or_404(Announcement, pk=pk, is_published=True)
    return JsonResponse(_serialize_announcement(request, obj))


@require_GET
def ministry_list(request):
    qs = Ministry.objects.filter(is_active=True)
    results = [
        {
            "id": obj.id,
            "name": obj.name,
            "description": obj.description,
            "leader_name": obj.leader_name,
            "meeting_schedule": obj.meeting_schedule,
            "contact_email": obj.contact_email,
            "image_url": _file_url(request, obj.image),
            "display_order": obj.display_order,
        }
        for obj in qs
    ]
    return JsonResponse({"results": results})


@require_GET
def leader_list(request):
    qs = Leader.objects.filter(is_active=True)
    results = [
        {
            "id": obj.id,
            "name": obj.name,
            "role": obj.role,
            "bio": obj.bio,
            "photo_url": _file_url(request, obj.photo),
            "display_order": obj.display_order,
        }
        for obj in qs
    ]
    return JsonResponse({"results": results})


@require_GET
def sermon_list(request):
    qs = Sermon.objects.filter(is_published=True)
    results = [
        {
            "id": obj.id,
            "title": obj.title,
            "speaker": obj.speaker,
            "scripture_reference": obj.scripture_reference,
            "date": obj.date.isoformat(),
            "description": obj.description,
            "video_url": obj.video_url,
            "audio_url": obj.audio_url,
            "notes_pdf_url": _file_url(request, obj.notes_pdf),
        }
        for obj in qs
    ]
    return JsonResponse({"results": results})


@require_GET
def gallery_list(request):
    qs = GalleryImage.objects.filter(is_published=True)
    results = [
        {
            "id": obj.id,
            "title": obj.title,
            "caption": obj.caption,
            "event_name": obj.event_name,
            "image_url": _file_url(request, obj.image),
            "uploaded_at": obj.uploaded_at.isoformat(),
        }
        for obj in qs
    ]
    return JsonResponse({"results": results})


# ---------------------------------------------------------------------------
# Public Submission Endpoints (no login required, CSRF + honeypot protected)
# ---------------------------------------------------------------------------


@require_POST
def submit_enquiry(request):
    payload = _parse_payload(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    form = EnquiryForm(payload)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors}, status=400)

    enquiry = form.save()
    _notify_admin(
        subject=f"[NLIJ Enquiry] {enquiry.subject or 'New Enquiry'} - {enquiry.name}",
        message=(
            f"Name: {enquiry.name}\n"
            f"Email: {enquiry.email or '-'}\n"
            f"Phone: {enquiry.phone or '-'}\n\n"
            f"Message:\n{enquiry.message}"
        ),
    )
    return JsonResponse(
        {
            "id": enquiry.id,
            "message": "Thank you. Your enquiry has been received.",
        },
        status=201,
    )


@require_POST
def submit_prayer_request(request):
    payload = _parse_payload(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    form = PrayerRequestForm(payload)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors}, status=400)

    prayer_req = form.save()
    sender = "Anonymous" if prayer_req.is_anonymous or not prayer_req.name else prayer_req.name
    _notify_admin(
        subject=f"[NLIJ Prayer Request] From {sender}",
        message=(
            "A new prayer request has been submitted. "
            "Please sign in to the Admin Panel to read and manage it."
        ),
    )
    return JsonResponse(
        {
            "id": prayer_req.id,
            "message": "Thank you. Your prayer request has been received.",
        },
        status=201,
    )


# ---------------------------------------------------------------------------
# Admin-Only JSON Endpoints (staff session required)
# ---------------------------------------------------------------------------


@require_GET
@staff_required_json
def admin_summary(request):
    return JsonResponse(
        {
            "announcements": Announcement.objects.count(),
            "ministries": Ministry.objects.count(),
            "leaders": Leader.objects.count(),
            "sermons": Sermon.objects.count(),
            "gallery_images": GalleryImage.objects.count(),
            "enquiries_total": Enquiry.objects.count(),
            "enquiries_new": Enquiry.objects.filter(status=Enquiry.Status.NEW).count(),
            "prayer_requests_total": PrayerRequest.objects.count(),
            "prayer_requests_new": PrayerRequest.objects.filter(
                status=PrayerRequest.Status.NEW
            ).count(),
        }
    )


@require_GET
@staff_required_json
def admin_enquiry_list(request):
    qs = Enquiry.objects.all()
    status = request.GET.get("status")
    if status in dict(Enquiry.Status.choices):
        qs = qs.filter(status=status)
    return JsonResponse({"results": [_serialize_enquiry(obj) for obj in qs]})


@require_http_methods(["PATCH", "DELETE"])
@staff_required_json
def admin_enquiry_detail(request, pk):
    obj = get_object_or_404(Enquiry, pk=pk)
    if request.method == "DELETE":
        obj.delete()
        return JsonResponse({"deleted": True})

    payload = _parse_payload(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    update_fields = []
    if "status" in payload:
        if payload["status"] not in dict(Enquiry.Status.choices):
            return JsonResponse({"error": "Invalid status value."}, status=400)
        obj.status = payload["status"]
        update_fields.append("status")
    if "admin_notes" in payload:
        obj.admin_notes = str(payload["admin_notes"])
        update_fields.append("admin_notes")

    if update_fields:
        update_fields.append("updated_at")
        obj.save(update_fields=update_fields)

    return JsonResponse(_serialize_enquiry(obj))


@require_GET
@staff_required_json
def admin_prayer_request_list(request):
    qs = PrayerRequest.objects.all()
    status = request.GET.get("status")
    if status in dict(PrayerRequest.Status.choices):
        qs = qs.filter(status=status)
    return JsonResponse({"results": [_serialize_prayer_request(obj) for obj in qs]})


@require_http_methods(["PATCH", "DELETE"])
@staff_required_json
def admin_prayer_request_detail(request, pk):
    obj = get_object_or_404(PrayerRequest, pk=pk)
    if request.method == "DELETE":
        obj.delete()
        return JsonResponse({"deleted": True})

    payload = _parse_payload(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    update_fields = []
    if "status" in payload:
        if payload["status"] not in dict(PrayerRequest.Status.choices):
            return JsonResponse({"error": "Invalid status value."}, status=400)
        obj.status = payload["status"]
        update_fields.append("status")
    if "admin_notes" in payload:
        obj.admin_notes = str(payload["admin_notes"])
        update_fields.append("admin_notes")

    if update_fields:
        update_fields.append("updated_at")
        obj.save(update_fields=update_fields)

    return JsonResponse(_serialize_prayer_request(obj))
