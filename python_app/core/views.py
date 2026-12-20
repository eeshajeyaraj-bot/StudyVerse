import mimetypes
from datetime import date
from pathlib import Path

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib import messages
from django.contrib.auth import login, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.db.models import Q, Count
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from .assistant import ask_study_assistant, AssistantUnavailable
from .models import (
    CalendarEvent, DirectMessage, Exam, Flashcard, FriendRequest, RoomMembership,
    RoomMessage, StudyNote, StudyNotification, StudyProfile, StudyRoom, StudySession, StudyTask, SyllabusTopic,
)

User = get_user_model()
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
ALLOWED_UPLOADS = {
    "image": {"png", "jpg", "jpeg", "gif", "webp"},
    "video": {"mp4", "webm", "mov"},
    "audio": {"mp3", "wav", "ogg", "m4a", "webm"},
    "file": {"pdf", "txt", "doc", "docx", "ppt", "pptx", "xls", "xlsx", "csv"},
}


def inspect_upload(upload):
    if not upload:
        return "", ""
    extension = Path(upload.name).suffix.lower().lstrip(".")
    content_type = (getattr(upload, "content_type", "") or "").lower()
    if upload.size > MAX_UPLOAD_BYTES:
        raise ValueError("Files must be 25 MB or smaller.")
    # WebM is used for both browser-recorded audio and video; use the MIME type to distinguish it.
    if extension == "webm" and content_type.startswith("audio/"):
        return "audio", Path(upload.name).name[:255]
    if extension == "webm" and content_type.startswith("video/"):
        return "video", Path(upload.name).name[:255]
    for kind, extensions in ALLOWED_UPLOADS.items():
        if extension in extensions:
            if kind in {"image", "video", "audio"} and content_type and not content_type.startswith(kind + "/"):
                raise ValueError("The file type does not match its extension.")
            return kind, Path(upload.name).name[:255]
    raise ValueError("This file type is not allowed. Try an image, video, audio file, PDF or common document.")


def ensure_study_profile(user):
    profile = StudyProfile.objects.filter(user=user).first()
    if profile:
        return profile
    base = slugify(user.username)[:25] or f"user-{user.pk}"
    candidate = base
    suffix = 1
    while StudyProfile.objects.filter(username=candidate).exists():
        candidate = f"{base}-{suffix}"
        suffix += 1
    profile, _ = StudyProfile.objects.get_or_create(
        user=user,
        defaults={"username": candidate, "display_name": user.username},
    )
    return profile


def broadcast_chat(group_name, payload):
    layer = get_channel_layer()
    async_to_sync(layer.group_send)(group_name, {"type": "chat.event", "payload": payload})


def home(request):
    return redirect("dashboard" if request.user.is_authenticated else "login")


@login_required
def dashboard(request):
    ensure_study_profile(request.user)
    today = timezone.localdate()
    active_session = StudySession.objects.filter(user=request.user, ended_at__isnull=True).first()
    today_minutes = sum(s.duration_minutes for s in StudySession.objects.filter(user=request.user, ended_at__date=today))
    profile = ensure_study_profile(request.user)
    next_exam = Exam.objects.filter(user=request.user, exam_date__gte=today).first()
    return render(request, "core/dashboard.html", {
        "rooms": request.user.study_rooms.all()[:6],
        "room_count": request.user.study_rooms.count(),
        "pending_tasks": StudyTask.objects.filter(user=request.user, is_completed=False).count(),
        "unread_notifications": StudyNotification.objects.filter(user=request.user, is_read=False).count(),
        "active_session": active_session,
        "friend_count": FriendRequest.objects.filter(Q(from_user=request.user) | Q(to_user=request.user), status="accepted").count(),
        "today_minutes": today_minutes, "daily_goal": profile.daily_goal_minutes,
        "streak_count": profile.streak_count, "grace_day_available": profile.grace_day_available,
        "goal_percent": min(100, round(today_minutes / max(profile.daily_goal_minutes, 1) * 100)),
        "next_exam": next_exam,
        "due_cards": Flashcard.objects.filter(user=request.user, due_date__lte=today).count(),
        "upcoming_tasks": StudyTask.objects.filter(user=request.user, is_completed=False, due_date__gte=today).order_by("due_date")[:4],
    })


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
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
            with transaction.atomic():
                room = StudyRoom.objects.create(name=name[:100], subject=subject[:80], created_by=request.user)
                RoomMembership.objects.create(room=room, user=request.user)
            return redirect("room_detail", room_id=room.pk)
        messages.error(request, "Please enter a room name.")
    return render(request, "core/rooms.html", {"rooms": StudyRoom.objects.all()})


@login_required
def room_detail(request, room_id):
    room = get_object_or_404(StudyRoom, pk=room_id)
    is_member = RoomMembership.objects.filter(room=room, user=request.user).exists()
    if request.method == "POST" and not is_member:
        if request.POST.get("action") == "join":
            RoomMembership.objects.get_or_create(room=room, user=request.user)
            return redirect("room_detail", room_id=room.pk)
        raise Http404
    if request.method == "POST" and is_member:
        body = request.POST.get("body", "").strip()
        upload = request.FILES.get("attachment")
        try:
            kind, filename = inspect_upload(upload)
            if body or upload:
                item = RoomMessage.objects.create(
                    room=room, sender=request.user, body=body[:5000],
                    attachment=upload, attachment_name=filename, attachment_kind=kind,
                )
                broadcast_chat(f"room_{room.pk}", {
                    "sender": request.user.username, "body": item.body,
                    "attachment_kind": item.attachment_kind,
                    "attachment_name": item.attachment_name,
                    "attachment_url": reverse("attachment_download", args=["room", item.pk]) if item.attachment else "",
                    "created_at": timezone.localtime(item.created_at).strftime("%H:%M"),
                })
                return redirect("room_detail", room_id=room.pk)
            messages.error(request, "Write a message or choose a file.")
        except ValueError as error:
            messages.error(request, str(error))
    return render(request, "core/room_detail.html", {
        "room": room,
        "is_member": is_member,
        "messages_list": room.messages.select_related("sender").all() if is_member else [],
    })


@login_required
def tasks(request):
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        due_date_value = request.POST.get("due_date", "").strip()
        due_date = parse_date(due_date_value) if due_date_value else None
        priority = request.POST.get("priority", "medium")
        allowed_priorities = {choice[0] for choice in StudyTask.PRIORITIES}
        if title and (not due_date_value or due_date) and priority in allowed_priorities:
            StudyTask.objects.create(
                user=request.user, title=title[:160],
                subject=request.POST.get("subject", "").strip()[:80],
                due_date=due_date,
                priority=priority,
            )
            return redirect("tasks")
        messages.error(request, "Enter a task title, a valid due date and a valid priority.")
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
    with transaction.atomic():
        active_session = get_object_or_404(
            StudySession.objects.select_for_update(),
            user=request.user, ended_at__isnull=True,
        )
        active_session.ended_at = timezone.now()
        active_session.save(update_fields=["ended_at"])
        if active_session.duration_minutes >= 1:
            profile = ensure_study_profile(request.user)
            profile = StudyProfile.objects.select_for_update().get(pk=profile.pk)
            today, previous = timezone.localdate(), profile.last_study_date
            if previous != today:
                if previous == today - timezone.timedelta(days=1):
                    profile.streak_count += 1
                elif previous == today - timezone.timedelta(days=2) and profile.grace_day_available:
                    profile.streak_count += 1
                    profile.grace_day_available = False
                else:
                    profile.streak_count = 1
                    profile.grace_day_available = True
                profile.last_study_date = today
                if profile.streak_count and profile.streak_count % 7 == 0:
                    profile.grace_day_available = True
                profile.save(update_fields=["streak_count", "last_study_date", "grace_day_available"])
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
        "events": CalendarEvent.objects.filter(user=request.user, event_date__gte=timezone.localdate()),
    })


@login_required
def flashcards(request):
    if request.method == "POST":
        question = request.POST.get("question", "").strip()
        answer = request.POST.get("answer", "").strip()
        if question and answer:
            Flashcard.objects.create(user=request.user, subject=request.POST.get("subject", "").strip()[:80],
                                     question=question[:2000], answer=answer[:2000])
            return redirect("flashcards")
        messages.error(request, "Both the question and answer are required.")
    due_cards = Flashcard.objects.filter(user=request.user, due_date__lte=timezone.localdate())
    return render(request, "core/flashcards.html", {
        "cards": Flashcard.objects.filter(user=request.user), "due_cards": due_cards, "due_count": due_cards.count(),
        "review_choices": [("again", "Again"), ("hard", "Hard"), ("good", "Good"), ("easy", "Easy")],
    })


@login_required
@require_POST
def review_flashcard(request, card_id):
    with transaction.atomic():
        card = get_object_or_404(
            Flashcard.objects.select_for_update(),
            pk=card_id, user=request.user,
        )
        rating = request.POST.get("rating")
        intervals = {"again": 1, "hard": 2, "good": 4, "easy": 7}
        if rating not in intervals:
            raise Http404
        if rating == "again":
            card.repetitions, card.interval_days = 0, 1
        else:
            card.repetitions += 1
            card.interval_days = max(intervals[rating], card.interval_days * 2 if card.repetitions > 1 else intervals[rating])
        card.due_date = timezone.localdate() + timezone.timedelta(days=card.interval_days)
        card.last_reviewed_at = timezone.now()
        card.save(update_fields=["repetitions", "interval_days", "due_date", "last_reviewed_at"])
    return redirect("flashcards")


@login_required
def notifications(request):
    if request.method == "POST":
        StudyNotification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return redirect("notifications")
    return render(request, "core/notifications.html", {"notifications": StudyNotification.objects.filter(user=request.user)})


@login_required
def analytics(request):
    today = timezone.localdate()
    sessions = StudySession.objects.filter(user=request.user, ended_at__isnull=False)
    total_minutes = sum(session.duration_minutes for session in sessions)
    weekly_data = []
    for offset in range(6, -1, -1):
        day = today - timezone.timedelta(days=offset)
        minutes = sum(item.duration_minutes for item in sessions.filter(ended_at__date=day))
        weekly_data.append({"label": day.strftime("%a"), "date": day, "minutes": minutes})
    weekly_max = max([item["minutes"] for item in weekly_data] + [1])
    for item in weekly_data:
        item["bar_height"] = max(3, round(item["minutes"] / weekly_max * 125))
    due_subjects = Flashcard.objects.filter(user=request.user, due_date__lte=today).values("subject").annotate(total=Count("id")).order_by("-total")[:5]
    return render(request, "core/analytics.html", {
        "session_count": sessions.count(), "total_minutes": total_minutes,
        "completed_tasks": StudyTask.objects.filter(user=request.user, is_completed=True).count(),
        "pending_tasks": StudyTask.objects.filter(user=request.user, is_completed=False).count(),
        "weekly_data": weekly_data, "weekly_max": weekly_max,
        "topics_completed": SyllabusTopic.objects.filter(exam__user=request.user, is_completed=True).count(),
        "due_subjects": due_subjects,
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
            with transaction.atomic():
                previous = FriendRequest.objects.filter(
                    Q(from_user=request.user, to_user=target) | Q(from_user=target, to_user=request.user)
                ).first()
                if previous:
                    previous.from_user = request.user
                    previous.to_user = target
                    previous.status = "pending"
                    previous.save(update_fields=["from_user", "to_user", "status", "updated_at"])
                else:
                    FriendRequest.objects.create(from_user=request.user, to_user=target)
                StudyNotification.objects.create(user=target, message=f"{request.user.username} sent you a friend request.")
            messages.success(request, "Friend request sent.")
        return redirect("friends")

    accepted = FriendRequest.objects.filter(
        Q(from_user=request.user) | Q(to_user=request.user), status="accepted"
    ).select_related("from_user", "to_user")
    friend_users = [item.to_user if item.from_user_id == request.user.id else item.from_user for item in accepted]
    for friend_user in friend_users:
        ensure_study_profile(friend_user)
    incoming = FriendRequest.objects.filter(to_user=request.user, status="pending").select_related("from_user")
    outgoing = FriendRequest.objects.filter(from_user=request.user, status="pending").select_related("to_user")
    return render(request, "core/friends.html", {
        "friend_users": friend_users, "incoming_requests": incoming, "outgoing_requests": outgoing,
    })


@login_required
@require_POST
def respond_friend_request(request, request_id, response):
    with transaction.atomic():
        friend_request = get_object_or_404(
            FriendRequest.objects.select_for_update(),
            pk=request_id, to_user=request.user, status="pending",
        )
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
    conversation_users = list(message_users.values())
    for person in conversation_users:
        ensure_study_profile(person)
    return render(request, "core/messages.html", {"conversation_users": conversation_users})


@login_required
def conversation(request, user_id):
    other_user = get_object_or_404(User, pk=user_id)
    if not are_friends(request.user, other_user):
        messages.error(request, "Private messages are available only between accepted friends.")
        return redirect("friends")
    thread = DirectMessage.objects.filter(
        Q(sender=request.user, recipient=other_user) | Q(sender=other_user, recipient=request.user)
    ).select_related("sender", "recipient")
    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        upload = request.FILES.get("attachment")
        try:
            kind, filename = inspect_upload(upload)
            if body or upload:
                with transaction.atomic():
                    item = DirectMessage.objects.create(
                        sender=request.user, recipient=other_user, body=body[:5000],
                        attachment=upload, attachment_name=filename, attachment_kind=kind,
                    )
                    StudyNotification.objects.create(user=other_user, message=f"New message from {request.user.username}.")
                low, high = sorted([request.user.pk, other_user.pk])
                broadcast_chat(f"dm_{low}_{high}", {
                    "sender": request.user.username, "body": item.body,
                    "attachment_kind": item.attachment_kind,
                    "attachment_name": item.attachment_name,
                    "attachment_url": reverse("attachment_download", args=["direct", item.pk]) if item.attachment else "",
                    "created_at": timezone.localtime(item.created_at).strftime("%H:%M"),
                })
                return redirect("conversation", user_id=other_user.pk)
            messages.error(request, "Write a message or choose a file.")
        except ValueError as error:
            messages.error(request, str(error))
    thread.filter(sender=other_user, recipient=request.user, is_read=False).update(is_read=True)
    return render(request, "core/conversation.html", {"other_user": other_user, "thread": thread})


@login_required
def attachment_download(request, message_type, message_id):
    if message_type == "room":
        item = get_object_or_404(RoomMessage.objects.select_related("room"), pk=message_id)
        if not RoomMembership.objects.filter(room=item.room, user=request.user).exists():
            raise Http404
    elif message_type == "direct":
        item = get_object_or_404(DirectMessage.objects.select_related("sender", "recipient"), pk=message_id)
        if request.user.pk not in (item.sender_id, item.recipient_id) or not are_friends(item.sender, item.recipient):
            raise Http404
    else:
        raise Http404
    if not item.attachment:
        raise Http404
    content_type = mimetypes.guess_type(item.attachment_name or item.attachment.name)[0] or "application/octet-stream"
    inline = item.attachment_kind in {"image", "video", "audio"}
    response = FileResponse(item.attachment.open("rb"), content_type=content_type, as_attachment=not inline,
                            filename=item.attachment_name or "studyverse-upload")
    response["X-Content-Type-Options"] = "nosniff"
    return response


@login_required
def profile(request):
    profile_obj = ensure_study_profile(request.user)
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


@login_required
def exams(request):
    if request.method == "POST":
        title, subject = request.POST.get("title", "").strip(), request.POST.get("subject", "").strip()
        exam_date = parse_date(request.POST.get("exam_date", "").strip())
        if title and subject and exam_date and exam_date >= timezone.localdate():
            with transaction.atomic():
                exam = Exam.objects.create(user=request.user, title=title[:160], subject=subject[:80], exam_date=exam_date)
                CalendarEvent.objects.create(user=request.user, title=f"{subject}: {title}", event_date=exam_date, details="Exam date")
                topic_titles = [line.strip()[:160] for line in request.POST.get("topics", "").splitlines() if line.strip()]
                days_available = max(0, (exam_date - timezone.localdate()).days)
                for index, topic_title in enumerate(topic_titles):
                    topic = SyllabusTopic.objects.create(exam=exam, title=topic_title)
                    scheduled_day = timezone.localdate() + timezone.timedelta(days=(days_available * (index + 1)) // max(len(topic_titles), 1))
                    task = StudyTask.objects.create(
                        user=request.user, title=f"Study: {topic_title}", subject=subject[:80],
                        due_date=scheduled_day, priority="medium",
                    )
                    topic.study_task = task
                    topic.save(update_fields=["study_task"])
            return redirect("exams")
        messages.error(request, "Enter an exam name, subject and a date today or later.")
    return render(request, "core/exams.html", {
        "exams": Exam.objects.filter(user=request.user).prefetch_related("topics"),
        "today": timezone.localdate(),
    })


@login_required
@require_POST
def toggle_syllabus_topic(request, topic_id):
    with transaction.atomic():
        topic = get_object_or_404(
            SyllabusTopic.objects.select_for_update(),
            pk=topic_id, exam__user=request.user,
        )
        topic.is_completed = not topic.is_completed
        topic.save(update_fields=["is_completed"])
        if topic.study_task_id:
            StudyTask.objects.filter(pk=topic.study_task_id, user=request.user).update(is_completed=topic.is_completed)
    return redirect("exams")


@login_required
def notes(request):
    query = request.GET.get("q", "").strip()
    notes_qs = StudyNote.objects.filter(user=request.user)
    if query:
        notes_qs = notes_qs.filter(Q(title__icontains=query) | Q(subject__icontains=query) | Q(content__icontains=query))
    editing = get_object_or_404(StudyNote, pk=request.GET.get("edit"), user=request.user) if request.GET.get("edit") else None
    if request.method == "POST":
        note_id = request.POST.get("note_id")
        title, content = request.POST.get("title", "").strip(), request.POST.get("content", "").strip()
        subject = request.POST.get("subject", "").strip()
        if title and content:
            if note_id:
                note = get_object_or_404(StudyNote, pk=note_id, user=request.user)
                note.title, note.subject, note.content = title[:160], subject[:80], content
                note.save()
            else:
                StudyNote.objects.create(user=request.user, title=title[:160], subject=subject[:80], content=content)
            return redirect("notes")
        messages.error(request, "A note needs a title and some content.")
    return render(request, "core/notes.html", {"notes": notes_qs, "query": query, "editing": editing})


@login_required
@require_POST
def delete_note(request, note_id):
    get_object_or_404(StudyNote, pk=note_id, user=request.user).delete()
    return redirect("notes")


@login_required
def study_settings(request):
    profile = ensure_study_profile(request.user)
    if request.method == "POST":
        try:
            goal = int(request.POST.get("daily_goal_minutes", "60"))
        except (TypeError, ValueError):
            goal = 0
        if 15 <= goal <= 600:
            profile.daily_goal_minutes = goal
            profile.save(update_fields=["daily_goal_minutes"])
            messages.success(request, "Your daily study goal has been saved.")
            return redirect("study_settings")
        messages.error(request, "Choose a daily goal between 15 and 600 minutes.")
    return render(request, "core/study_settings.html", {"profile": profile})


@login_required
def study_assistant(request):
    history = request.session.get("study_assistant_history", [])
    if not isinstance(history, list):
        history = []

    if request.method == "POST":
        if request.POST.get("action") == "clear":
            request.session.pop("study_assistant_history", None)
            messages.success(request, "Your assistant conversation has been cleared.")
            return redirect("study_assistant")

        question = request.POST.get("message", "").strip()
        if not question:
            messages.error(request, "Write a question before sending it.")
        elif len(question) > 2000:
            messages.error(request, "Keep each question under 2,000 characters.")
        else:
            conversation = history[-10:] + [{"role": "user", "content": question}]
            try:
                reply = ask_study_assistant(conversation)
            except AssistantUnavailable as error:
                messages.error(request, str(error))
            else:
                history = conversation + [{"role": "assistant", "content": reply}]
                request.session["study_assistant_history"] = history[-12:]

    return render(request, "core/study_assistant.html", {"conversation": history})
