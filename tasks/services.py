"""Provide business logic for managing tasks."""

from django.core.exceptions import ValidationError as DjangoValidationError

from core.exceptions import TaskNotFound
from tasks.models import Task
from datetime import timedelta
from django.utils import timezone
from tasks.models import TaskStatus


class TaskService:
    """Provide business logic for managing tasks."""

    @classmethod
    def list(cls, *, user, status=None, priority=None, category=None, search=None, start_date=None, end_date=None, sort_by="latest", today=False, missed=False):
        """Retrieve the user's tasks with optional filters.

        Args:
            user: User whose tasks should be retrieved.
            status: Optional status to filter by.
            priority: Optional priority to filter by.
            search: Optional term to match against task titles.

        Returns:
            QuerySet: Filtered tasks ordered by creation date (newest first).
        """

        tasks = Task.objects.filter(created_by=user)

        if status:
            tasks = tasks.filter(status=status)
        if priority:
            tasks = tasks.filter(priority=priority)
        if category:
            tasks = tasks.filter(category=category)
        if search:
            tasks = tasks.filter(title__icontains=search)

        if start_date:
            tasks = tasks.filter(end_date__gte=start_date)
        if end_date:
            tasks = tasks.filter(start_date__lte=end_date)

        if today:
            day_start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            tasks = tasks.filter(start_date__lt=day_end, end_date__gt=day_start)

        if missed:
            tasks = tasks.filter(
                status=TaskStatus.PENDING,
                end_date__lt=timezone.now(),
            )

        order = "created_at" if sort_by == "oldest" else "-created_at"
        return tasks.order_by(order, "id")

    @classmethod
    def create(cls, *, user, title: str, **data) -> Task:
        """Create a new task owned by the user.

        Args:
            user: User creating the task.
            title: Title of the new task.
            **data: Additional task fields (description, priority, status,
                start_date, end_date).

        Returns:
            Task: The newly created task.
        """

        task = Task(created_by=user, title=title, **data)
        task.save()
        return task

    @classmethod
    def get(cls, *, user, task_id) -> Task:
        """Retrieve a task owned by the user.

        Args:
            user: User requesting the task.
            task_id: ID of the task to retrieve.

        Returns:
            Task: The requested task.

        Raises:
            TaskNotFound: If the task does not exist, is not owned by the
                user, or the ID is malformed.
        """

        try:
            return Task.objects.get(pk=task_id, created_by=user)
        except (Task.DoesNotExist, DjangoValidationError, ValueError):
            raise TaskNotFound()

    @classmethod
    def update(cls, *, user, task_id, **data) -> Task:
        """Partially update a task owned by the user.

        Args:
            user: User requesting the update.
            task_id: ID of the task to update.
            **data: Task fields and values to update.

        Returns:
            Task: The updated task.

        Raises:
            TaskNotFound: If the task does not exist or is not owned by the user.

        Notes:
            The slug is regenerated only when the title changes.
        """

        task = cls.get(user=user, task_id=task_id)

        for field, value in data.items():
            setattr(task, field, value)

        task.save()
        return task

    @classmethod
    def delete(cls, *, user, task_id) -> None:
        """Delete a task owned by the user.

        Args:
            user: User requesting the deletion.
            task_id: ID of the task to delete.

        Returns:
            None

        Raises:
            TaskNotFound: If the task does not exist or is not owned by the user.
        """

        cls.get(user=user, task_id=task_id).delete()