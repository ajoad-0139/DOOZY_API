"""URL configuration for the project."""

from django.contrib import admin
from django.urls import path, include, re_path
from tasks.exceptions import not_found

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/auth', include('auth.urls')),
    path('api/v1/tasks', include('tasks.urls')),

    re_path(r"^api/", not_found),
]

handler404 = "tasks.exceptions.not_found"