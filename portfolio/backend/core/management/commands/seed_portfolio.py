import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import Education, Experience, Profile, Project, Skill

DEFAULT_FILE = Path(settings.BASE_DIR) / "content" / "cv.json"


class Command(BaseCommand):
    help = (
        "Load CV content from content/cv.json. By default it only fills empty sections, so edits "
        "made in /admin are kept. Use --replace to overwrite them with the file's content."
    )

    def add_arguments(self, parser):
        parser.add_argument("--file", default=str(DEFAULT_FILE), help="Path to a CV JSON file.")
        parser.add_argument(
            "--replace",
            action="store_true",
            help="Replace profile, experience, education, skills and hand-added projects. "
            "Projects synced from GitHub are never touched.",
        )

    @transaction.atomic
    def handle(self, *args, file, replace, **options):
        data = json.loads(Path(file).read_text(encoding="utf-8"))
        loaded = []

        if replace or not Profile.load():
            profile = Profile.load() or Profile()
            for key, value in data.get("profile", {}).items():
                setattr(profile, key, value)
            profile.save()
            loaded.append("profile")

        for model, key in [(Experience, "experience"), (Education, "education"), (Skill, "skills")]:
            if replace:
                model.objects.all().delete()
            if not model.objects.exists():
                for i, item in enumerate(data.get(key, [])):
                    model.objects.create(order=item.pop("order", i), **item)
                loaded.append(key)

        projects = data.get("projects", [])
        if replace:
            # Remove hand-added projects that would otherwise be duplicated.
            titles = [p["title"] for p in projects]
            Project.objects.filter(source=Project.Source.MANUAL, title__in=titles).delete()
        if replace or not Project.objects.exists():
            for item in projects:
                # Skip a project the GitHub sync has already imported under the same name.
                if Project.objects.filter(title__iexact=item["title"]).exists():
                    continue
                Project.objects.create(**item)
            loaded.append("projects")

        msg = f"Loaded: {', '.join(loaded)}." if loaded else "Nothing loaded (all sections already have content)."
        self.stdout.write(self.style.SUCCESS(f"{msg} Edit anything at /admin."))
