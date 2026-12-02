from datetime import date
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from .models import (
    CalendarEvent, Flashcard, RoomMembership, RoomMessage, StudyNotification,
    StudyProfile, StudyRoom, StudySession, StudyTask,
)


def home(request):
    return redirect("dashboard" if request.user.is_authenticated else "login")


@login_required
def dashboard(request):
    active_session = StudySession.objects.filter(user=request.user, ended_at__isnull=True).first()
    return render(request, "core/dashboard.html", {
        "rooms": request.user.study_rooms.all()[:6],
        "room_count": request.user.study_rooms.count(),
        "pending_tasks": StudyTask.objects.filter(user=request.user, is_completed=False).count(),
        "unread_notifications": StudyNotification.objects.filter(user=request.user, is_read=False).count(),
        "active_session": active_session,
    })


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        base = slugify(user.username)[:25] or f"user-{user.pk}"
        username = base
        suffix = 1
        while StudyProfile.objects.filter(username=username).exists():
            username = f"{base}-{suffix}"
            suffix += 1
        StudyProfile.objects.create(user=user, username=username, display_name=user.username)
        login(request, user)
        return redirect("dashboard")
    return render(request, "registration/signup.html", {"form": form})


@login_required
def rooms(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        subject = request.POST.get("subject", "").strip()
        if name:
            room = StudyRoom.objects.create(name=name[:100], subject=subject[:80], created_by=request.user)
            RoomMembership.objects.create(room=room, user=request.user)
            return redirect("room_detail", room_id=room.pk)
        messages.error(request, "Please enter a room name.")
    return render(request, "core/rooms.html", {"rooms": StudyRoom.objects.all()})


@login_required
def room_detail(request, room_id):
    room = get_object_or_404(StudyRoom, pk=room_id)
    RoomMembership.objects.get_or_create(room=room, user=request.user)
    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if body:
            RoomMessage.objects.create(room=room, sender=request.user, body=body)
            return redirect("room_detail", room_id=room.pk)
    return render(request, "core/room_detail.html", {
        "room": room,
        "messages_list": room.messages.select_related("sender").all(),
    })


@login_required
def tasks(request):
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        if title:
            StudyTask.objects.create(
                user=request.user,
                title=title[:160],
                subject=request.POST.get("subject", "").strip()[:80],
                due_date=request.POST.get("due_date") or None,
                priority=request.POST.get("priority", "medium"),
            )
            return redirect("tasks")
        messages.error(request, "Enter a task title.")
    return render(request, "core/tasks.html", {
        "tasks": StudyTask.objects.filter(user=request.user),
    })


@login_required
@require_POST
def toggle_task(request, task_id):
    task = get_object_or_404(StudyTask, pk=task_id, user=request.user)
    task.is_completed = not task.is_completed
    task.save(update_fields=["is_completed"])
    return redirect("tasks")


@login_required
def timer(request):
    active_session = StudySession.objects.filter(user=request.user, ended_at__isnull=True).first()
    recent_sessions = StudySession.objects.filter(user=request.user, ended_at__isnull=False)[:10]
    if request.method == "POST" and not active_session:
        subject = request.POST.get("subject", "").strip()[:80]
        StudySession.objects.create(user=request.user, subject=subject, started_at=timezone.now())
        return redirect("timer")
    return render(request, "core/timer.html", {
        "active_session": active_session,
        "recent_sessions": recent_sessions,
    })


@login_required
@require_POST
def stop_timer(request):
    active_session = get_object_or_404(
        StudySession, user=request.user, ended_at__isnull=True
    )
    active_session.ended_at = timezone.now()
    active_session.save(update_fields=["ended_at"])
    return redirect("timer")


@login_required
def calendar(request):
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        event_date = parse_date(request.POST.get("event_date", "").strip())
        if title and event_date:
            CalendarEvent.objects.create(
                user=request.user,
                title=title[:160],
                event_date=event_date,
                details=request.POST.get("details", "").strip(),
            )
            return redirect("calendar")
        messages.error(request, "Enter a valid event title and date.")
    return render(request, "core/calendar.html", {
        "events": CalendarEvent.objects.filter(user=request.user, event_date__gte=date.today()),
    })


@login_required
def flashcards(request):
    if request.method == "POST":
        question = request.POST.get("question", "").strip()
        answer = request.POST.get("answer", "").strip()
        if question and answer:
            Flashcard.objects.create(
                user=request.user,
                subject=request.POST.get("subject", "").strip()[:80],
                question=question,
                answer=answer,
            )
            return redirect("flashcards")
        messages.error(request, "Both the question and answer are required.")
    return render(request, "core/flashcards.html", {
        "cards": Flashcard.objects.filter(user=request.user),
    })


@login_required
def notifications(request):
    if request.method == "POST":
        StudyNotification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return redirect("notifications")
    return render(request, "core/notifications.html", {
        "notifications": StudyNotification.objects.filter(user=request.user),
    })


@login_required
def analytics(request):
    sessions = StudySession.objects.filter(user=request.user, ended_at__isnull=False)
    total_minutes = sum(session.duration_minutes for session in sessions)
    completed_tasks = StudyTask.objects.filter(user=request.user, is_completed=True).count()
    pending_tasks = StudyTask.objects.filter(user=request.user, is_completed=False).count()
    return render(request, "core/analytics.html", {
        "session_count": sessions.count(),
        "total_minutes": total_minutes,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
    })
