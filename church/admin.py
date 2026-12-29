"""Django Admin configuration for NLIJ Church."""
from django.contrib import admin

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

admin.site.site_header = "NLIJ Church Administration"
admin.site.site_title = "NLIJ Admin"
admin.site.index_title = "Manage Church Content, Enquiries & Prayer Requests"


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ("Identity", {"fields": ("church_name", "tagline", "logo", "hero_image")}),
        ("About & Beliefs", {"fields": ("about_text", "mission", "vision", "statement_of_faith")}),
        ("Service & Location", {"fields": ("service_times", "address", "phone", "email", "map_embed_url")}),
        ("Media & Social Links", {"fields": ("livestream_url", "youtube_url", "facebook_url", "instagram_url")}),
        ("Giving / Donations", {"fields": ("donation_url", "donation_instructions")}),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "event_date", "location", "is_featured", "is_published", "updated_at")
    list_filter = ("category", "is_featured", "is_published", "event_date")
    search_fields = ("title", "summary", "content", "location")
    list_editable = ("is_featured", "is_published")
    date_hierarchy = "created_at"


@admin.register(Ministry)
class MinistryAdmin(admin.ModelAdmin):
    list_display = ("name", "leader_name", "meeting_schedule", "display_order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "description", "leader_name")
    list_editable = ("display_order", "is_active")


@admin.register(Leader)
class LeaderAdmin(admin.ModelAdmin):
    list_display = ("name", "role", "display_order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "role", "bio")
    list_editable = ("display_order", "is_active")


@admin.register(Sermon)
class SermonAdmin(admin.ModelAdmin):
    list_display = ("title", "speaker", "scripture_reference", "date", "is_published")
    list_filter = ("is_published", "date", "speaker")
    search_fields = ("title", "speaker", "scripture_reference", "description")
    list_editable = ("is_published",)
    date_hierarchy = "date"


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = ("title", "event_name", "is_published", "uploaded_at")
    list_filter = ("is_published", "event_name", "uploaded_at")
    search_fields = ("title", "caption", "event_name")
    list_editable = ("is_published",)


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ("name", "subject", "email", "phone", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("name", "email", "phone", "subject", "message", "admin_notes")
    list_editable = ("status",)
    date_hierarchy = "created_at"
    actions = ("mark_as_read", "mark_as_replied", "mark_as_archived")

    def get_readonly_fields(self, request, obj=None):
        if obj is not None:
            return ("name", "email", "phone", "subject", "message", "created_at", "updated_at")
        return ("created_at", "updated_at")

    @admin.action(description="Mark selected enquiries as Read")
    def mark_as_read(self, request, queryset):
        queryset.update(status=Enquiry.Status.READ)

    @admin.action(description="Mark selected enquiries as Replied")
    def mark_as_replied(self, request, queryset):
        queryset.update(status=Enquiry.Status.REPLIED)

    @admin.action(description="Archive selected enquiries")
    def mark_as_archived(self, request, queryset):
        queryset.update(status=Enquiry.Status.ARCHIVED)


@admin.register(PrayerRequest)
class PrayerRequestAdmin(admin.ModelAdmin):
    list_display = ("display_sender", "is_confidential", "status", "created_at")
    list_filter = ("status", "is_anonymous", "is_confidential", "created_at")
    search_fields = ("name", "email", "phone", "request_text", "admin_notes")
    list_editable = ("status",)
    date_hierarchy = "created_at"
    actions = ("mark_as_prayed", "mark_as_followed_up", "mark_as_archived")

    @admin.display(description="Requested By")
    def display_sender(self, obj):
        return "Anonymous" if obj.is_anonymous or not obj.name else obj.name

    def get_readonly_fields(self, request, obj=None):
        if obj is not None:
            return (
                "name",
                "email",
                "phone",
                "is_anonymous",
                "is_confidential",
                "request_text",
                "created_at",
                "updated_at",
            )
        return ("created_at", "updated_at")

    @admin.action(description="Mark selected prayer requests as Prayed For")
    def mark_as_prayed(self, request, queryset):
        queryset.update(status=PrayerRequest.Status.PRAYED)

    @admin.action(description="Mark selected prayer requests as Followed Up")
    def mark_as_followed_up(self, request, queryset):
        queryset.update(status=PrayerRequest.Status.FOLLOWED_UP)

    @admin.action(description="Archive selected prayer requests")
    def mark_as_archived(self, request, queryset):
        queryset.update(status=PrayerRequest.Status.ARCHIVED)
