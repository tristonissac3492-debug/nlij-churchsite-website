"""URL routes for the custom NLIJ Church Admin Dashboard."""
from django.urls import path

from . import dashboard_views as dv

urlpatterns = [
    path("login/", dv.dashboard_login, name="dashboard-login"),
    path("logout/", dv.dashboard_logout, name="dashboard-logout"),
    path("", dv.dashboard_home, name="dashboard-home"),
    path("site-settings/", dv.site_settings_edit, name="dashboard-site-settings"),
    # Announcements & Events
    path("announcements/", dv.announcement_list_view, name="dashboard-announcement-list"),
    path("announcements/add/", dv.announcement_add_view, name="dashboard-announcement-add"),
    path("announcements/<int:pk>/edit/", dv.announcement_edit_view, name="dashboard-announcement-edit"),
    path("announcements/<int:pk>/delete/", dv.announcement_delete_view, name="dashboard-announcement-delete"),
    # Ministries
    path("ministries/", dv.ministry_list_view, name="dashboard-ministry-list"),
    path("ministries/add/", dv.ministry_add_view, name="dashboard-ministry-add"),
    path("ministries/<int:pk>/edit/", dv.ministry_edit_view, name="dashboard-ministry-edit"),
    path("ministries/<int:pk>/delete/", dv.ministry_delete_view, name="dashboard-ministry-delete"),
    # Leaders
    path("leaders/", dv.leader_list_view, name="dashboard-leader-list"),
    path("leaders/add/", dv.leader_add_view, name="dashboard-leader-add"),
    path("leaders/<int:pk>/edit/", dv.leader_edit_view, name="dashboard-leader-edit"),
    path("leaders/<int:pk>/delete/", dv.leader_delete_view, name="dashboard-leader-delete"),
    # Sermons
    path("sermons/", dv.sermon_list_view, name="dashboard-sermon-list"),
    path("sermons/add/", dv.sermon_add_view, name="dashboard-sermon-add"),
    path("sermons/<int:pk>/edit/", dv.sermon_edit_view, name="dashboard-sermon-edit"),
    path("sermons/<int:pk>/delete/", dv.sermon_delete_view, name="dashboard-sermon-delete"),
    # Gallery
    path("gallery/", dv.gallery_list_view, name="dashboard-gallery-list"),
    path("gallery/add/", dv.gallery_add_view, name="dashboard-gallery-add"),
    path("gallery/delete-group/", dv.gallery_delete_group_view, name="dashboard-gallery-delete-group"),
    path("gallery/<int:pk>/edit/", dv.gallery_edit_view, name="dashboard-gallery-edit"),
    path("gallery/<int:pk>/delete/", dv.gallery_delete_view, name="dashboard-gallery-delete"),
    # Enquiries
    path("enquiries/", dv.enquiry_list_view, name="dashboard-enquiry-list"),
    path("enquiries/<int:pk>/", dv.enquiry_detail_view, name="dashboard-enquiry-detail"),
    path("enquiries/<int:pk>/delete/", dv.enquiry_delete_view, name="dashboard-enquiry-delete"),
    # Prayer Requests
    path("prayer-requests/", dv.prayer_list_view, name="dashboard-prayer-list"),
    path("prayer-requests/<int:pk>/", dv.prayer_detail_view, name="dashboard-prayer-detail"),
    path("prayer-requests/<int:pk>/delete/", dv.prayer_delete_view, name="dashboard-prayer-delete"),
]
