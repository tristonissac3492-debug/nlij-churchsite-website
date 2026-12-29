"""URL routes for the NLIJ Church app."""
from django.urls import path

from . import views

urlpatterns = [
    # Public HTML pages (no login required)
    path("", views.home_view, name="home"),
    path(
        "announcements/<int:pk>/",
        views.announcement_detail_page,
        name="announcement-detail-page",
    ),
    # API overview & CSRF helper
    path("api/", views.api_root, name="api-root"),
    path("api/csrf/", views.csrf_token_view, name="csrf-token"),
    # Public read-only content API
    path("api/site-info/", views.site_info, name="site-info"),
    path("api/announcements/", views.announcement_list, name="announcement-list"),
    path("api/announcements/<int:pk>/", views.announcement_detail, name="announcement-detail"),
    path("api/ministries/", views.ministry_list, name="ministry-list"),
    path("api/leaders/", views.leader_list, name="leader-list"),
    path("api/sermons/", views.sermon_list, name="sermon-list"),
    path("api/gallery/", views.gallery_list, name="gallery-list"),
    # Public form submissions (write-only)
    path("api/enquiries/", views.submit_enquiry, name="submit-enquiry"),
    path("api/prayer-requests/", views.submit_prayer_request, name="submit-prayer-request"),
    # Admin-only endpoints (staff login required)
    path("api/admin/summary/", views.admin_summary, name="admin-summary"),
    path("api/admin/enquiries/", views.admin_enquiry_list, name="admin-enquiry-list"),
    path("api/admin/enquiries/<int:pk>/", views.admin_enquiry_detail, name="admin-enquiry-detail"),
    path(
        "api/admin/prayer-requests/",
        views.admin_prayer_request_list,
        name="admin-prayer-request-list",
    ),
    path(
        "api/admin/prayer-requests/<int:pk>/",
        views.admin_prayer_request_detail,
        name="admin-prayer-request-detail",
    ),
]
