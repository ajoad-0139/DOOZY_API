"""API views for managing tasks."""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from core.responses import success_response

from tasks.serializers import (
    TaskCreateInputSerializer,
    TaskListQuerySerializer,
    TaskOutputSerializer,
    TaskUpdateInputSerializer,
)
from tasks.services import TaskService


class TaskList(APIView):
    """List the user's tasks and create new ones."""

    permission_classes = [IsAuthenticated]
    service = TaskService
    list_query_serializer = TaskListQuerySerializer
    output_serializer = TaskOutputSerializer
    create_input_serializer = TaskCreateInputSerializer

    def get(self, request):
        """List tasks, optionally filtered by status, priority or title.

        Args:
            request: HTTP request with optional ``status``, ``priority``
                and ``search`` query parameters.

        Returns:
            Response: 200 with a list of tasks in ``taskType`` format.
        """

        query = self.list_query_serializer(data=request.query_params)
        query.is_valid(raise_exception=True)

        tasks = self.service.list(user=request.user, **query.validated_data)
        
        return success_response(self.output_serializer(tasks, many=True).data, message="Tasks retrived")

    def post(self, request):
        """Create a new task.

        Args:
            request: HTTP request whose body contains ``title``, ``startDate``,
                ``endDate`` and optionally ``description``, ``priority``
                and ``status``.

        Returns:
            Response: 201 with the created task.
        """

        serializer = self.create_input_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        task = self.service.create(user=request.user, **serializer.validated_data)
        return success_response(self.output_serializer(task).data, status_code=status.HTTP_201_CREATED, message="Task Created")


class TaskDetails(APIView):
    """Retrieve, update or delete a single task."""

    permission_classes = [IsAuthenticated]
    service = TaskService
    output_serializer = TaskOutputSerializer
    update_input_serializer = TaskUpdateInputSerializer

    def get(self, request, task_id):
        """Retrieve a task.

        Args:
            request: HTTP request.
            task_id: ID of the task to retrieve.

        Returns:
            Response: 200 with the task.
        """

        task = self.service.get(user=request.user, task_id=task_id)
        return success_response(self.output_serializer(task).data, message="Task retreived")

    def patch(self, request, task_id):
        """Partially update a task.

        Args:
            request: HTTP request containing the fields to change.
            task_id: ID of the task to update.

        Returns:
            Response: 200 with the updated task.
        """

        task = self.service.get(user=request.user, task_id=task_id)

        serializer = self.update_input_serializer(instance=task, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        task = self.service.update(
            user=request.user, task_id=task_id, **serializer.validated_data
        )
        return success_response(self.output_serializer(task).data, message="Task updated")

    def delete(self, request, task_id):
        """Delete a task.

        Args:
            request: HTTP request.
            task_id: ID of the task to delete.

        Returns:
            Response: 204 with no content.
        """

        self.service.delete(user=request.user, task_id=task_id)
        return success_response(status_code=status.HTTP_204_NO_CONTENT, message="Task deleted")