from django.contrib import admin
from .models import (
    CalendarEvent, DirectMessage, Flashcard, FriendRequest, RoomMembership,
    RoomMessage, StudyNotification, StudyProfile, StudyRoom, StudySession, StudyTask,
)

admin.site.register([
    StudyProfile, StudyRoom, RoomMembership, RoomMessage, StudyTask,
    StudySession, CalendarEvent, Flashcard, StudyNotification, FriendRequest,
    DirectMessage,
])
