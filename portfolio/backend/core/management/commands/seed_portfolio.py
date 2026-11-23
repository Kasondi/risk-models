from datetime import date

from django.core.management.base import BaseCommand

from core.models import Education, Experience, Profile, Project, Skill


class Command(BaseCommand):
    help = "Create placeholder CV content (only fills empty tables). Edit everything in /admin afterwards."

    def handle(self, *args, **options):
        if not Profile.load():
            Profile.objects.create(
                name="Your Name",
                headline="Actuarial Analyst · Risk Modeller · Developer",
                bio=(
                    "I build quantitative models that help companies understand and reduce their risk. "
                    "Edit this text in the admin panel."
                ),
                location="Your City",
                github_url="https://github.com/Kasondi",
            )
        if not Skill.objects.exists():
            for i, (name, cat, lvl) in enumerate([
                ("Python", "Languages", 4), ("SQL", "Languages", 4), ("R", "Languages", 3),
                ("Risk modelling", "Actuarial", 4), ("Monte Carlo simulation", "Actuarial", 4),
                ("Statistics", "Actuarial", 4), ("Django", "Tools", 3), ("React", "Tools", 3),
                ("Git & GitHub", "Tools", 4),
            ]):
                Skill.objects.create(name=name, category=cat, level=lvl, order=i)
        if not Experience.objects.exists():
            Experience.objects.create(
                role="Your role", organization="Company name", start_date=date(2024, 1, 1),
                description="- What you did\n- What impact it had",
            )
        if not Education.objects.exists():
            Education.objects.create(
                institution="University name", qualification="BSc Actuarial Science",
                start_date=date(2020, 1, 1), end_date=date(2023, 12, 1),
            )
        if not Project.objects.exists():
            Project.objects.create(
                title="Risk Models",
                summary="Actuarial risk model: assess company risk and test counter-measures.",
                description=(
                    "## Overview\nAn actuarial model that quantifies a company's risk exposure and "
                    "lets you test how counter-measures change the outcome.\n\n"
                    "_This placeholder is replaced automatically once the GitHub sync runs._"
                ),
                language="Python", topics=["actuarial", "risk", "simulation"], is_featured=True,
            )
        self.stdout.write(self.style.SUCCESS("Seeded placeholder content. Edit it at /admin."))
