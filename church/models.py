"""Database models for the NLIJ Church website backend."""
import re
from urllib.parse import parse_qs, urlparse

from django.core.exceptions import ValidationError
from django.db import models


_YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_youtube_video_id(url):
    """Return the 11-char YouTube video ID from common watch/share/live/embed URLs."""
    if not url:
        return None
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]

    video_id = None
    if host == "youtu.be":
        video_id = parsed.path.strip("/").split("/")[0]
    elif host in ("youtube.com", "m.youtube.com", "youtube-nocookie.com"):
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [None])[0]
        else:
            parts = [p for p in parsed.path.split("/") if p]
            if len(parts) >= 2 and parts[0] in ("embed", "live", "shorts", "v"):
                video_id = parts[1]

    if video_id and _YOUTUBE_ID_RE.match(video_id):
        return video_id
    return None


class SiteSettings(models.Model):
    """Singleton record storing general church details editable by admin."""

    church_name = models.CharField(max_length=150, default="NLIJ Church")
    tagline = models.CharField(max_length=255, blank=True)
    about_text = models.TextField(blank=True)
    mission = models.TextField(blank=True)
    vision = models.TextField(blank=True)
    statement_of_faith = models.TextField(blank=True)

    service_times = models.TextField(
        blank=True,
        help_text="e.g., Sunday Worship: 9:30 AM | Wednesday Bible Study: 7:00 PM",
    )
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)

    livestream_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    map_embed_url = models.URLField(
        max_length=500,
        blank=True,
        help_text="Google Maps embed URL (https://www.google.com/maps/embed?...)",
    )

    donation_url = models.URLField(blank=True)
    donation_instructions = models.TextField(blank=True)

    logo = models.ImageField(upload_to="site/", blank=True, null=True)
    hero_image = models.ImageField(upload_to="site/", blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Site Settings"
        verbose_name_plural = "Site Settings"

    def __str__(self):
        return self.church_name

    def clean(self):
        if not self.pk and SiteSettings.objects.exists():
            raise ValidationError("Only one Site Settings record is allowed.")

    def save(self, *args, **kwargs):
        if not self.pk and not SiteSettings.objects.exists():
            self.pk = 1
        self.full_clean()
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls):
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create(church_name="NLIJ Church")
        return obj


class Announcement(models.Model):
    """Announcements, upcoming events, and special services."""

    class Category(models.TextChoices):
        ANNOUNCEMENT = "announcement", "Announcement"
        EVENT = "event", "Event"
        SPECIAL_SERVICE = "special_service", "Special Service"

    title = models.CharField(max_length=200)
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.ANNOUNCEMENT
    )
    summary = models.CharField(max_length=300, blank=True)
    content = models.TextField()
    event_date = models.DateField(blank=True, null=True)
    event_time = models.TimeField(blank=True, null=True)
    location = models.CharField(max_length=200, blank=True)
    image = models.ImageField(upload_to="announcements/", blank=True, null=True)
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "event_date", "-created_at"]

    def __str__(self):
        return self.title


class Ministry(models.Model):
    """Church ministries and fellowship groups (Youth, Choir, Kids, Outreach, etc.)."""

    name = models.CharField(max_length=150)
    description = models.TextField()
    leader_name = models.CharField(max_length=120, blank=True)
    meeting_schedule = models.CharField(max_length=200, blank=True)
    contact_email = models.EmailField(blank=True)
    image = models.ImageField(upload_to="ministries/", blank=True, null=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Ministries"
        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name


class Leader(models.Model):
    """Pastors and church leadership profiles."""

    name = models.CharField(max_length=150)
    role = models.CharField(max_length=120)
    bio = models.TextField(blank=True)
    photo = models.ImageField(upload_to="leaders/", blank=True, null=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "name"]

    def __str__(self):
        return f"{self.name} ({self.role})"


class Sermon(models.Model):
    """Sermons, video/audio links, and PDF bulletins or notes."""

    title = models.CharField(max_length=200)
    speaker = models.CharField(max_length=120)
    scripture_reference = models.CharField(max_length=150, blank=True)
    date = models.DateField()
    description = models.TextField(blank=True)
    video_url = models.URLField(blank=True)
    audio_url = models.URLField(blank=True)
    notes_pdf = models.FileField(upload_to="sermons/", blank=True, null=True)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.title} - {self.speaker} ({self.date})"

    @property
    def youtube_video_id(self):
        return extract_youtube_video_id(self.video_url)

    @property
    def youtube_embed_url(self):
        vid = self.youtube_video_id
        return f"https://www.youtube-nocookie.com/embed/{vid}?rel=0" if vid else None

    @property
    def youtube_thumbnail_url(self):
        vid = self.youtube_video_id
        return f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else None


class GalleryImage(models.Model):
    """Church event and community photos."""

    title = models.CharField(max_length=150)
    caption = models.CharField(max_length=300, blank=True)
    event_name = models.CharField(max_length=150, blank=True)
    image = models.ImageField(upload_to="gallery/")
    is_published = models.BooleanField(default=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.title


class Enquiry(models.Model):
    """Public contact/enquiry submissions. Visible to admin only."""

    class Status(models.TextChoices):
        NEW = "new", "New"
        READ = "read", "Read"
        REPLIED = "replied", "Replied"
        ARCHIVED = "archived", "Archived"

    name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW
    )
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Enquiries"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.subject or 'General Enquiry'} ({self.status})"


class PrayerRequest(models.Model):
    """Public prayer requests. Strictly private and visible to admin only."""

    class Status(models.TextChoices):
        NEW = "new", "New"
        PRAYED = "prayed", "Prayed For"
        FOLLOWED_UP = "followed_up", "Followed Up"
        ARCHIVED = "archived", "Archived"

    name = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    is_anonymous = models.BooleanField(default=False)
    is_confidential = models.BooleanField(default=True)
    request_text = models.TextField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW
    )
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        display_name = "Anonymous" if self.is_anonymous or not self.name else self.name
        return f"Prayer Request from {display_name} ({self.status})"
