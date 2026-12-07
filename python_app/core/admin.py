from django.contrib import admin
from .models import (
    CalendarEvent, DirectMessage, Exam, Flashcard, FriendRequest, RoomMembership,
    RoomMessage, StudyNote, StudyNotification, StudyProfile, StudyRoom, StudySession, StudyTask, SyllabusTopic,
)

admin.site.register([
    StudyProfile, StudyRoom, RoomMembership, RoomMessage, StudyTask,
    StudySession, CalendarEvent, Flashcard, StudyNotification, FriendRequest,
    DirectMessage, Exam, SyllabusTopic, StudyNote,
])
