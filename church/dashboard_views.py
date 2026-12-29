"""Custom Bootstrap Admin Dashboard views for NLIJ Church."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.cache import add_never_cache_headers
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .forms import (
    AnnouncementForm,
    EnquiryManageForm,
    GalleryImageForm,
    LeaderForm,
    MinistryForm,
    PrayerRequestManageForm,
    SermonForm,
    SiteSettingsForm,
)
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


def staff_required(view_func):
    """Redirect guests to dashboard login, block non-staff users, and prevent caching."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            login_url = reverse("dashboard-login")
            response = redirect(f"{login_url}?next={request.get_full_path()}")
            add_never_cache_headers(response)
            return response
        if not request.user.is_staff:
            response = HttpResponseForbidden("Admin access required.")
            add_never_cache_headers(response)
            return response
        response = view_func(request, *args, **kwargs)
        add_never_cache_headers(response)
        response["Pragma"] = "no-cache"
        return response

    return wrapper


def _base_context(active_nav, page_title, **extra):
    ctx = {
        "site": SiteSettings.get_solo(),
        "active_nav": active_nav,
        "page_title": page_title,
        "new_enquiries_count": Enquiry.objects.filter(status=Enquiry.Status.NEW).count(),
        "new_prayers_count": PrayerRequest.objects.filter(
            status=PrayerRequest.Status.NEW
        ).count(),
    }
    ctx.update(extra)
    return ctx


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------


@never_cache
def dashboard_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("dashboard-home")

    next_url = request.POST.get("next") or request.GET.get("next") or ""
    form = AuthenticationForm(request, data=request.POST or None)
    for field in form.fields.values():
        field.widget.attrs["class"] = "form-control"

    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        if not user.is_staff:
            messages.error(request, "This account does not have admin access.")
        else:
            login(request, user)
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            ):
                return redirect(next_url)
            return redirect("dashboard-home")

    return render(
        request,
        "dashboard/login.html",
        {
            "form": form,
            "site": SiteSettings.get_solo(),
            "next": next_url,
        },
    )


@never_cache
@require_POST
def dashboard_logout(request):
    """Flush server-side session, delete session cookie, and block cached back-navigation."""
    from django.conf import settings

    logout(request)
    request.session.flush()
    messages.info(request, "You have been signed out securely.")
    response = redirect("dashboard-login")
    response.delete_cookie(
        settings.SESSION_COOKIE_NAME,
        path=settings.SESSION_COOKIE_PATH,
        domain=settings.SESSION_COOKIE_DOMAIN,
    )
    add_never_cache_headers(response)
    response["Pragma"] = "no-cache"
    return response


# ---------------------------------------------------------------------------
# Overview
# ---------------------------------------------------------------------------


@staff_required
def dashboard_home(request):
    stats = {
        "enquiries_new": Enquiry.objects.filter(status=Enquiry.Status.NEW).count(),
        "enquiries_total": Enquiry.objects.count(),
        "prayers_new": PrayerRequest.objects.filter(status=PrayerRequest.Status.NEW).count(),
        "prayers_total": PrayerRequest.objects.count(),
        "announcements": Announcement.objects.count(),
        "sermons": Sermon.objects.count(),
        "ministries": Ministry.objects.count(),
        "leaders": Leader.objects.count(),
        "gallery": GalleryImage.objects.count(),
    }
    return render(
        request,
        "dashboard/overview.html",
        _base_context(
            "overview",
            "Dashboard Overview",
            stats=stats,
            recent_enquiries=Enquiry.objects.all()[:5],
            recent_prayers=PrayerRequest.objects.all()[:5],
        ),
    )


# ---------------------------------------------------------------------------
# Site Settings (Singleton)
# ---------------------------------------------------------------------------


@staff_required
def site_settings_edit(request):
    instance = SiteSettings.get_solo()
    form = SiteSettingsForm(
        request.POST or None, request.FILES or None, instance=instance
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Church site settings saved successfully.")
        return redirect("dashboard-site-settings")

    return render(
        request,
        "dashboard/item_form.html",
        _base_context(
            "settings",
            "Site Settings",
            form=form,
            form_heading="Edit Church Site Settings",
            cancel_url=reverse("dashboard-home"),
            submit_label="Save Settings",
            is_settings=True,
        ),
    )


# ---------------------------------------------------------------------------
# Generic Content CRUD Helper
# ---------------------------------------------------------------------------


CONTENT_CONFIGS = {
    "announcements": {
        "model": Announcement,
        "form": AnnouncementForm,
        "nav": "announcements",
        "title": "Events & Announcements",
        "singular": "Event / Announcement",
        "icon": "bi-megaphone",
        "search_fields": ("title", "summary", "content", "location"),
        "list_url": "dashboard-announcement-list",
        "add_url": "dashboard-announcement-add",
        "edit_url": "dashboard-announcement-edit",
        "delete_url": "dashboard-announcement-delete",
    },
    "ministries": {
        "model": Ministry,
        "form": MinistryForm,
        "nav": "ministries",
        "title": "Ministries",
        "singular": "Ministry",
        "icon": "bi-people",
        "search_fields": ("name", "description", "leader_name"),
        "list_url": "dashboard-ministry-list",
        "add_url": "dashboard-ministry-add",
        "edit_url": "dashboard-ministry-edit",
        "delete_url": "dashboard-ministry-delete",
    },
    "leaders": {
        "model": Leader,
        "form": LeaderForm,
        "nav": "leaders",
        "title": "Leadership Team",
        "singular": "Leader",
        "icon": "bi-person-badge",
        "search_fields": ("name", "role", "bio"),
        "list_url": "dashboard-leader-list",
        "add_url": "dashboard-leader-add",
        "edit_url": "dashboard-leader-edit",
        "delete_url": "dashboard-leader-delete",
    },
    "sermons": {
        "model": Sermon,
        "form": SermonForm,
        "nav": "sermons",
        "title": "Sermons & Media",
        "singular": "Sermon",
        "icon": "bi-mic",
        "search_fields": ("title", "speaker", "scripture_reference", "description"),
        "list_url": "dashboard-sermon-list",
        "add_url": "dashboard-sermon-add",
        "edit_url": "dashboard-sermon-edit",
        "delete_url": "dashboard-sermon-delete",
    },
    "gallery": {
        "model": GalleryImage,
        "form": GalleryImageForm,
        "nav": "gallery",
        "title": "Photo Gallery",
        "singular": "Photo",
        "icon": "bi-images",
        "search_fields": ("title", "caption", "event_name"),
        "list_url": "dashboard-gallery-list",
        "add_url": "dashboard-gallery-add",
        "edit_url": "dashboard-gallery-edit",
        "delete_url": "dashboard-gallery-delete",
    },
}


def _row_meta(key, obj):
    if key == "announcements":
        subtitle = obj.event_date.strftime("%b %d, %Y") if obj.event_date else "No event date"
        if obj.location:
            subtitle += f" · {obj.location}"
        return {
            "id": obj.pk,
            "primary": obj.title,
            "secondary": subtitle,
            "badge": obj.get_category_display(),
            "status_label": "Published" if obj.is_published else "Draft",
            "status_ok": obj.is_published,
            "extra": "Featured" if obj.is_featured else "",
        }
    if key == "ministries":
        return {
            "id": obj.pk,
            "primary": obj.name,
            "secondary": obj.meeting_schedule or obj.leader_name or "—",
            "badge": f"Order {obj.display_order}",
            "status_label": "Active" if obj.is_active else "Inactive",
            "status_ok": obj.is_active,
            "extra": obj.leader_name,
        }
    if key == "leaders":
        return {
            "id": obj.pk,
            "primary": obj.name,
            "secondary": obj.role,
            "badge": f"Order {obj.display_order}",
            "status_label": "Active" if obj.is_active else "Hidden",
            "status_ok": obj.is_active,
            "extra": "",
        }
    if key == "sermons":
        return {
            "id": obj.pk,
            "primary": obj.title,
            "secondary": f"{obj.speaker} · {obj.date.strftime('%b %d, %Y')}",
            "badge": obj.scripture_reference or "Sermon",
            "status_label": "Published" if obj.is_published else "Draft",
            "status_ok": obj.is_published,
            "extra": "",
        }
    return {
        "id": obj.pk,
        "primary": str(obj),
        "secondary": "",
        "badge": "",
        "status_label": "",
        "status_ok": True,
        "extra": "",
    }


def _content_list(request, key):
    cfg = CONTENT_CONFIGS[key]
    q = (request.GET.get("q") or "").strip()
    qs = cfg["model"].objects.all()
    if q:
        query = Q()
        for field in cfg["search_fields"]:
            query |= Q(**{f"{field}__icontains": q})
        qs = qs.filter(query)

    if key == "gallery":
        return render(
            request,
            "dashboard/gallery_list.html",
            _base_context(
                cfg["nav"],
                cfg["title"],
                photos=qs,
                q=q,
                cfg=cfg,
            ),
        )

    rows = [
        {
            **_row_meta(key, obj),
            "edit_url": reverse(cfg["edit_url"], args=[obj.pk]),
            "delete_url": reverse(cfg["delete_url"], args=[obj.pk]),
        }
        for obj in qs
    ]
    return render(
        request,
        "dashboard/item_list.html",
        _base_context(
            cfg["nav"],
            cfg["title"],
            rows=rows,
            q=q,
            cfg=cfg,
            add_url=reverse(cfg["add_url"]),
        ),
    )


def _content_edit(request, key, pk=None):
    cfg = CONTENT_CONFIGS[key]
    instance = get_object_or_404(cfg["model"], pk=pk) if pk else None
    form = cfg["form"](request.POST or None, request.FILES or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        action = "updated" if instance else "created"
        messages.success(request, f"{cfg['singular']} \"{obj}\" {action} successfully.")
        return redirect(cfg["list_url"])

    heading = f"Edit {cfg['singular']}" if instance else f"Add {cfg['singular']}"
    return render(
        request,
        "dashboard/item_form.html",
        _base_context(
            cfg["nav"],
            heading,
            form=form,
            form_heading=heading,
            cancel_url=reverse(cfg["list_url"]),
            submit_label="Save Changes" if instance else f"Create {cfg['singular']}",
            is_settings=False,
        ),
    )


def _content_delete(request, key, pk):
    cfg = CONTENT_CONFIGS[key]
    obj = get_object_or_404(cfg["model"], pk=pk)
    name = str(obj)
    obj.delete()
    messages.success(request, f"{cfg['singular']} \"{name}\" deleted.")
    return redirect(cfg["list_url"])


@staff_required
def announcement_list_view(request):
    return _content_list(request, "announcements")


@staff_required
def announcement_add_view(request):
    return _content_edit(request, "announcements")


@staff_required
def announcement_edit_view(request, pk):
    return _content_edit(request, "announcements", pk)


@staff_required
@require_POST
def announcement_delete_view(request, pk):
    return _content_delete(request, "announcements", pk)


@staff_required
def ministry_list_view(request):
    return _content_list(request, "ministries")


@staff_required
def ministry_add_view(request):
    return _content_edit(request, "ministries")


@staff_required
def ministry_edit_view(request, pk):
    return _content_edit(request, "ministries", pk)


@staff_required
@require_POST
def ministry_delete_view(request, pk):
    return _content_delete(request, "ministries", pk)


@staff_required
def leader_list_view(request):
    return _content_list(request, "leaders")


@staff_required
def leader_add_view(request):
    return _content_edit(request, "leaders")


@staff_required
def leader_edit_view(request, pk):
    return _content_edit(request, "leaders", pk)


@staff_required
@require_POST
def leader_delete_view(request, pk):
    return _content_delete(request, "leaders", pk)


@staff_required
def sermon_list_view(request):
    return _content_list(request, "sermons")


@staff_required
def sermon_add_view(request):
    return _content_edit(request, "sermons")


@staff_required
def sermon_edit_view(request, pk):
    return _content_edit(request, "sermons", pk)


@staff_required
@require_POST
def sermon_delete_view(request, pk):
    return _content_delete(request, "sermons", pk)


@staff_required
def gallery_list_view(request):
    return _content_list(request, "gallery")


@staff_required
def gallery_add_view(request):
    return _content_edit(request, "gallery")


@staff_required
def gallery_edit_view(request, pk):
    return _content_edit(request, "gallery", pk)


@staff_required
@require_POST
def gallery_delete_view(request, pk):
    return _content_delete(request, "gallery", pk)


# ---------------------------------------------------------------------------
# Enquiries Inbox
# ---------------------------------------------------------------------------


@staff_required
def enquiry_list_view(request):
    status = request.GET.get("status", "")
    q = (request.GET.get("q") or "").strip()
    qs = Enquiry.objects.all()
    if status in dict(Enquiry.Status.choices):
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
            | Q(subject__icontains=q)
            | Q(message__icontains=q)
        )
    return render(
        request,
        "dashboard/enquiry_list.html",
        _base_context(
            "enquiries",
            "Enquiries",
            enquiries=qs,
            status_filter=status,
            status_choices=Enquiry.Status.choices,
            q=q,
        ),
    )


@staff_required
def enquiry_detail_view(request, pk):
    item = get_object_or_404(Enquiry, pk=pk)
    if request.method == "GET" and item.status == Enquiry.Status.NEW:
        item.status = Enquiry.Status.READ
        item.save(update_fields=["status", "updated_at"])

    form = EnquiryManageForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Enquiry status and notes updated.")
        return redirect("dashboard-enquiry-detail", pk=item.pk)

    return render(
        request,
        "dashboard/enquiry_detail.html",
        _base_context("enquiries", f"Enquiry from {item.name}", item=item, form=form),
    )


@staff_required
@require_POST
def enquiry_delete_view(request, pk):
    item = get_object_or_404(Enquiry, pk=pk)
    item.delete()
    messages.success(request, "Enquiry deleted.")
    return redirect("dashboard-enquiry-list")


# ---------------------------------------------------------------------------
# Prayer Requests Inbox
# ---------------------------------------------------------------------------


@staff_required
def prayer_list_view(request):
    status = request.GET.get("status", "")
    q = (request.GET.get("q") or "").strip()
    qs = PrayerRequest.objects.all()
    if status in dict(PrayerRequest.Status.choices):
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
            | Q(request_text__icontains=q)
        )
    return render(
        request,
        "dashboard/prayer_list.html",
        _base_context(
            "prayers",
            "Prayer Requests",
            prayers=qs,
            status_filter=status,
            status_choices=PrayerRequest.Status.choices,
            q=q,
        ),
    )


@staff_required
def prayer_detail_view(request, pk):
    item = get_object_or_404(PrayerRequest, pk=pk)
    form = PrayerRequestManageForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Prayer request status and notes updated.")
        return redirect("dashboard-prayer-detail", pk=item.pk)

    sender = "Anonymous" if item.is_anonymous or not item.name else item.name
    return render(
        request,
        "dashboard/prayer_detail.html",
        _base_context("prayers", f"Prayer Request ({sender})", item=item, sender=sender, form=form),
    )


@staff_required
@require_POST
def prayer_delete_view(request, pk):
    item = get_object_or_404(PrayerRequest, pk=pk)
    item.delete()
    messages.success(request, "Prayer request deleted.")
    return redirect("dashboard-prayer-list")
