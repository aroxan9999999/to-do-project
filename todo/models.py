from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from .ids import next_id

User = get_user_model()

class BaseIDModel(models.Model):
    id = models.BigIntegerField(primary_key=True, editable=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True
    def save(self, *args, **kwargs):
        if not self.id:
            self.id = next_id()
        return super().save(*args, **kwargs)

class Tag(BaseIDModel):
    name = models.CharField(max_length=64, unique=True)
    def __str__(self): return self.name

class Task(BaseIDModel):
    class Status(models.TextChoices):
        TODO = "todo", "To Do"
        IN_PROGRESS = "in_progress", "In Progress"
        DONE = "done", "Done"

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tasks")
    assignees = models.ManyToManyField(User, blank=True, related_name="assigned_tasks")  # ← ДОБАВИЛИ
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.TODO)
    due_at = models.DateTimeField(null=True, blank=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name="tasks")

    def __str__(self):
        return self.title
