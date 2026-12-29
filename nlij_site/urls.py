"""Root URL configuration for NLIJ Church backend."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="home", permanent=False), name="root-redirect"),
    path("nlijdashboard/", include("church.dashboard_urls")),
    path("admin/", admin.site.urls),
    path("nlij/", include("church.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
