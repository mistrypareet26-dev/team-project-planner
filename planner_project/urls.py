from django.urls import path, include

urlpatterns = [
    path("api/", include("planner_app.urls")),
]