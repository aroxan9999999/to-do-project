from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Task, Tag

User = get_user_model()


class UserBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username")


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name"]


class TaskReadSerializer(serializers.ModelSerializer):
    owner = serializers.PrimaryKeyRelatedField(read_only=True)
    owner_username = serializers.CharField(source="owner.username", read_only=True)
    assignees = UserBriefSerializer(many=True, read_only=True)
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = Task
        fields = [
            "id", "owner", "owner_username", "assignees",
            "title", "description", "status", "due_at",
            "tags", "created_at", "updated_at",
        ]


class TaskWriteSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(read_only=True)

    assignees = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), many=True, required=False
    )
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(), many=True, required=False
    )

    class Meta:
        model = Task
        fields = ["id", "assignees", "title", "description", "status", "due_at", "tags"]
        read_only_fields = ("owner",)
