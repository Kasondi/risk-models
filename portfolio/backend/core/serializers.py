from rest_framework import serializers

from .models import ContactMessage, Education, Experience, Profile, Project, Skill


class ProfileSerializer(serializers.ModelSerializer):
    cv = serializers.SerializerMethodField()

    class Meta:
        model = Profile
        fields = [
            "name", "headline", "availability", "bio", "location", "email", "avatar_url",
            "github_url", "linkedin_url", "website_url", "cv",
        ]

    def get_cv(self, obj: Profile) -> str:
        if obj.cv_file:
            request = self.context.get("request")
            return request.build_absolute_uri(obj.cv_file.url) if request else obj.cv_file.url
        return obj.cv_url


class ExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Experience
        fields = ["id", "role", "organization", "location", "start_date", "end_date", "description"]


class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        fields = ["id", "institution", "qualification", "start_date", "end_date", "description"]


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name", "category", "level"]


class ProjectListSerializer(serializers.ModelSerializer):
    # Never expose a link to a private repo: visitors would just get a 404.
    repo_url = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            "slug", "title", "summary", "source", "status", "period", "role", "repo_url", "homepage_url", "language",
            "topics", "stars", "forks", "is_featured", "is_archived", "image_url",
            "repo_created_at", "repo_pushed_at", "created_at",
        ]

    def get_repo_url(self, obj: Project) -> str:
        return "" if obj.is_private else obj.repo_url


class ProjectDetailSerializer(ProjectListSerializer):
    repo_full_name = serializers.SerializerMethodField()

    class Meta(ProjectListSerializer.Meta):
        fields = ProjectListSerializer.Meta.fields + ["description", "repo_full_name"]

    def get_repo_full_name(self, obj: Project) -> str:
        return "" if obj.is_private else obj.repo_full_name


class ContactMessageSerializer(serializers.ModelSerializer):
    # Honeypot field: real users never see or fill it.
    website = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "message", "website"]

    def validate(self, attrs):
        if attrs.pop("website", ""):
            raise serializers.ValidationError("Spam detected.")
        return attrs
