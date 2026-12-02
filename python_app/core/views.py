from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from .models import RoomMembership, RoomMessage, StudyProfile, StudyRoom

def home(request):
    return redirect("dashboard" if request.user.is_authenticated else "login")

@login_required
def dashboard(request):
    return render(request, "core/dashboard.html", {
        "rooms": request.user.study_rooms.all()[:6],
        "room_count": request.user.study_rooms.count(),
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
    membership, created = RoomMembership.objects.get_or_create(room=room, user=request.user)
    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if body:
            RoomMessage.objects.create(room=room, sender=request.user, body=body)
            return redirect("room_detail", room_id=room.pk)
    return render(request, "core/room_detail.html", {
        "room": room,
        "messages_list": room.messages.select_related("sender").all(),
        "is_member": True,
    })
