from datetime import date
from django.contrib import messages
from django.contrib.auth import login, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from .models import (
    CalendarEvent, DirectMessage, Flashcard, FriendRequest, RoomMembership,
    RoomMessage, StudyNotification, StudyProfile, StudyRoom, StudySession, StudyTask,
)

User = get_user_model()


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
        "friend_count": FriendRequest.objects.filter(
            Q(from_user=request.user) | Q(to_user=request.user), status="accepted"
        ).count(),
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
                user=request.user, title=title[:160],
                subject=request.POST.get("subject", "").strip()[:80],
                due_date=request.POST.get("due_date") or None,
                priority=request.POST.get("priority", "medium"),
            )
            return redirect("tasks")
        messages.error(request, "Enter a task title.")
    return render(request, "core/tasks.html", {"tasks": StudyTask.objects.filter(user=request.user)})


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
    return render(request, "core/timer.html", {"active_session": active_session, "recent_sessions": recent_sessions})


@login_required
@require_POST
def stop_timer(request):
    active_session = get_object_or_404(StudySession, user=request.user, ended_at__isnull=True)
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
                user=request.user, title=title[:160], event_date=event_date,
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
                user=request.user, subject=request.POST.get("subject", "").strip()[:80],
                question=question, answer=answer,
            )
            return redirect("flashcards")
        messages.error(request, "Both the question and answer are required.")
    return render(request, "core/flashcards.html", {"cards": Flashcard.objects.filter(user=request.user)})


@login_required
def notifications(request):
    if request.method == "POST":
        StudyNotification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return redirect("notifications")
    return render(request, "core/notifications.html", {"notifications": StudyNotification.objects.filter(user=request.user)})


@login_required
def analytics(request):
    sessions = StudySession.objects.filter(user=request.user, ended_at__isnull=False)
    total_minutes = sum(session.duration_minutes for session in sessions)
    return render(request, "core/analytics.html", {
        "session_count": sessions.count(), "total_minutes": total_minutes,
        "completed_tasks": StudyTask.objects.filter(user=request.user, is_completed=True).count(),
        "pending_tasks": StudyTask.objects.filter(user=request.user, is_completed=False).count(),
    })


def are_friends(user_a, user_b):
    return FriendRequest.objects.filter(
        Q(from_user=user_a, to_user=user_b) | Q(from_user=user_b, to_user=user_a),
        status="accepted",
    ).exists()


@login_required
def friends(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        target = User.objects.filter(username__iexact=username).first()
        if not username or not target:
            messages.error(request, "We couldn't find that username.")
        elif target == request.user:
            messages.error(request, "You cannot send a friend request to yourself.")
        elif are_friends(request.user, target):
            messages.info(request, "You are already friends.")
        elif FriendRequest.objects.filter(
            Q(from_user=request.user, to_user=target) | Q(from_user=target, to_user=request.user),
            status="pending",
        ).exists():
            messages.info(request, "A friend request is already waiting.")
        else:
            previous = FriendRequest.objects.filter(from_user=request.user, to_user=target).first()
            if previous:
                previous.status = "pending"
                previous.save(update_fields=["status", "updated_at"])
            else:
                FriendRequest.objects.create(from_user=request.user, to_user=target)
            StudyNotification.objects.create(user=target, message=f"{request.user.username} sent you a friend request.")
            messages.success(request, "Friend request sent.")
        return redirect("friends")

    accepted = FriendRequest.objects.filter(
        Q(from_user=request.user) | Q(to_user=request.user), status="accepted"
    ).select_related("from_user", "to_user")
    friend_users = [item.to_user if item.from_user_id == request.user.id else item.from_user for item in accepted]
    incoming = FriendRequest.objects.filter(to_user=request.user, status="pending").select_related("from_user")
    outgoing = FriendRequest.objects.filter(from_user=request.user, status="pending").select_related("to_user")
    return render(request, "core/friends.html", {
        "friend_users": friend_users, "incoming_requests": incoming, "outgoing_requests": outgoing,
    })


@login_required
@require_POST
def respond_friend_request(request, request_id, response):
    friend_request = get_object_or_404(FriendRequest, pk=request_id, to_user=request.user, status="pending")
    if response == "accept":
        friend_request.status = "accepted"
        friend_request.save(update_fields=["status", "updated_at"])
        StudyNotification.objects.create(
            user=friend_request.from_user,
            message=f"{request.user.username} accepted your friend request.",
        )
        messages.success(request, "Friend request accepted.")
    elif response == "reject":
        friend_request.status = "rejected"
        friend_request.save(update_fields=["status", "updated_at"])
        messages.info(request, "Friend request declined.")
    return redirect("friends")


@login_required
def inbox(request):
    message_users = {}
    own_messages = DirectMessage.objects.filter(Q(sender=request.user) | Q(recipient=request.user)).select_related("sender", "recipient")
    for item in own_messages:
        other = item.recipient if item.sender_id == request.user.id else item.sender
        message_users[other.pk] = other
    return render(request, "core/messages.html", {"conversation_users": list(message_users.values())})


@login_required
def conversation(request, user_id):
    other_user = get_object_or_404(User, pk=user_id)
    if not are_friends(request.user, other_user):
        messages.error(request, "Private messages are available only between accepted friends.")
        return redirect("friends")
    thread = DirectMessage.objects.filter(
        (Q(sender=request.user, recipient=other_user) | Q(sender=other_user, recipient=request.user))
    ).select_related("sender", "recipient")
    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if body:
            DirectMessage.objects.create(sender=request.user, recipient=other_user, body=body[:5000])
            StudyNotification.objects.create(user=other_user, message=f"New private message from {request.user.username}.")
        return redirect("conversation", user_id=other_user.pk)
    thread.filter(sender=other_user, recipient=request.user, is_read=False).update(is_read=True)
    return render(request, "core/conversation.html", {"other_user": other_user, "thread": thread})


@login_required
def profile(request):
    profile_obj, _ = StudyProfile.objects.get_or_create(
        user=request.user,
        defaults={"username": slugify(request.user.username)[:30] or f"user-{request.user.pk}",
                  "display_name": request.user.username},
    )
    if request.method == "POST":
        display_name = request.POST.get("display_name", "").strip()
        avatar = request.POST.get("avatar_emoji", "").strip()
        status = request.POST.get("status", "").strip()
        if not display_name:
            messages.error(request, "Display name cannot be empty.")
        elif not avatar or len(avatar) > 12:
            messages.error(request, "Please enter a short avatar emoji.")
        else:
            profile_obj.display_name = display_name[:80]
            profile_obj.avatar_emoji = avatar
            profile_obj.status = status[:40] or "Available"
            profile_obj.save(update_fields=["display_name", "avatar_emoji", "status"])
            messages.success(request, "Your profile has been updated.")
            return redirect("profile")
    return render(request, "core/profile.html", {"profile": profile_obj})
