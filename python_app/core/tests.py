import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import DirectMessage, FriendRequest, RoomMembership, RoomMessage, StudyProfile, StudyRoom

User = get_user_model()


class StudyVerseChatTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)

        self.alice = User.objects.create_user(username="alice", password="TestPassword!234")
        self.bob = User.objects.create_user(username="bob", password="TestPassword!234")
        StudyProfile.objects.create(user=self.alice, username="alice", display_name="Alice")
        StudyProfile.objects.create(user=self.bob, username="bob", display_name="Bob")
        self.room = StudyRoom.objects.create(name="Python Study", subject="Python", created_by=self.alice)
        RoomMembership.objects.create(room=self.room, user=self.alice)

    def login_alice(self):
        self.client.force_login(self.alice)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_dashboard_creates_missing_profile(self):
        new_user = User.objects.create_user(username="newstudent", password="TestPassword!234")
        self.client.force_login(new_user)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(StudyProfile.objects.filter(user=new_user).exists())

    def test_room_page_and_text_message(self):
        self.login_alice()
        response = self.client.post(
            reverse("room_detail", args=[self.room.pk]),
            {"body": "Hello study group"},
        )
        self.assertRedirects(response, reverse("room_detail", args=[self.room.pk]))
        self.assertTrue(RoomMessage.objects.filter(room=self.room, sender=self.alice, body="Hello study group").exists())

    def test_room_attachment_is_only_served_to_room_members(self):
        self.login_alice()
        upload = SimpleUploadedFile("notes.txt", b"study notes", content_type="text/plain")
        response = self.client.post(
            reverse("room_detail", args=[self.room.pk]),
            {"body": "", "attachment": upload},
        )
        self.assertEqual(response.status_code, 302)
        item = RoomMessage.objects.get(room=self.room)
        self.assertEqual(self.client.get(reverse("attachment_download", args=["room", item.pk])).status_code, 200)

        self.client.force_login(self.bob)
        # Opening a room currently adds the logged-in user as a member, so the download
        # check is performed before visiting the room page.
        RoomMembership.objects.filter(room=self.room, user=self.bob).delete()
        response = self.client.get(reverse("attachment_download", args=["room", item.pk]))
        self.assertEqual(response.status_code, 404)

    def test_rejects_unsupported_upload_extension(self):
        self.login_alice()
        upload = SimpleUploadedFile("payload.exe", b"not executable", content_type="application/octet-stream")
        response = self.client.post(
            reverse("room_detail", args=[self.room.pk]),
            {"body": "", "attachment": upload},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(RoomMessage.objects.filter(room=self.room).exists())

    def test_direct_message_requires_accepted_friendship(self):
        self.login_alice()
        response = self.client.get(reverse("conversation", args=[self.bob.pk]))
        self.assertRedirects(response, reverse("friends"))
        self.assertFalse(DirectMessage.objects.exists())

    def test_direct_message_and_attachment_are_private(self):
        FriendRequest.objects.create(from_user=self.alice, to_user=self.bob, status="accepted")
        self.login_alice()
        upload = SimpleUploadedFile("diagram.png", b"fake-png-content", content_type="image/png")
        response = self.client.post(
            reverse("conversation", args=[self.bob.pk]),
            {"body": "See this", "attachment": upload},
        )
        self.assertRedirects(response, reverse("conversation", args=[self.bob.pk]))
        item = DirectMessage.objects.get(sender=self.alice, recipient=self.bob)
        self.assertEqual(
            self.client.get(reverse("attachment_download", args=["direct", item.pk])).status_code,
            200,
        )

        stranger = User.objects.create_user(username="stranger", password="TestPassword!234")
        self.client.force_login(stranger)
        self.assertEqual(
            self.client.get(reverse("attachment_download", args=["direct", item.pk])).status_code,
            404,
        )

    def test_friend_request_acceptance_enables_private_chat(self):
        self.login_alice()
        response = self.client.post(reverse("friends"), {"username": "bob"})
        self.assertRedirects(response, reverse("friends"))
        request = FriendRequest.objects.get(from_user=self.alice, to_user=self.bob)
        self.client.force_login(self.bob)
        response = self.client.post(reverse("respond_friend_request", args=[request.pk, "accept"]))
        self.assertRedirects(response, reverse("friends"))
        request.refresh_from_db()
        self.assertEqual(request.status, "accepted")
        self.assertEqual(self.client.get(reverse("conversation", args=[self.alice.pk])).status_code, 200)
