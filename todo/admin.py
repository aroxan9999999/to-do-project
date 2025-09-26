from django.contrib import admin
from django.db.models import Count
from .models import Task, Tag


# --- MANY-TO-MANY inline (Tag <-> Task) ---
class TaskTagInline(admin.TabularInline):
    model = Task.tags.through
    extra = 0
    verbose_name = "Задача"
    verbose_name_plural = "Задачи с этим тегом"
    raw_id_fields = ("task", "tag")  # быстрый ввод по ID (можно убрать)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "tasks_count", "created_at")
    search_fields = ("name",)
    ordering = ("name",)
    inlines = [TaskTagInline]  # если не нужен inline — просто удалите эту строку

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(_tasks_count=Count("tasks", distinct=True))

    @admin.display(description="Задач", ordering="_tasks_count")
    def tasks_count(self, obj):
        return obj._tasks_count


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    # список
    list_display = ("id", "title", "owner", "status", "due_at", "tag_list")
    list_filter = ("status", "tags")
    search_fields = ("title", "description", "owner__username", "assignees__username", "tags__name")
    ordering = ("-created_at",)

    # форма редактирования — удобно выбирать m2m
    autocomplete_fields = ("owner", "assignees", "tags")
    filter_horizontal = ("assignees", "tags")  # красивый многовыбор

    # чтобы не было N+1 при выводе тегов
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("owner").prefetch_related("tags")

    @admin.display(description="Теги")
    def tag_list(self, obj: Task):
        names = [t.name for t in obj.tags.all()]
        return ", ".join(names) if names else "—"
