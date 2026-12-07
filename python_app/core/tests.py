import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from django.utils import timezone
from .models import (CalendarEvent, DirectMessage, Exam, Flashcard, FriendRequest, RoomMembership, RoomMessage, StudyNote, StudyProfile, StudyRoom, StudyTask, SyllabusTopic)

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

    def test_room_membership_requires_an_explicit_join(self):
        RoomMessage.objects.create(room=self.room, sender=self.alice, body="Members only")
        self.client.force_login(self.bob)
        response = self.client.get(reverse("room_detail", args=[self.room.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Members only")
        self.assertFalse(RoomMembership.objects.filter(room=self.room, user=self.bob).exists())

        response = self.client.post(reverse("room_detail", args=[self.room.pk]), {"action": "join"})
        self.assertRedirects(response, reverse("room_detail", args=[self.room.pk]))
        self.assertTrue(RoomMembership.objects.filter(room=self.room, user=self.bob).exists())
        self.assertContains(self.client.get(reverse("room_detail", args=[self.room.pk])), "Members only")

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

    def test_rejected_friend_request_can_be_sent_again_in_reverse_direction(self):
        FriendRequest.objects.create(from_user=self.bob, to_user=self.alice, status="rejected")
        self.login_alice()
        response = self.client.post(reverse("friends"), {"username": "bob"})
        self.assertRedirects(response, reverse("friends"))
        request = FriendRequest.objects.get()
        self.assertEqual(request.from_user, self.alice)
        self.assertEqual(request.to_user, self.bob)
        self.assertEqual(request.status, "pending")

    def test_invalid_task_date_and_priority_do_not_crash_or_save(self):
        self.login_alice()
        response = self.client.post(reverse("tasks"), {
            "title": "Revise Python", "due_date": "not-a-date", "priority": "urgent-ish",
        })
        self.assertEqual(response.status_code, 200)
        from .models import StudyTask
        self.assertFalse(StudyTask.objects.filter(user=self.alice).exists())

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


class StudentToolsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="student", password="TestPassword!234")
        StudyProfile.objects.create(user=self.user, username="student", display_name="Student")
        self.client.force_login(self.user)

    def test_exam_and_syllabus_topics_are_saved_and_add_calendar_event(self):
        exam_day = timezone.localdate() + timezone.timedelta(days=20)
        response = self.client.post(reverse("exams"), {
            "title": "Semester exam", "subject": "Physics", "exam_date": exam_day.isoformat(),
            "topics": "Motion\nWaves\nOptics",
        })
        self.assertRedirects(response, reverse("exams"))
        exam = Exam.objects.get(user=self.user)
        self.assertEqual(exam.topics.count(), 3)
        self.assertEqual(StudyTask.objects.filter(user=self.user, subject="Physics").count(), 3)
        self.assertTrue(CalendarEvent.objects.filter(user=self.user, event_date=exam_day).exists())

    def test_flashcard_review_schedules_next_review(self):
        card = Flashcard.objects.create(user=self.user, question="Q", answer="A")
        response = self.client.post(reverse("review_flashcard", args=[card.pk]), {"rating": "good"})
        self.assertRedirects(response, reverse("flashcards"))
        card.refresh_from_db()
        self.assertEqual(card.repetitions, 1)
        self.assertEqual(card.due_date, timezone.localdate() + timezone.timedelta(days=4))

    def test_notes_search_is_private(self):
        note = StudyNote.objects.create(user=self.user, title="Electrochemistry", subject="Chemistry", content="Cell potential")
        other = User.objects.create_user(username="other", password="TestPassword!234")
        StudyNote.objects.create(user=other, title="Private note", content="Electrochemistry")
        response = self.client.get(reverse("notes"), {"q": "Electrochemistry"})
        self.assertContains(response, note.title)
        self.assertNotContains(response, "Private note")

    def test_daily_goal_rejects_zero(self):
        response = self.client.post(reverse("study_settings"), {"daily_goal_minutes": "0"})
        self.assertEqual(response.status_code, 200)
        self.user.study_profile.refresh_from_db()
        self.assertEqual(self.user.study_profile.daily_goal_minutes, 60)

    def test_completed_study_session_updates_streak(self):
        from .models import StudySession
        StudySession.objects.create(
            user=self.user, subject="Math",
            started_at=timezone.now() - timezone.timedelta(minutes=10),
        )
        profile = self.user.study_profile
        profile.last_study_date = timezone.localdate() - timezone.timedelta(days=1)
        profile.streak_count = 3
        profile.save()
        response = self.client.post(reverse("stop_timer"))
        self.assertRedirects(response, reverse("timer"))
        profile.refresh_from_db()
        self.assertEqual(profile.streak_count, 4)
        self.assertEqual(profile.last_study_date, timezone.localdate())

    def test_syllabus_completion_updates_generated_task(self):
        exam = Exam.objects.create(user=self.user, title="Unit test", subject="Math", exam_date=timezone.localdate() + timezone.timedelta(days=5))
        task = StudyTask.objects.create(user=self.user, title="Study: Algebra", subject="Math", due_date=exam.exam_date)
        topic = SyllabusTopic.objects.create(exam=exam, title="Algebra", study_task=task)
        response = self.client.post(reverse("toggle_syllabus_topic", args=[topic.pk]))
        self.assertRedirects(response, reverse("exams"))
        task.refresh_from_db()
        self.assertTrue(task.is_completed)

    def test_analytics_page_renders_weekly_summary(self):
        from .models import StudySession
        now = timezone.now()
        StudySession.objects.create(user=self.user, subject="Physics", started_at=now - timezone.timedelta(minutes=35), ended_at=now)
        response = self.client.get(reverse("analytics"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Last 7 days")
        self.assertContains(response, "35")
