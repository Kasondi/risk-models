from django.core.management.base import BaseCommand, CommandError

from core.github_sync import GitHubSyncError, sync_all, sync_one


class Command(BaseCommand):
    help = "Import/refresh projects from your GitHub repositories. Run this on a schedule."

    def add_arguments(self, parser):
        parser.add_argument("--repo", help="Only refresh one repo, e.g. Kasondi/risk-models")

    def handle(self, *args, repo=None, **options):
        try:
            result = sync_one(repo, trigger="command") if repo else sync_all(trigger="command")
        except GitHubSyncError as exc:
            raise CommandError(str(exc)) from exc
        for label, items in result.as_dict().items():
            self.stdout.write(f"{label}: {len(items)} {', '.join(items)}".rstrip())
        self.stdout.write(self.style.SUCCESS("GitHub sync finished."))
