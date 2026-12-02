from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("signup/", views.signup, name="signup"),
    path("rooms/", views.rooms, name="rooms"),
    path("rooms/<int:room_id>/", views.room_detail, name="room_detail"),
    path("tasks/", views.tasks, name="tasks"),
    path("tasks/<int:task_id>/toggle/", views.toggle_task, name="toggle_task"),
    path("timer/", views.timer, name="timer"),
    path("timer/stop/", views.stop_timer, name="stop_timer"),
    path("calendar/", views.calendar, name="calendar"),
    path("flashcards/", views.flashcards, name="flashcards"),
    path("notifications/", views.notifications, name="notifications"),
    path("analytics/", views.analytics, name="analytics"),
]
