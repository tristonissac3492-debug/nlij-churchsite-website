"""Automated tests for NLIJ Church backend."""
import io
import json
import re
import tempfile
from datetime import date

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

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

User = get_user_model()


class PublicContentTests(TestCase):
    def setUp(self):
        self.client = Client()
        SiteSettings.objects.create(
            church_name="NLIJ Church",
            service_times="Sunday 9:30 AM",
            address="123 Grace Road",
        )
        self.published = Announcement.objects.create(
            title="Sunday Service",
            category=Announcement.Category.EVENT,
            content="Join us for worship.",
            event_date=date(2027, 1, 3),
            is_featured=True,
            is_published=True,
        )
        self.hidden = Announcement.objects.create(
            title="Draft Announcement",
            content="Not yet public.",
            is_published=False,
        )
        Ministry.objects.create(name="Youth Ministry", description="Teens fellowship")
        Ministry.objects.create(name="Old Group", description="Inactive", is_active=False)
        Leader.objects.create(name="Pastor John", role="Senior Pastor")
        Sermon.objects.create(
            title="Walking in Hope",
            speaker="Pastor John",
            date=date(2026, 12, 27),
            is_published=True,
        )

    def test_home_page_and_announcement_detail_html(self):
        res = self.client.get(reverse("home"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "NLIJ Church")
        self.assertContains(res, "Sunday Service")
        self.assertContains(res, "Youth Ministry")
        self.assertContains(res, "Walking in Hope")
        self.assertNotContains(res, "Draft Announcement")

        detail_ok = self.client.get(
            reverse("announcement-detail-page", args=[self.published.pk])
        )
        self.assertEqual(detail_ok.status_code, 200)
        self.assertContains(detail_ok, "Join us for worship.")

        detail_hidden = self.client.get(
            reverse("announcement-detail-page", args=[self.hidden.pk])
        )
        self.assertEqual(detail_hidden.status_code, 404)

    def test_root_and_site_info(self):
        res = self.client.get(reverse("api-root"))
        self.assertEqual(res.status_code, 200)
        self.assertIn("public_endpoints", res.json())

        info = self.client.get(reverse("site-info"))
        self.assertEqual(info.status_code, 200)
        self.assertEqual(info.json()["church_name"], "NLIJ Church")
        self.assertEqual(info.json()["service_times"], "Sunday 9:30 AM")

    def test_only_published_and_active_content_returned(self):
        ann = self.client.get(reverse("announcement-list")).json()["results"]
        self.assertEqual([a["title"] for a in ann], ["Sunday Service"])

        detail_hidden = self.client.get(
            reverse("announcement-detail", args=[self.hidden.pk])
        )
        self.assertEqual(detail_hidden.status_code, 404)

        ministries = self.client.get(reverse("ministry-list")).json()["results"]
        self.assertEqual([m["name"] for m in ministries], ["Youth Ministry"])

        leaders = self.client.get(reverse("leader-list")).json()["results"]
        self.assertEqual(len(leaders), 1)

        sermons = self.client.get(reverse("sermon-list")).json()["results"]
        self.assertEqual(sermons[0]["title"], "Walking in Hope")

    def test_youtube_url_parsing_and_featured_sermon_embed(self):
        from .models import extract_youtube_video_id

        samples = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ",
            "https://www.youtube.com/live/dQw4w9WgXcQ?feature=share",
            "https://www.youtube.com/embed/dQw4w9WgXcQ",
            "https://www.youtube.com/shorts/dQw4w9WgXcQ",
        ]
        for url in samples:
            self.assertEqual(extract_youtube_video_id(url), "dQw4w9WgXcQ")
        self.assertIsNone(extract_youtube_video_id("https://example.com/not-yt"))

        Sermon.objects.create(
            title="Grace Abounds",
            speaker="Pr Kingston Vincent",
            date=date(2026, 12, 28),
            video_url="https://youtu.be/dQw4w9WgXcQ",
            is_published=True,
        )
        res = self.client.get(reverse("home"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(
            res, "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?rel=0"
        )
        self.assertContains(res, "Latest Message")
        self.assertContains(res, "Grace Abounds")
        self.assertContains(res, "Walking in Hope")


class SubmissionAndAdminAccessTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_password = "StrongTestPassword!99"
        self.admin = User.objects.create_superuser(
            username="testadmin",
            email="admin@example.com",
            password=self.admin_password,
        )
        self.regular_user = User.objects.create_user(
            username="member",
            password="MemberTestPassword!99",
        )

    def test_submit_enquiry_json_and_validation(self):
        bad = self.client.post(
            reverse("submit-enquiry"),
            data=json.dumps({"name": "Alice", "message": "Hello"}),
            content_type="application/json",
        )
        self.assertEqual(bad.status_code, 400)

        spam = self.client.post(
            reverse("submit-enquiry"),
            data=json.dumps(
                {
                    "name": "Bot",
                    "email": "bot@example.com",
                    "message": "Spam",
                    "website": "http://spam.invalid",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(spam.status_code, 400)
        self.assertEqual(Enquiry.objects.count(), 0)

        ok = self.client.post(
            reverse("submit-enquiry"),
            data=json.dumps(
                {
                    "name": "Alice",
                    "email": "alice@example.com",
                    "subject": "Service timings",
                    "message": "What time is Sunday service?",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(ok.status_code, 201)
        self.assertEqual(Enquiry.objects.count(), 1)

    def test_submit_anonymous_prayer_request(self):
        res = self.client.post(
            reverse("submit-prayer-request"),
            data=json.dumps(
                {
                    "name": "Should Be Cleared",
                    "email": "hidden@example.com",
                    "is_anonymous": True,
                    "request_text": "Please pray for my family.",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 201)
        pr = PrayerRequest.objects.get()
        self.assertEqual(pr.name, "")
        self.assertEqual(pr.email, "")
        self.assertTrue(pr.is_confidential)

    def test_private_endpoints_block_unauthenticated_and_non_staff(self):
        for name in ("admin-summary", "admin-enquiry-list", "admin-prayer-request-list"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 401)

        self.client.force_login(self.regular_user)
        for name in ("admin-summary", "admin-enquiry-list", "admin-prayer-request-list"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_admin_can_view_update_and_delete_submissions(self):
        enquiry = Enquiry.objects.create(
            name="Bob",
            phone="9999999999",
            message="Need directions",
        )
        prayer = PrayerRequest.objects.create(
            name="Carol",
            request_text="Pray for healing",
        )

        self.assertTrue(
            self.client.login(username="testadmin", password=self.admin_password)
        )

        summary = self.client.get(reverse("admin-summary"))
        self.assertEqual(summary.status_code, 200)
        self.assertEqual(summary.json()["enquiries_new"], 1)
        self.assertEqual(summary.json()["prayer_requests_new"], 1)

        # Update enquiry status
        patch_res = self.client.patch(
            reverse("admin-enquiry-detail", args=[enquiry.pk]),
            data=json.dumps({"status": "replied", "admin_notes": "Called Bob"}),
            content_type="application/json",
        )
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(patch_res.json()["status"], "replied")

        # Update prayer request status
        pr_patch = self.client.patch(
            reverse("admin-prayer-request-detail", args=[prayer.pk]),
            data=json.dumps({"status": "prayed"}),
            content_type="application/json",
        )
        self.assertEqual(pr_patch.status_code, 200)
        self.assertEqual(pr_patch.json()["status"], "prayed")

        # Delete enquiry
        del_res = self.client.delete(reverse("admin-enquiry-detail", args=[enquiry.pk]))
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(Enquiry.objects.count(), 0)

        # Confirm Django Admin login page loads
        admin_index = self.client.get("/admin/")
        self.assertEqual(admin_index.status_code, 200)


class CustomDashboardTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_password = "StrongTestPassword!99"
        self.admin = User.objects.create_superuser(
            username="dashadmin",
            email="dash@example.com",
            password=self.admin_password,
        )
        self.member = User.objects.create_user(
            username="dashmember",
            password="MemberPassword!99",
        )

    def test_dashboard_requires_staff_login(self):
        res = self.client.get(reverse("dashboard-home"))
        self.assertEqual(res.status_code, 302)
        self.assertIn(reverse("dashboard-login"), res["Location"])

        self.client.force_login(self.member)
        res_member = self.client.get(reverse("dashboard-home"))
        self.assertEqual(res_member.status_code, 403)

    def test_dashboard_login_crud_and_inbox_flow(self):
        # Sign in via custom login form
        login_res = self.client.post(
            reverse("dashboard-login"),
            {"username": "dashadmin", "password": self.admin_password},
        )
        self.assertRedirects(login_res, reverse("dashboard-home"))

        # Overview renders cleanly
        home_res = self.client.get(reverse("dashboard-home"))
        self.assertEqual(home_res.status_code, 200)
        self.assertContains(home_res, "Dashboard Overview")

        # Create, edit, and delete an announcement
        add_res = self.client.post(
            reverse("dashboard-announcement-add"),
            {
                "title": "Easter Worship",
                "category": Announcement.Category.SPECIAL_SERVICE,
                "summary": "Special Sunday celebration",
                "content": "All are welcome!",
                "is_featured": "on",
                "is_published": "on",
            },
        )
        self.assertRedirects(add_res, reverse("dashboard-announcement-list"))
        ann = Announcement.objects.get(title="Easter Worship")

        edit_res = self.client.post(
            reverse("dashboard-announcement-edit", args=[ann.pk]),
            {
                "title": "Easter Worship Service",
                "category": Announcement.Category.SPECIAL_SERVICE,
                "summary": "Updated summary",
                "content": "All are welcome!",
                "is_published": "on",
            },
        )
        self.assertRedirects(edit_res, reverse("dashboard-announcement-list"))
        ann.refresh_from_db()
        self.assertEqual(ann.title, "Easter Worship Service")

        del_res = self.client.post(
            reverse("dashboard-announcement-delete", args=[ann.pk])
        )
        self.assertRedirects(del_res, reverse("dashboard-announcement-list"))
        self.assertEqual(Announcement.objects.count(), 0)

        # Manage an enquiry (auto-marks as read on view, updates to replied)
        enq = Enquiry.objects.create(
            name="David", email="david@example.com", message="Service info?"
        )
        detail_res = self.client.get(
            reverse("dashboard-enquiry-detail", args=[enq.pk])
        )
        self.assertEqual(detail_res.status_code, 200)
        enq.refresh_from_db()
        self.assertEqual(enq.status, Enquiry.Status.READ)

        self.client.post(
            reverse("dashboard-enquiry-detail", args=[enq.pk]),
            {"status": "replied", "admin_notes": "Sent email"},
        )
        enq.refresh_from_db()
        self.assertEqual(enq.status, Enquiry.Status.REPLIED)

        # Manage a prayer request
        pr = PrayerRequest.objects.create(
            is_anonymous=True, request_text="Pray for peace"
        )
        pr_res = self.client.get(reverse("dashboard-prayer-detail", args=[pr.pk]))
        self.assertEqual(pr_res.status_code, 200)
        self.assertContains(pr_res, "Anonymous")

        self.client.post(
            reverse("dashboard-prayer-detail", args=[pr.pk]),
            {"status": "prayed", "admin_notes": "Prayed in morning meeting"},
        )
        pr.refresh_from_db()
        self.assertEqual(pr.status, PrayerRequest.Status.PRAYED)

        # Site settings page updates cleanly
        SiteSettings.get_solo()
        s_res = self.client.post(
            reverse("dashboard-site-settings"),
            {"church_name": "NLIJ Community Church", "tagline": "Hope for all"},
        )
        self.assertRedirects(s_res, reverse("dashboard-site-settings"))
        self.assertEqual(SiteSettings.get_solo().church_name, "NLIJ Community Church")

        # Verify dashboard pages send no-store cache headers
        self.assertIn("no-store", home_res.headers.get("Cache-Control", ""))

        # Logout flushes server session, clears cookie, and blocks returning to dashboard
        session_key = self.client.session.session_key
        from django.contrib.sessions.models import Session

        self.assertTrue(Session.objects.filter(session_key=session_key).exists())
        out_res = self.client.post(reverse("dashboard-logout"))
        self.assertRedirects(out_res, reverse("dashboard-login"))
        self.assertIn("no-store", out_res.headers.get("Cache-Control", ""))
        self.assertFalse(Session.objects.filter(session_key=session_key).exists())
        self.assertEqual(out_res.cookies["sessionid"].value, "")
        after_out = self.client.get(reverse("dashboard-home"))
        self.assertEqual(after_out.status_code, 302)
        self.assertIn(reverse("dashboard-login"), after_out["Location"])


def _make_test_image(name="photo.png", color=(40, 80, 120)):
    buf = io.BytesIO()
    Image.new("RGB", (32, 24), color=color).save(buf, format="PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


class GalleryBulkUploadAndAlbumTests(TestCase):
    def setUp(self):
        self._tmp_media = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp_media.cleanup)
        self._override = override_settings(MEDIA_ROOT=self._tmp_media.name)
        self._override.enable()
        self.addCleanup(self._override.disable)

        self.client = Client()
        self.admin_password = "StrongTestPassword!99"
        self.admin = User.objects.create_superuser(
            username="galleryadmin",
            email="gallery@example.com",
            password=self.admin_password,
        )
        self.client.force_login(self.admin)

    def test_bulk_upload_multiple_photos_as_group(self):
        files = [
            _make_test_image("xmas_tree.png", (10, 120, 40)),
            _make_test_image("xmas_choir.png", (180, 30, 30)),
            _make_test_image("xmas_dinner.png", (200, 160, 40)),
        ]
        res = self.client.post(
            reverse("dashboard-gallery-add"),
            {
                "event_name": "Christmas Celebration 2026",
                "title": "Xmas Celebration",
                "caption": "Joyful Christmas gathering",
                "is_published": "on",
                "images": files,
            },
        )
        self.assertEqual(res.status_code, 302)
        self.assertIn("group=Christmas+Celebration+2026", res["Location"])

        uploaded = list(GalleryImage.objects.order_by("id"))
        self.assertEqual(len(uploaded), 3)
        self.assertEqual(
            [p.title for p in uploaded],
            ["Xmas Celebration 1", "Xmas Celebration 2", "Xmas Celebration 3"],
        )
        self.assertTrue(all(p.event_name == "Christmas Celebration 2026" for p in uploaded))
        self.assertTrue(all(p.caption == "Joyful Christmas gathering" for p in uploaded))
        self.assertTrue(all(p.is_published for p in uploaded))

    def test_bulk_upload_derives_titles_from_filenames_when_blank(self):
        files = [
            _make_test_image("carol_night-2026.png"),
            _make_test_image("santa__gifts.png"),
        ]
        res = self.client.post(
            reverse("dashboard-gallery-add"),
            {
                "event_name": "Xmas 2026",
                "title": "",
                "is_published": "on",
                "images": files,
            },
        )
        self.assertEqual(res.status_code, 302)
        titles = sorted(GalleryImage.objects.values_list("title", flat=True))
        self.assertEqual(titles, ["carol night 2026", "santa gifts"])

    def test_ajax_single_photo_upload_and_validation(self):
        ok_res = self.client.post(
            reverse("dashboard-gallery-add"),
            {
                "event_name": "Christmas 2026",
                "title": "Candlelight 1",
                "is_published": "on",
                "images": [_make_test_image("candle.png")],
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(ok_res.status_code, 201)
        data = ok_res.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["photos"][0]["title"], "Candlelight 1")

        bad_res = self.client.post(
            reverse("dashboard-gallery-add"),
            {"event_name": "Christmas 2026", "is_published": "on"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(bad_res.status_code, 400)
        self.assertFalse(bad_res.json()["ok"])
        self.assertIn("images", bad_res.json()["errors"])

    def test_dashboard_group_filter_and_delete_group(self):
        GalleryImage.objects.create(
            title="Xmas 1", event_name="Christmas 2026", image=_make_test_image("x1.png")
        )
        GalleryImage.objects.create(
            title="Xmas 2", event_name="christmas 2026", image=_make_test_image("x2.png")
        )
        GalleryImage.objects.create(
            title="Solo Photo", event_name="", image=_make_test_image("solo.png")
        )

        # Group filter shows only matching group (case-insensitive)
        grp_res = self.client.get(
            reverse("dashboard-gallery-list"), {"group": "Christmas 2026"}
        )
        self.assertEqual(grp_res.status_code, 200)
        self.assertContains(grp_res, "Xmas 1")
        self.assertContains(grp_res, "Xmas 2")
        self.assertNotContains(grp_res, "Solo Photo")

        # Ungrouped filter shows only ungrouped photo
        solo_res = self.client.get(
            reverse("dashboard-gallery-list"), {"group": "__ungrouped__"}
        )
        self.assertContains(solo_res, "Solo Photo")
        self.assertNotContains(solo_res, "Xmas 1")

        # Empty group delete does not wipe ungrouped photos
        self.client.post(reverse("dashboard-gallery-delete-group"), {"event_name": ""})
        self.assertEqual(GalleryImage.objects.count(), 3)

        # Delete specific group removes only that group
        del_res = self.client.post(
            reverse("dashboard-gallery-delete-group"),
            {"event_name": "Christmas 2026"},
        )
        self.assertRedirects(del_res, reverse("dashboard-gallery-list"))
        self.assertEqual(
            list(GalleryImage.objects.values_list("title", flat=True)),
            ["Solo Photo"],
        )

    def test_public_homepage_groups_more_than_12_photos_into_album(self):
        SiteSettings.get_solo()
        for idx in range(1, 16):
            GalleryImage.objects.create(
                title=f"Xmas Photo {idx}",
                event_name="Christmas Celebration 2026",
                image=_make_test_image(f"xmas_{idx}.png"),
                is_published=True,
            )
        GalleryImage.objects.create(
            title="Hidden Xmas",
            event_name="Christmas Celebration 2026",
            image=_make_test_image("hidden.png"),
            is_published=False,
        )
        GalleryImage.objects.create(
            title="Sunday Fellowship",
            event_name="",
            image=_make_test_image("solo.png"),
            is_published=True,
        )

        self.client.logout()
        res = self.client.get(reverse("home"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Christmas Celebration 2026")
        self.assertContains(res, "15 Photos")
        self.assertContains(res, "Sunday Fellowship")
        self.assertNotContains(res, "Hidden Xmas")

        match = re.search(
            r'<script id="galleryAlbumsData" type="application/json">(.*?)</script>',
            res.content.decode("utf-8"),
            re.DOTALL,
        )
        self.assertIsNotNone(match)
        albums = json.loads(match.group(1))
        group_key = next(k for k in albums if k != "__standalone__")
        self.assertEqual(len(albums[group_key]), 15)
        self.assertEqual(len(albums["__standalone__"]), 1)
        self.assertEqual(albums["__standalone__"][0]["title"], "Sunday Fellowship")

    def test_gallery_add_prefills_group_from_query_param(self):
        res = self.client.get(
            reverse("dashboard-gallery-add"),
            {"group": "Christmas Celebration 2026"},
        )
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'value="Christmas Celebration 2026"')
