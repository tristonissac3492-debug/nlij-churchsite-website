"""Forms and validation for public submissions and admin dashboard CRUD."""
from django import forms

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


def _apply_bootstrap(form):
    """Apply Bootstrap 5 classes to every widget on a ModelForm."""
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs.setdefault("class", "form-check-input")
        elif isinstance(widget, forms.Select):
            widget.attrs.setdefault("class", "form-select")
        else:
            existing = widget.attrs.get("class", "")
            if "form-control" not in existing:
                widget.attrs["class"] = (existing + " form-control").strip()
        if isinstance(widget, forms.Textarea):
            widget.attrs.setdefault("rows", 4)


class BootstrapModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap(self)


class SiteSettingsForm(BootstrapModelForm):
    class Meta:
        model = SiteSettings
        fields = [
            "church_name",
            "tagline",
            "about_text",
            "mission",
            "vision",
            "statement_of_faith",
            "service_times",
            "address",
            "phone",
            "email",
            "livestream_url",
            "youtube_url",
            "facebook_url",
            "instagram_url",
            "map_embed_url",
            "donation_url",
            "donation_instructions",
            "logo",
            "hero_image",
        ]


class AnnouncementForm(BootstrapModelForm):
    class Meta:
        model = Announcement
        fields = [
            "title",
            "category",
            "summary",
            "content",
            "event_date",
            "event_time",
            "location",
            "image",
            "is_featured",
            "is_published",
        ]
        widgets = {
            "event_date": forms.DateInput(attrs={"type": "date"}),
            "event_time": forms.TimeInput(attrs={"type": "time"}),
        }


class MinistryForm(BootstrapModelForm):
    class Meta:
        model = Ministry
        fields = [
            "name",
            "description",
            "leader_name",
            "meeting_schedule",
            "contact_email",
            "image",
            "display_order",
            "is_active",
        ]


class LeaderForm(BootstrapModelForm):
    class Meta:
        model = Leader
        fields = ["name", "role", "bio", "photo", "display_order", "is_active"]


class SermonForm(BootstrapModelForm):
    class Meta:
        model = Sermon
        fields = [
            "title",
            "speaker",
            "scripture_reference",
            "date",
            "description",
            "video_url",
            "audio_url",
            "notes_pdf",
            "is_published",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
        }


class GalleryImageForm(BootstrapModelForm):
    class Meta:
        model = GalleryImage
        fields = ["title", "caption", "event_name", "image", "is_published"]


class EnquiryManageForm(BootstrapModelForm):
    class Meta:
        model = Enquiry
        fields = ["status", "admin_notes"]


class PrayerRequestManageForm(BootstrapModelForm):
    class Meta:
        model = PrayerRequest
        fields = ["status", "admin_notes"]


class EnquiryForm(forms.ModelForm):
    # Hidden honeypot field to catch basic bots
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Enquiry
        fields = ["name", "email", "phone", "subject", "message"]

    def clean_website(self):
        value = self.cleaned_data.get("website", "")
        if value:
            raise forms.ValidationError("Spam submission rejected.")
        return value

    def clean(self):
        cleaned = super().clean()
        email = (cleaned.get("email") or "").strip()
        phone = (cleaned.get("phone") or "").strip()
        if not email and not phone:
            raise forms.ValidationError(
                "Please provide at least an email address or phone number."
            )
        return cleaned


class PrayerRequestForm(forms.ModelForm):
    # Hidden honeypot field to catch basic bots
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = PrayerRequest
        fields = [
            "name",
            "email",
            "phone",
            "is_anonymous",
            "is_confidential",
            "request_text",
        ]

    def clean_website(self):
        value = self.cleaned_data.get("website", "")
        if value:
            raise forms.ValidationError("Spam submission rejected.")
        return value

    def clean(self):
        cleaned = super().clean()
        if "is_confidential" not in self.data:
            cleaned["is_confidential"] = True
        if cleaned.get("is_anonymous"):
            cleaned["name"] = ""
            cleaned["email"] = ""
            cleaned["phone"] = ""
        return cleaned
