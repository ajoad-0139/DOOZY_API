import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class TaskStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    COMPLETED = "completed", "Completed"


class TaskPriority(models.TextChoices):
    HIGH = "high", "High"
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"

class TaskCategory(models.TextChoices):
    PERSONAL = "personal", "Personal"
    HOBBY = "hobby", "Hobby"
    WORK = "work", "Work"


class Task(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, max_length=1000)
    status = models.CharField(max_length=25, choices=TaskStatus.choices, default=TaskStatus.PENDING)
    priority = models.CharField(max_length=20, choices=TaskPriority.choices, default=TaskPriority.HIGH)
    category = models.CharField(max_length=20, choices=TaskCategory.choices, default=TaskCategory.PERSONAL)
    start_date = models.DateTimeField(help_text="When the task begins.")
    end_date = models.DateTimeField(help_text="When the task is due. Must not be before the start date.")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tasks",
    )

    class Meta:
        """Define the default ordering, indexes and constraints for tasks."""

        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "priority"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F("start_date")),
                name="task_end_date_gte_start_date",
                violation_error_message="End date must be on or after the start date.",
            ),
        ]

    def clean(self):
        """Validate that the end date is not earlier than the start date.

        Called automatically by ``full_clean()``, ModelForms and the Django admin.

        Raises:
            ValidationError: If ``end_date`` is before ``start_date``.
        """

        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError(
                {"end_date": "End date must be on or after the start date."}
            )

    def __str__(self):
        return self.title