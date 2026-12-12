from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import path

from . import github_sync
from .models import ContactMessage, Education, Experience, Profile, Project, Skill, SyncLog


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ["name", "headline", "updated_at"]

    def has_add_permission(self, request):
        return not Profile.objects.exists()


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["title", "source", "status", "language", "stars", "is_visible", "is_featured", "is_private", "repo_pushed_at"]
    list_editable = ["is_visible", "is_featured"]
    list_filter = ["source", "is_visible", "is_featured", "is_private", "language"]
    search_fields = ["title", "summary", "repo_full_name"]
    prepopulated_fields = {"slug": ["title"]}
    readonly_fields = [
        "github_id", "repo_full_name", "stars", "forks", "is_private", "is_archived",
        "repo_created_at", "repo_pushed_at", "created_at", "updated_at",
    ]
    fieldsets = [
        (None, {"fields": ["title", "slug", "role", "period", "status", "summary", "description", "image_url", "homepage_url"]}),
        ("Display", {"fields": ["is_visible", "is_featured", "order", "lock_content"]}),
        ("Tags", {"fields": ["language", "topics"]}),
        ("GitHub", {"classes": ["collapse"], "fields": [
            "source", "repo_url", "github_id", "repo_full_name", "stars", "forks",
            "is_private", "is_archived", "repo_created_at", "repo_pushed_at",
        ]}),
        ("Timestamps", {"classes": ["collapse"], "fields": ["created_at", "updated_at"]}),
    ]
    change_list_template = "admin/core/project/change_list.html"

    def get_urls(self):
        custom = [path("sync-github/", self.admin_site.admin_view(self.sync_github), name="core_project_sync")]
        return custom + super().get_urls()

    def sync_github(self, request):
        try:
            result = github_sync.sync_all(trigger="admin")
        except github_sync.GitHubSyncError as exc:
            self.message_user(request, f"Sync failed: {exc}", level=messages.ERROR)
        else:
            self.message_user(
                request,
                f"Sync complete: {len(result.created)} new, {len(result.updated)} updated, "
                f"{len(result.removed)} hidden.",
            )
        return redirect("admin:core_project_changelist")


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ["role", "organization", "start_date", "end_date", "order"]
    list_editable = ["order"]


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ["qualification", "institution", "end_date", "order"]
    list_editable = ["order"]


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "level", "order"]
    list_editable = ["category", "level", "order"]
    list_filter = ["category"]


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "created_at", "is_read"]
    list_editable = ["is_read"]
    readonly_fields = ["name", "email", "message", "created_at"]

    def has_add_permission(self, request):
        return False


@admin.register(SyncLog)
class SyncLogAdmin(admin.ModelAdmin):
    list_display = ["started_at", "trigger", "ok", "created", "updated", "removed"]
    list_filter = ["trigger", "ok"]
    readonly_fields = [f.name for f in SyncLog._meta.fields]

    def has_add_permission(self, request):
        return False
