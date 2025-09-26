from rest_framework import viewsets, permissions, filters
from django.db.models import Q
from .models import Task, Tag
from .serializers import TaskReadSerializer, TaskWriteSerializer, TagSerializer
from rest_framework.decorators import api_view, permission_classes

class IsOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return getattr(obj, "owner_id", None) == getattr(request.user, "id", None)

class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all().order_by("name")
    serializer_class = TagSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name"]
    ordering_fields = ["name", "created_at"]

class TaskViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["title", "description", "tags__name"]
    ordering_fields = ["due_at", "created_at", "updated_at", "status"]

    def get_queryset(self):
        user = self.request.user
        return (Task.objects.select_related("owner")
                .prefetch_related("assignees", "tags")
                .filter(Q(owner=user) | Q(assignees=user))
                .distinct())

    def get_serializer_class(self):
        return TaskReadSerializer if self.action in ("list", "retrieve") else TaskWriteSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def perform_update(self, serializer):
        serializer.save(owner=self.get_object().owner)

