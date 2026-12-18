from django.contrib import admin
from django.urls import include, path

handler404 = "content.views.not_found"
handler500 = "content.views.server_error"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include("content.urls")),
]
