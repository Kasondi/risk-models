import hashlib
import hmac
import json
import logging
from collections import Counter

from django.conf import settings
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.template import TemplateDoesNotExist
from django.views.decorators.csrf import csrf_exempt
from rest_framework import generics, status, viewsets
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from . import github_sync
from .models import Education, Experience, Profile, Project, Skill
from .serializers import (
    ContactMessageSerializer,
    EducationSerializer,
    ExperienceSerializer,
    ProfileSerializer,
    ProjectDetailSerializer,
    ProjectListSerializer,
    SkillSerializer,
)

log = logging.getLogger(__name__)


@api_view(["GET"])
def profile(request):
    obj = Profile.load()
    if obj is None:
        return Response({"detail": "Profile not set up yet."}, status=status.HTTP_404_NOT_FOUND)
    return Response(ProfileSerializer(obj, context={"request": request}).data)


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    lookup_field = "slug"
    filterset_fields = {"language": ["exact"], "is_featured": ["exact"], "source": ["exact"]}
    search_fields = ["title", "summary", "language", "topics"]
    ordering_fields = ["repo_pushed_at", "stars", "title", "created_at"]

    def get_queryset(self):
        return Project.objects.filter(is_visible=True)

    def get_serializer_class(self):
        return ProjectDetailSerializer if self.action == "retrieve" else ProjectListSerializer


class ExperienceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Experience.objects.all()
    serializer_class = ExperienceSerializer


class EducationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Education.objects.all()
    serializer_class = EducationSerializer


class SkillViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Skill.objects.all()
    serializer_class = SkillSerializer
    pagination_class = None


@api_view(["GET"])
def stats(request):
    projects = Project.objects.filter(is_visible=True)
    languages = Counter(p.language for p in projects if p.language)
    return Response(
        {
            "projects": projects.count(),
            "stars": sum(p.stars for p in projects),
            "languages": [{"name": k, "count": v} for k, v in languages.most_common()],
        }
    )


class ContactCreateView(generics.CreateAPIView):
    serializer_class = ContactMessageSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "contact"


@api_view(["GET"])
def health(request):
    return Response({"status": "ok"})


# --- Sync endpoints ---------------------------------------------------------


@api_view(["POST"])
@authentication_classes([])
@permission_classes([])
@throttle_classes([])
def trigger_sync(request):
    """Run a full GitHub sync. Requires `Authorization: Bearer <SYNC_API_TOKEN>`."""
    expected = settings.SYNC_API_TOKEN
    supplied = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not expected or not hmac.compare_digest(supplied, expected):
        return Response({"detail": "Invalid or missing sync token."}, status=status.HTTP_401_UNAUTHORIZED)
    try:
        result = github_sync.sync_all(trigger="api")
    except github_sync.GitHubSyncError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
    return Response(result.as_dict())


def _valid_signature(body: bytes, header: str) -> bool:
    secret = settings.GITHUB_WEBHOOK_SECRET
    if not secret or not header.startswith("sha256="):
        return False
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={digest}", header)


# Repo-level events that should refresh the project.
REFRESH_EVENTS = {"push", "release", "repository", "public", "star", "fork"}


@csrf_exempt
def github_webhook(request):
    """Receives GitHub webhooks (repo, org or GitHub App level)."""
    if request.method != "POST":
        return HttpResponse(status=405)
    if not _valid_signature(request.body, request.headers.get("X-Hub-Signature-256", "")):
        return HttpResponse("Invalid signature", status=401)

    event = request.headers.get("X-GitHub-Event", "")
    if event == "ping":
        return HttpResponse("pong")
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return HttpResponse("Bad JSON", status=400)

    repo = payload.get("repository") or {}
    if event not in REFRESH_EVENTS or not repo.get("full_name"):
        return HttpResponse("ignored", status=202)

    try:
        if event == "repository" and payload.get("action") == "deleted":
            github_sync.hide_repo(github_id=repo.get("id"))
        else:
            github_sync.sync_one(repo["full_name"])
    except github_sync.GitHubSyncError:
        log.exception("Webhook sync failed")
        return HttpResponse("sync failed", status=502)
    return HttpResponse("ok")


# --- Frontend ---------------------------------------------------------------


def spa(request, *args, **kwargs):
    """Serve the built React app for every non-API route (client-side routing)."""
    try:
        return render(request, "index.html")
    except TemplateDoesNotExist:
        if settings.DEBUG:
            return HttpResponse(
                "Frontend not built. Run `npm run dev` in frontend/ (http://localhost:5173) "
                "or `npm run build` to serve it from Django.",
                content_type="text/plain",
            )
        raise Http404("Frontend build missing")
