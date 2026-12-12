import hashlib
import hmac
import json
from unittest import mock

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from core import github_sync
from core.models import Project, Skill, SyncLog


def repo(id_, name, private=False, **extra):
    data = {
        "id": id_, "name": name, "full_name": f"Kasondi/{name}", "private": private, "fork": False,
        "html_url": f"https://github.com/Kasondi/{name}", "description": f"{name} description",
        "homepage": "", "language": "Python", "topics": ["risk"], "stargazers_count": 2,
        "forks_count": 1, "archived": False, "created_at": "2026-01-01T00:00:00Z",
        "pushed_at": "2026-02-01T00:00:00Z", "owner": {"login": "Kasondi"},
    }
    data.update(extra)
    return data


class FakeClient:
    def __init__(self, repos):
        self.repos = repos
        self.readme_calls = 0

    def list_repos(self, username):
        return self.repos

    def get_repo(self, full_name):
        return next((r for r in self.repos if r["full_name"] == full_name), None)

    def get_readme(self, full_name):
        self.readme_calls += 1
        return f"# README for {full_name}"


@override_settings(GITHUB_USERNAME="Kasondi", GITHUB_PUBLISH_PRIVATE_REPOS=False, GITHUB_EXCLUDE_REPOS=[])
class SyncTests(TestCase):
    def test_new_repos_are_imported(self):
        client = FakeClient([repo(1, "risk-models"), repo(2, "secret-thing", private=True)])
        result = github_sync.sync_all(client=client)

        self.assertEqual(len(result.created), 2)
        p = Project.objects.get(github_id=1)
        self.assertEqual(p.title, "Risk Models")
        self.assertEqual(p.summary, "risk-models description")
        self.assertEqual(p.description, "# README for Kasondi/risk-models")
        self.assertTrue(p.is_visible)
        # Private repos are imported but hidden until approved.
        self.assertFalse(Project.objects.get(github_id=2).is_visible)
        self.assertTrue(SyncLog.objects.get().ok)

    def test_resync_updates_without_duplicates_and_skips_unchanged_readme(self):
        client = FakeClient([repo(1, "risk-models")])
        github_sync.sync_all(client=client)
        client.repos = [repo(1, "risk-models-v2", stargazers_count=10)]
        result = github_sync.sync_all(client=client)

        self.assertEqual(result.updated, ["Kasondi/risk-models-v2"])
        self.assertEqual(Project.objects.count(), 1)
        p = Project.objects.get()
        self.assertEqual((p.title, p.stars), ("Risk Models V2", 10))
        self.assertEqual(client.readme_calls, 1)  # pushed_at unchanged -> README not refetched

    def test_locked_content_is_preserved(self):
        client = FakeClient([repo(1, "risk-models")])
        github_sync.sync_all(client=client)
        Project.objects.update(title="My Custom Title", lock_content=True)
        client.repos = [repo(1, "risk-models", stargazers_count=99, pushed_at="2026-03-01T00:00:00Z")]
        github_sync.sync_all(client=client)
        p = Project.objects.get()
        self.assertEqual((p.title, p.stars), ("My Custom Title", 99))

    def test_deleted_repos_are_hidden_and_manual_projects_untouched(self):
        Project.objects.create(title="Manual one")
        client = FakeClient([repo(1, "a"), repo(2, "b")])
        github_sync.sync_all(client=client)
        client.repos = [repo(1, "a")]
        result = github_sync.sync_all(client=client)
        self.assertEqual(result.removed, ["Kasondi/b"])
        self.assertFalse(Project.objects.get(github_id=2).is_visible)
        self.assertTrue(Project.objects.get(title="Manual one").is_visible)

    @override_settings(GITHUB_EXCLUDE_REPOS=["Kasondi"])
    def test_forks_and_excluded_repos_skipped(self):
        client = FakeClient([repo(1, "forked", fork=True), repo(2, "Kasondi"), repo(3, "keep")])
        github_sync.sync_all(client=client)
        self.assertEqual(list(Project.objects.values_list("github_id", flat=True)), [3])


@override_settings(GITHUB_WEBHOOK_SECRET="s3cret", SYNC_API_TOKEN="tok", GITHUB_USERNAME="Kasondi")
class EndpointTests(TestCase):
    def setUp(self):
        self.api = APIClient()

    def _post_webhook(self, payload, event="push", secret="s3cret"):
        body = json.dumps(payload).encode()
        sig = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        return self.client.post(
            "/api/github/webhook/", body, content_type="application/json",
            HTTP_X_GITHUB_EVENT=event, HTTP_X_HUB_SIGNATURE_256=sig,
        )

    def test_webhook_rejects_bad_signature(self):
        self.assertEqual(self._post_webhook({"repository": {}}, secret="wrong").status_code, 401)

    def test_webhook_push_syncs_repo(self):
        fake = FakeClient([repo(7, "new-model")])
        with mock.patch.object(github_sync, "GitHubClient", return_value=fake):
            resp = self._post_webhook({"repository": {"id": 7, "full_name": "Kasondi/new-model"}})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(Project.objects.filter(github_id=7, is_visible=True).exists())

    def test_webhook_delete_hides_repo(self):
        Project.objects.create(title="X", source="github", github_id=9, repo_full_name="Kasondi/x")
        resp = self._post_webhook({"action": "deleted", "repository": {"id": 9, "full_name": "Kasondi/x"}},
                                  event="repository")
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Project.objects.get(github_id=9).is_visible)

    def test_sync_endpoint_requires_token(self):
        self.assertEqual(self.api.post("/api/sync/").status_code, 401)
        self.assertEqual(self.api.post("/api/sync/", HTTP_AUTHORIZATION="Bearer nope").status_code, 401)
        with mock.patch.object(github_sync, "GitHubClient", return_value=FakeClient([repo(1, "a")])):
            resp = self.api.post("/api/sync/", HTTP_AUTHORIZATION="Bearer tok")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["created"], ["Kasondi/a"])


class PublicApiTests(TestCase):
    def setUp(self):
        self.api = APIClient()

    def test_hidden_projects_not_listed_and_private_links_not_exposed(self):
        Project.objects.create(title="Shown", repo_url="https://github.com/x/shown")
        Project.objects.create(title="Hidden", is_visible=False)
        Project.objects.create(title="Private ok", is_private=True, repo_url="https://github.com/x/p")
        data = self.api.get("/api/projects/").json()
        titles = {p["title"]: p for p in data}
        self.assertEqual(set(titles), {"Shown", "Private ok"})
        self.assertEqual(titles["Private ok"]["repo_url"], "")
        self.assertEqual(self.api.get("/api/projects/private-ok/").json()["repo_full_name"], "")

    def test_profile_404_then_seed(self):
        self.assertEqual(self.api.get("/api/profile/").status_code, 404)
        from django.core.management import call_command
        call_command("seed_portfolio", verbosity=0)
        self.assertEqual(self.api.get("/api/profile/").status_code, 200)
        self.assertTrue(Skill.objects.exists())

    def test_contact_and_honeypot(self):
        ok = self.api.post("/api/contact/", {"name": "A", "email": "a@example.com", "message": "Hi"})
        self.assertEqual(ok.status_code, 201)
        spam = self.api.post("/api/contact/", {"name": "B", "email": "b@example.com", "message": "x", "website": "y"})
        self.assertEqual(spam.status_code, 400)


@override_settings(GITHUB_USERNAME="Kasondi", GITHUB_EXCLUDE_REPOS=[])
class AdoptPlaceholderTests(TestCase):
    def test_seeded_placeholder_is_adopted_not_duplicated(self):
        Project.objects.create(title="Risk Models", is_featured=True, description="placeholder")
        github_sync.sync_all(client=FakeClient([repo(1, "risk-models")]))
        p = Project.objects.get()
        self.assertEqual((p.github_id, p.source, p.is_featured), (1, "github", True))
        self.assertEqual(p.description, "# README for Kasondi/risk-models")


class SeedContentTests(TestCase):
    def test_loads_cv_and_keeps_admin_edits_unless_replace(self):
        from django.core.management import call_command

        call_command("seed_portfolio", verbosity=0)
        from core.models import Education, Experience, Profile

        self.assertEqual(Profile.load().name, "Catherine Kasondi")
        self.assertTrue(Experience.objects.exists() and Education.objects.exists())
        self.assertEqual(Project.objects.get(title="Excel Pension-Cost Model").status, "planned")

        Profile.objects.update(headline="Edited in admin")
        call_command("seed_portfolio", verbosity=0)
        self.assertEqual(Profile.load().headline, "Edited in admin")
        count = Project.objects.count()

        call_command("seed_portfolio", "--replace", verbosity=0)
        self.assertEqual(Profile.load().headline, "Actuarial Science student, University of Essex")
        self.assertEqual(Project.objects.count(), count)  # no duplicates
