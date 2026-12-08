from django.urls import path
from tasks.views import TaskList, TaskDetails

urlpatterns = [
    path('', TaskList.as_view(), name="task-list"),
    path('/<uuid:task_id>', TaskDetails.as_view(), name="task-details")
]