"""The Gateway's public URL surface.

Reviewer Console paths are deliberately absent and must stay absent: the
Console is a separate surface on its own network scope (ARCHITECTURE.md §4,
MELK-0025). A route to it from here would turn any hole in a public interface
into a hole in thousands of people's identity documents.
"""
from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("api.urls")),
]
