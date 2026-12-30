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


class MultipleFileInput(forms.ClearableFileInput):
    """File input widget allowing selection of multiple files at once."""

    allow_multiple_selected = True


class MultipleFileField(forms.ImageField):
    """Form field that validates one or more uploaded image files."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault(
            "widget",
            MultipleFileInput(attrs={"accept": "image/*", "multiple": True}),
        )
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            files = [f for f in data if f]
            if self.required and not files:
                raise forms.ValidationError(self.error_messages["required"])
            return [single_file_clean(f, initial) for f in files]
        if not data:
            if self.required:
                raise forms.ValidationError(self.error_messages["required"])
            return []
        return [single_file_clean(data, initial)]


class GalleryBulkUploadForm(forms.Form):
    """Upload one or multiple photos together into a named gallery group/album."""

    event_name = forms.CharField(
        max_length=150,
        required=False,
        label="Group / Album Name",
        help_text="Example: Christmas Celebration 2026. Photos with the same group name appear together as one album.",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "e.g., Christmas Celebration 2026",
                "list": "existing-gallery-groups",
                "autocomplete": "off",
            }
        ),
    )
    title = forms.CharField(
        max_length=150,
        required=False,
        label="Title / Base Name (optional)",
        help_text="Leave blank to use each photo's filename, or enter a base name (e.g., Xmas Celebration) to auto-number them.",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Optional — auto-filled from filename if empty",
            }
        ),
    )
    caption = forms.CharField(
        max_length=300,
        required=False,
        label="Shared Caption (optional)",
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 2,
                "placeholder": "Optional caption applied to every photo in this upload",
            }
        ),
    )
    images = MultipleFileField(
        required=True,
        label="Select Photo(s)",
        widget=MultipleFileInput(
            attrs={
                "class": "form-control",
                "accept": "image/*",
                "multiple": True,
            }
        ),
    )
    is_published = forms.BooleanField(
        required=False,
        initial=True,
        label="Publish immediately on the website",
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )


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
