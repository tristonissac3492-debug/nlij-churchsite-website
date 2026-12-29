"""Automated tests for NLIJ Church backend."""
import json
from datetime import date

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import (
    Announcement,
    Enquiry,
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
