"""Serializers for validating task input and shaping task output."""

from rest_framework import serializers
from tasks.models import Task, TaskCategory, TaskPriority, TaskStatus

class _TaskDateValidationMixin:
    """Provide shared cross-field validation for task dates."""

    def validate(self, attrs):
        """Ensure the end date is not earlier than the start date.

        On partial updates, any date missing from the request falls back to
        the value stored on the existing instance.

        Args:
            attrs: Validated field values (keyed by model field name).

        Returns:
            dict: The unchanged validated values.

        Raises:
            serializers.ValidationError: If ``end_date`` is before ``start_date``.
        """

        instance = getattr(self, "instance", None)
        start = attrs.get("start_date", getattr(instance, "start_date", None))
        end = attrs.get("end_date", getattr(instance, "end_date", None))

        if start and end and end < start:
            raise serializers.ValidationError(
                {"endDate": "End date must be on or after the start date."}
            )
        return attrs


class TaskCreateInputSerializer(_TaskDateValidationMixin, serializers.ModelSerializer):
    """
    Validate and deserialize input data for creating a task.

    Accepts camelCase ``startDate`` and ``endDate`` keys.
    """

    startDate = serializers.DateTimeField(source="start_date")
    endDate = serializers.DateTimeField(source="end_date")

    class Meta:
        """Configure the Task model and accepted input fields."""

        model = Task
        fields = ["title", "description", "priority", "status", "category", "startDate", "endDate"]

    def validate_title(self, value):
        """Strip whitespace from the title and require two characters.

        Args:
            value: Task title provided in the request.

        Returns:
            str: Cleaned task title.

        Raises:
            serializers.ValidationError: If the title has fewer than
                two characters.
        """

        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Title must be at least 2 characters.")
        return value


class TaskUpdateInputSerializer(TaskCreateInputSerializer):
    """
    Validate and deserialize input data for partially updating a task.

    Must be instantiated with ``instance=task`` and ``partial=True`` so that
    date validation can use stored values for omitted fields.
    """


class TaskListQuerySerializer(serializers.Serializer):
    """
    Validate query parameters used to filter and search tasks.

    Supports filtering by status and priority, and searching by title.
    """

    status = serializers.ChoiceField(choices=TaskStatus.choices, required=False)
    priority = serializers.ChoiceField(choices=TaskPriority.choices, required=False)
    category = serializers.ChoiceField(choices=TaskCategory.choices, required=False)
    search = serializers.CharField(required=False)


class TaskOutputSerializer(serializers.ModelSerializer):
    """
    Serialize task data for API responses.

    Produces the shape expected by the frontend ``taskType``:
    ``id, title, description, priority, status, startDate, endDate``.
    """

    id = serializers.CharField(read_only=True)
    startDate = serializers.DateTimeField(source="start_date", read_only=True)
    endDate = serializers.DateTimeField(source="end_date", read_only=True)

    class Meta:
        """Configure the Task model and read-only output fields."""

        model = Task
        fields = ["id", "title", "description", "priority", "category", "status", "startDate", "endDate"]
        read_only_fields = fields