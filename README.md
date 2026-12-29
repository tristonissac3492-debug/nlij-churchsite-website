# NLIJ Church Backend (Django)

Backend and SQLite database for the NLIJ Church website with two stakeholders:
- **Admin:** Logs into `/admin/` (or uses `/api/admin/...` after login) to add/update/delete church content and view/manage enquiries and prayer requests.
- **Public Visitor:** No login required. Can view all published church content and submit enquiries or prayer requests.

## Quick Start (Windows PowerShell)

```powershell
# 1. Activate the virtual environment
.\env\Scripts\Activate.ps1

# 2. Run database migrations (already created for local setup)
python manage.py migrate

# 3. Start the server
python manage.py runserver
```

- **Public Website:** http://127.0.0.1:8000/
- **Custom Admin Dashboard:** http://127.0.0.1:8000/dashboard/
- **Django Admin (technical fallback):** http://127.0.0.1:8000/admin/
- **API Overview:** http://127.0.0.1:8000/api/

## Endpoints

### Public (No Login Required)
- `GET /api/csrf/` — Get CSRF token & cookie for form POST requests
- `GET /api/site-info/` — Church name, about, service times, address, contact, livestream, donations
- `GET /api/announcements/` — Published announcements/events (filters: `?category=event`, `?featured=true`)
- `GET /api/announcements/<id>/` — Single published announcement/event
- `GET /api/ministries/` — Active ministries
- `GET /api/leaders/` — Active pastors/leaders
- `GET /api/sermons/` — Published sermons & PDF bulletins
- `GET /api/gallery/` — Published gallery photos
- `POST /api/enquiries/` — Submit an enquiry (JSON or form data; includes honeypot `website` field)
- `POST /api/prayer-requests/` — Submit a prayer request (supports `is_anonymous: true`)

### Admin Only (Requires Staff Login Session)
- Full CRUD for all models at **`/admin/`**
- `GET /api/admin/summary/` — Dashboard counts
- `GET /api/admin/enquiries/` — List enquiries (`?status=new`)
- `PATCH|DELETE /api/admin/enquiries/<id>/` — Update status/notes or delete
- `GET /api/admin/prayer-requests/` — List prayer requests (`?status=new`)
- `PATCH|DELETE /api/admin/prayer-requests/<id>/` — Update status/notes or delete

## Security Checklist Before Hosting Online
1. **Change the default admin password immediately** before deploying to a public server (`python manage.py changepassword adminnlij`).
2. Copy `.env.example` to `.env`, set `DJANGO_DEBUG=False`, set a strong random `DJANGO_SECRET_KEY`, and configure `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`.
3. Always serve over **HTTPS** so admin logins and prayer requests are encrypted.
4. For hosts without persistent disk (e.g., Render/Railway), switch to PostgreSQL and cloud media storage (Cloudinary or S3).
