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
    path("friends/", views.friends, name="friends"),
    path("friends/requests/<int:request_id>/<str:response>/", views.respond_friend_request, name="respond_friend_request"),
    path("messages/", views.inbox, name="inbox"),
    path("messages/<int:user_id>/", views.conversation, name="conversation"),
    path("profile/", views.profile, name="profile"),
    path("attachments/<str:message_type>/<int:message_id>/", views.attachment_download, name="attachment_download"),
]
