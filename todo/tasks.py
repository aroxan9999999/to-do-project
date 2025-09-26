# todo/tasks.py
from celery import shared_task
from django.utils import timezone
import sys

from .models import Task


@shared_task(name="todo.notify_due_tasks")
def send_due_notifications():
    """
    Простой режим:
      - due_at <= now  -> DONE
      - due_at >  now  -> IN_PROGRESS
      - без due_at     -> оставляем как есть (TODO)
    Печатаем в stdout, что поменяли.
    """
    now = timezone.now()

    moved_done = 0
    moved_in_progress = 0

    # 1) Просроченные -> DONE
    overdue = (Task.objects.select_related("owner").prefetch_related("tags").filter(due_at__isnull=False, due_at__lte=now).exclude(status=Task.Status.DONE).order_by("id"))
    for t in overdue:
        sys.stdout.write(f"[NOTIFY] #{t.id} '{t.title}' due {t.due_at} -> DONE\n")
        t.status = Task.Status.DONE
        t.save(update_fields=["status", "updated_at"])
        moved_done += 1

    # 2) Будущие дедлайны -> IN_PROGRESS
    upcoming = (Task.objects.select_related("owner").prefetch_related("tags").filter(due_at__isnull=False, due_at__gt=now).exclude(status=Task.Status.IN_PROGRESS).order_by("id"))
    for t in upcoming:
        sys.stdout.write(f"[NOTIFY] #{t.id} '{t.title}' due {t.due_at} -> IN_PROGRESS\n")
        t.status = Task.Status.IN_PROGRESS
        t.save(update_fields=["status", "updated_at"])
        moved_in_progress += 1

    sys.stdout.flush()
    return {"moved_to_done": moved_done, "moved_to_in_progress": moved_in_progress}
