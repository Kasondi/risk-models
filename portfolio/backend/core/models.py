from django.db import models
from django.utils.text import slugify


class Profile(models.Model):
    """The single 'about me' record shown in the hero and contact sections."""

    name = models.CharField(max_length=120)
    headline = models.CharField(max_length=200, help_text="e.g. 'Actuarial Science student, University of Essex'")
    availability = models.CharField(
        max_length=200, blank=True, help_text="Shown as a highlight under your name, e.g. what roles you're seeking."
    )
    bio = models.TextField(blank=True, help_text="Markdown supported.")
    location = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True, help_text="Shown publicly on the site if set.")
    avatar_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    website_url = models.URLField(blank=True)
    cv_file = models.FileField(upload_to="cv/", blank=True)
    cv_url = models.URLField(blank=True, help_text="Alternative to uploading a CV file.")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        # Enforce a single profile row.
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls) -> "Profile | None":
        return cls.objects.filter(pk=1).first()


class Ordered(models.Model):
    order = models.PositiveIntegerField(default=0, help_text="Lower numbers appear first.")

    class Meta:
        abstract = True


class Experience(Ordered):
    role = models.CharField(max_length=150)
    organization = models.CharField(max_length=150)
    location = models.CharField(max_length=120, blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True, help_text="Leave empty if current.")
    description = models.TextField(blank=True, help_text="Markdown supported.")

    class Meta:
        ordering = ["order", "-start_date"]
        verbose_name_plural = "experience"

    def __str__(self) -> str:
        return f"{self.role} @ {self.organization}"


class Education(Ordered):
    institution = models.CharField(max_length=150, blank=True)
    qualification = models.CharField(max_length=150)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["order", "-end_date"]
        verbose_name_plural = "education"

    def __str__(self) -> str:
        return f"{self.qualification}, {self.institution}"


class Skill(Ordered):
    name = models.CharField(max_length=80, unique=True)
    category = models.CharField(max_length=80, default="General", help_text="e.g. Languages, Actuarial, Tools")
    level = models.PositiveSmallIntegerField(
        default=0,
        choices=[(0, "Not shown")] + [(i, str(i)) for i in range(1, 6)],
        help_text="1 (learning) – 5 (expert). 'Not shown' lists the skill without a rating bar.",
    )

    class Meta:
        ordering = ["order", "name"]  # categories appear in the order of their first skill

    def __str__(self) -> str:
        return self.name


class Project(Ordered):
    class Source(models.TextChoices):
        MANUAL = "manual", "Added manually"
        GITHUB = "github", "Synced from GitHub"

    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        IN_PROGRESS = "in_progress", "In progress"
        PLANNED = "planned", "Planned"

    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True)
    summary = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True, help_text="Markdown. For GitHub projects this defaults to the README.")
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.MANUAL)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.COMPLETED)
    period = models.CharField(max_length=60, blank=True, help_text="Shown on the card, e.g. 'Feb – Oct 2024'.")
    role = models.CharField(max_length=100, blank=True, help_text="Your role, e.g. 'Project Lead'.")

    # GitHub metadata (filled by the sync).
    github_id = models.BigIntegerField(null=True, blank=True, unique=True)
    repo_full_name = models.CharField(max_length=200, blank=True)
    repo_url = models.URLField(blank=True)
    homepage_url = models.URLField(blank=True, help_text="Live demo / docs link.")
    language = models.CharField(max_length=60, blank=True)
    topics = models.JSONField(default=list, blank=True)
    stars = models.PositiveIntegerField(default=0)
    forks = models.PositiveIntegerField(default=0)
    is_private = models.BooleanField(default=False)
    is_archived = models.BooleanField(default=False)
    repo_created_at = models.DateTimeField(null=True, blank=True)
    repo_pushed_at = models.DateTimeField(null=True, blank=True)

    image_url = models.URLField(blank=True, help_text="Optional cover image.")
    is_visible = models.BooleanField(default=True, help_text="Show on the public site.")
    is_featured = models.BooleanField(default=False, help_text="Pin to the home page.")
    lock_content = models.BooleanField(
        default=False,
        help_text="Keep your edited title/summary/description; the GitHub sync will only refresh stats.",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "order", "-repo_pushed_at", "-created_at"]

    def __str__(self) -> str:
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug(self.title)
        super().save(*args, **kwargs)

    def _unique_slug(self, text: str) -> str:
        base = slugify(text)[:150] or "project"
        slug, n = base, 2
        while Project.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            slug, n = f"{base}-{n}", n + 1
        return slug


class ContactMessage(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    message = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} <{self.email}>"


class SyncLog(models.Model):
    """Audit trail of every GitHub sync, visible in the admin."""

    trigger = models.CharField(max_length=30)  # command / api / webhook / admin
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    ok = models.BooleanField(default=False)
    created = models.PositiveIntegerField(default=0)
    updated = models.PositiveIntegerField(default=0)
    removed = models.PositiveIntegerField(default=0)
    detail = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"{self.trigger} sync @ {self.started_at:%Y-%m-%d %H:%M}"
