"""URL configuration for the project."""

from django.contrib import admin
from django.urls import path, include, re_path
from core.exceptions import not_found

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('users.urls')),
    path('api/v1/tasks/', include('tasks.urls')),

    re_path(r"^api/", not_found),
]

handler404 = "core.exceptions.not_found"