from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("projects", views.ProjectViewSet, basename="project")
router.register("experience", views.ExperienceViewSet)
router.register("education", views.EducationViewSet)
router.register("skills", views.SkillViewSet)

urlpatterns = [
    path("profile/", views.profile, name="profile"),
    path("stats/", views.stats, name="stats"),
    path("contact/", views.ContactCreateView.as_view(), name="contact"),
    path("health/", views.health, name="health"),
    path("sync/", views.trigger_sync, name="sync"),
    path("github/webhook/", views.github_webhook, name="github-webhook"),
    path("", include(router.urls)),
]
