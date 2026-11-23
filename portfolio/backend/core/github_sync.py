"""
GitHub → portfolio synchronisation.

Every repository you own becomes a `Project`. Three things can trigger a sync:

1. `python manage.py sync_github` (run on a schedule by cron / Render cron job)
2. `POST /api/sync/` with the SYNC_API_TOKEN (run by the scheduled GitHub Action)
3. GitHub webhooks to `/api/github/webhook/` (instant updates on push/edit)

The sync is idempotent: repos are matched on their permanent GitHub id, so
renaming a repo updates the existing project instead of creating a new one.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime

import requests
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .models import Project, SyncLog

log = logging.getLogger(__name__)

API = "https://api.github.com"
TIMEOUT = 15
MAX_README_CHARS = 200_000


class GitHubSyncError(Exception):
    pass


@dataclass
class SyncResult:
    created: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"created": self.created, "updated": self.updated, "removed": self.removed}


class GitHubClient:
    def __init__(self, token: str = "", session: requests.Session | None = None):
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "portfolio-sync",
            }
        )
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"
        self.authenticated = bool(token)

    def _get(self, url: str, **kwargs) -> requests.Response:
        resp = self.session.get(url, timeout=TIMEOUT, **kwargs)
        if resp.status_code == 403 and resp.headers.get("X-RateLimit-Remaining") == "0":
            raise GitHubSyncError("GitHub API rate limit exceeded; set GITHUB_TOKEN to raise it.")
        return resp

    def list_repos(self, username: str) -> list[dict]:
        if self.authenticated:
            # Authenticated: includes your private repos.
            url = f"{API}/user/repos"
            params = {"affiliation": "owner", "per_page": 100, "sort": "pushed"}
        else:
            url = f"{API}/users/{username}/repos"
            params = {"type": "owner", "per_page": 100, "sort": "pushed"}

        repos: list[dict] = []
        while url:
            resp = self._get(url, params=params)
            if resp.status_code != 200:
                raise GitHubSyncError(f"Listing repos failed: HTTP {resp.status_code} {resp.text[:200]}")
            repos.extend(resp.json())
            url = resp.links.get("next", {}).get("url")
            params = None  # the "next" link already carries the query string
        if self.authenticated and username:
            repos = [r for r in repos if r["owner"]["login"].lower() == username.lower()]
        return repos

    def get_repo(self, full_name: str) -> dict | None:
        resp = self._get(f"{API}/repos/{full_name}")
        if resp.status_code == 404:
            return None
        if resp.status_code != 200:
            raise GitHubSyncError(f"Fetching {full_name} failed: HTTP {resp.status_code}")
        return resp.json()

    def get_readme(self, full_name: str) -> str:
        resp = self._get(
            f"{API}/repos/{full_name}/readme",
            headers={"Accept": "application/vnd.github.raw+json"},
        )
        if resp.status_code != 200:
            return ""
        return resp.text[:MAX_README_CHARS]


def _humanize(repo_name: str) -> str:
    """'risk-models' -> 'Risk Models'."""
    words = repo_name.replace("_", " ").replace("-", " ").split()
    return " ".join(w if w.isupper() else w.capitalize() for w in words) or repo_name


def _dt(value: str | None) -> datetime | None:
    return parse_datetime(value) if value else None


def _should_include(repo: dict) -> bool:
    if repo.get("fork") and not settings.GITHUB_INCLUDE_FORKS:
        return False
    excluded = {name.lower() for name in settings.GITHUB_EXCLUDE_REPOS}
    return repo["name"].lower() not in excluded and repo["full_name"].lower() not in excluded


def upsert_repo(client: GitHubClient, repo: dict, result: SyncResult) -> Project:
    """Create or update the Project for one GitHub repo payload."""
    project = Project.objects.filter(github_id=repo["id"]).first()
    is_new = project is None
    pushed_at = _dt(repo.get("pushed_at"))

    if is_new:
        # Adopt a hand-made placeholder with the same name (e.g. from seed_portfolio).
        project = Project.objects.filter(
            github_id__isnull=True, source=Project.Source.MANUAL, title__iexact=_humanize(repo["name"])
        ).first()
    if project is not None and is_new:
        project.source = Project.Source.GITHUB
        project.github_id = repo["id"]
        project.description = ""  # replace placeholder text with the README
    elif is_new:
        project = Project(
            source=Project.Source.GITHUB,
            github_id=repo["id"],
            is_visible=(not repo["private"]) or settings.GITHUB_PUBLISH_PRIVATE_REPOS,
        )

    readme_stale = is_new or project.repo_pushed_at != pushed_at or not project.description

    project.repo_full_name = repo["full_name"]
    project.repo_url = repo["html_url"]
    project.language = repo.get("language") or ""
    project.topics = repo.get("topics") or []
    project.stars = repo.get("stargazers_count", 0)
    project.forks = repo.get("forks_count", 0)
    project.is_private = repo["private"]
    project.is_archived = repo.get("archived", False)
    project.repo_created_at = _dt(repo.get("created_at"))
    project.repo_pushed_at = pushed_at
    if repo.get("homepage") and not project.homepage_url:
        project.homepage_url = repo["homepage"]

    if not project.lock_content:
        project.title = _humanize(repo["name"])
        project.summary = (repo.get("description") or "")[:300]
        if readme_stale:
            project.description = client.get_readme(repo["full_name"])

    project.save()
    (result.created if is_new else result.updated).append(project.repo_full_name)
    return project


def _record(trigger: str, fn) -> SyncResult:
    entry = SyncLog.objects.create(trigger=trigger)
    try:
        result = fn()
    except Exception as exc:
        entry.ok = False
        entry.detail = str(exc)[:2000]
        entry.finished_at = timezone.now()
        entry.save()
        raise
    entry.ok = True
    entry.created, entry.updated, entry.removed = len(result.created), len(result.updated), len(result.removed)
    entry.detail = ", ".join(result.created + result.removed)[:2000]
    entry.finished_at = timezone.now()
    entry.save()
    return result


def sync_all(trigger: str = "command", client: GitHubClient | None = None) -> SyncResult:
    """Full sync: import new repos, refresh existing ones, hide deleted ones."""
    username = settings.GITHUB_USERNAME
    if not username and not settings.GITHUB_TOKEN:
        raise GitHubSyncError("Set GITHUB_USERNAME (and optionally GITHUB_TOKEN) to enable the sync.")
    client = client or GitHubClient(settings.GITHUB_TOKEN)

    def run() -> SyncResult:
        result = SyncResult()
        repos = [r for r in client.list_repos(username) if _should_include(r)]
        with transaction.atomic():
            for repo in repos:
                upsert_repo(client, repo, result)
            seen = {r["id"] for r in repos}
            gone = Project.objects.filter(source=Project.Source.GITHUB, is_visible=True).exclude(github_id__in=seen)
            for project in gone:
                project.is_visible = False
                project.save(update_fields=["is_visible", "updated_at"])
                result.removed.append(project.repo_full_name)
        log.info("GitHub sync: %s", result.as_dict())
        return result

    return _record(trigger, run)


def sync_one(full_name: str, trigger: str = "webhook", client: GitHubClient | None = None) -> SyncResult:
    """Refresh a single repo (used by webhooks)."""
    client = client or GitHubClient(settings.GITHUB_TOKEN)

    def run() -> SyncResult:
        result = SyncResult()
        repo = client.get_repo(full_name)
        if repo is None:
            hide_repo(full_name=full_name, result=result)
        elif _should_include(repo):
            upsert_repo(client, repo, result)
        return result

    return _record(trigger, run)


def hide_repo(*, github_id: int | None = None, full_name: str = "", result: SyncResult | None = None) -> None:
    qs = Project.objects.filter(source=Project.Source.GITHUB)
    qs = qs.filter(github_id=github_id) if github_id else qs.filter(repo_full_name__iexact=full_name)
    for project in qs:
        project.is_visible = False
        project.save(update_fields=["is_visible", "updated_at"])
        if result is not None:
            result.removed.append(project.repo_full_name)
