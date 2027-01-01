import json
import unittest
from unittest.mock import patch

from test_local import DATA
from app.core.config import get_settings
from app.core.database import get_supabase_client
from app.services.local_import import import_documents
from app.services.chat.guided_intake import handle_guided_intake, intake_state
from app.services.chat.intake_question_wording import question_text


class QuestionWordingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import_documents(DATA, get_supabase_client())

    def test_llm_sees_linked_symptom_and_prior_answer_and_wording_is_cached(self):
        settings = get_settings()
        with patch.object(settings, "OPENAI_API_KEY", "unit-test-key"), patch(
            "app.services.chat.intake_question_wording._request_wording",
            return_value="Are you currently experiencing constipation?",
        ) as request:
            session = {"answers": {}}
            handle_guided_intake(session, "I have diabetes and constipation")
            response = handle_guided_intake(session, "42")
            state = intake_state(session)
            self.assertIn("Are you currently experiencing constipation?", response.message)
            self.assertEqual(request.call_count, 1)
            payload = request.call_args.args[0]
            self.assertEqual(payload["symptom"]["id"], "sym_constipation")
            self.assertEqual(payload["primary_concern"], "Diabetes Type 2")
            self.assertEqual(payload["previous_answers"][-1]["answer"], "42")
            self.assertIn("symptoms/sym_constipation", payload["selected_question"]["source_path"])
            self.assertEqual(state["questions"][1]["wording_method"], "openai")
            # Persisted session wording is reused on invalid answers and reloads.
            handle_guided_intake(session, "maybe something else")
            restored = json.loads(json.dumps(state))
            self.assertEqual(question_text(restored, restored["questions"][1]), "Are you currently experiencing constipation?")
            self.assertEqual(request.call_count, 1)

    def test_api_failure_keeps_source_question_and_suppresses_repeat_outage_calls(self):
        with patch.object(get_settings(), "OPENAI_API_KEY", "unit-test-key"), patch(
            "app.services.chat.intake_question_wording._request_wording", side_effect=RuntimeError("offline")
        ) as request:
            session = {"answers": {}}
            handle_guided_intake(session, "I have diabetes and constipation")
            response = handle_guided_intake(session, "42")
            self.assertIn("Are you currently experiencing Constipation?", response.message)
            response = handle_guided_intake(session, "no")
            self.assertIn("Question 3 of 20", response.message)
            self.assertEqual(request.call_count, 1)

    def test_untrusted_multi_question_output_falls_back(self):
        with patch.object(get_settings(), "OPENAI_API_KEY", "unit-test-key"), patch(
            "app.services.chat.intake_question_wording._request_wording",
            return_value="Do you have constipation? Will you take tablets?",
        ):
            session = {"answers": {}}
            handle_guided_intake(session, "I have diabetes and constipation")
            response = handle_guided_intake(session, "42")
            self.assertNotIn("tablets", response.message)
            self.assertIn("Are you currently experiencing Constipation?", response.message)

    def test_literal_source_questions_are_not_rewritten(self):
        state = {"entity_name":"Anxiety", "responses":[], "questions":[]}
        question = {"id":"literal", "text":"Do you experience this documented symptom?", "type":"yes_no",
                    "origin":"document_question", "symptom_id":"sym_stress_and_anxiety"}
        with patch.object(get_settings(), "OPENAI_API_KEY", "unit-test-key"), patch(
            "app.services.chat.intake_question_wording._request_wording"
        ) as request:
            self.assertEqual(question_text(state, question), question["text"])
            request.assert_not_called()

    def test_disabling_llm_preserves_usable_symptom_questions(self):
        with patch.object(get_settings(), "LLM_GUIDED_QUESTIONS_ENABLED", False), patch(
            "app.services.chat.intake_question_wording._request_wording"
        ) as request:
            session = {"answers": {}}
            handle_guided_intake(session, "I have constipation")
            response = handle_guided_intake(session, "42")
            self.assertIn("How long have you had Constipation?", response.message)
            request.assert_not_called()
