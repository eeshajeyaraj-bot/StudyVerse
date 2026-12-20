from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core.assistant import AssistantUnavailable


class StudyAssistantViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="assistant_student",
            password="Strong-Passphrase!2026",
        )

    def test_assistant_requires_login(self):
        response = self.client.get(reverse("study_assistant"))
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('study_assistant')}",
        )

    @patch("core.views.ask_study_assistant", return_value="Try a 25-minute revision block.")
    def test_question_and_reply_are_saved_in_the_session(self, ask):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("study_assistant"),
            {"message": "Help me plan my revision."},
        )
        self.assertEqual(response.status_code, 200)
        ask.assert_called_once_with([
            {"role": "user", "content": "Help me plan my revision."},
        ])
        self.assertContains(response, "Help me plan my revision.")
        self.assertContains(response, "Try a 25-minute revision block.")

    @patch("core.views.ask_study_assistant")
    def test_empty_or_oversized_question_is_not_sent(self, ask):
        self.client.force_login(self.user)
        response = self.client.post(reverse("study_assistant"), {"message": " "})
        self.assertEqual(response.status_code, 200)
        response = self.client.post(
            reverse("study_assistant"),
            {"message": "x" * 2001},
        )
        self.assertEqual(response.status_code, 200)
        ask.assert_not_called()

    @patch(
        "core.views.ask_study_assistant",
        side_effect=AssistantUnavailable("The AI assistant is temporarily unavailable."),
    )
    def test_provider_failure_is_shown_as_a_safe_message(self, ask):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("study_assistant"),
            {"message": "Make me a study plan."},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "temporarily unavailable")
