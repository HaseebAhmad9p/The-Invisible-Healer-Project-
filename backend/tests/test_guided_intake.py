import unittest
from unittest.mock import patch

# Share the isolated test database setup, never the user's runtime database.
from test_local import DATA
from app.core.database import get_supabase_client
from app.services.local_import import import_documents
from app.services.chat.guided_intake import handle_guided_intake, intake_state, documented_options
from app.services.chat.intent_router import classify_chat_intent


class GuidedIntakeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): import_documents(DATA,get_supabase_client())

    def test_personal_reports_and_bare_names_start_without_openai(self):
        for message,expected in [("I have diabetes","start_guided_health_issue_flow"),
                                 ("Diabetes Type 2","start_guided_health_issue_flow"),
                                 ("I have constipation","start_symptom_flow")]:
            intent = classify_chat_intent(user_message=message,session={},chat_turns=[])
            self.assertEqual(intent.intent,expected)
        for message in ["What is diabetes?","I don't have diabetes"]:
            self.assertEqual(classify_chat_intent(user_message=message,session={},chat_turns=[]).intent,"basic_qa")

    def test_new_condition_documents_and_source_questions_are_available(self):
        client=get_supabase_client()
        anxiety=client.table("health_issues").select("*").eq("id","dis_stress_and_anxiety").execute().data
        if not anxiety: self.skipTest("Anxiety source folder not supplied")
        self.assertEqual(len(anxiety[0]["questions"]),11)
        session={"answers":{}}
        handle_guided_intake(session,"I have anxiety")
        state=intake_state(session)
        self.assertEqual(len(state["questions"]),17)
        self.assertEqual(sum(q["origin"]=="document_question" for q in state["questions"]),11)

    def test_one_question_and_bounded_total_for_both_tracks(self):
        for message,total in [("I have diabetes",20),("I have constipation",15)]:
            session={"answers":{}}
            response=handle_guided_intake(session,message)
            state=intake_state(session)
            self.assertEqual(len(state["questions"]),total)
            for index in range(total):
                self.assertIn(f"Question {index+1} of {total}",response.message)
                self.assertEqual(state["options"],[])
                self.assertEqual(len(state["responses"]),index)
                question=state["questions"][index]
                self.assertEqual(response.followup_suggestions, ["Yes", "No", "Not sure"] if question["type"] == "yes_no" else [])
                response=handle_guided_intake(session,"no" if question["type"]=="yes_no" else "skip")
            self.assertEqual(state["status"],"completed")
            self.assertIn(f"completed all {total}",response.message)
            self.assertTrue(all(option["dose"] is None for option in state["options"]))

    def test_invalid_answers_and_unknown_symptoms_do_not_confirm(self):
        session={"answers":{}}
        handle_guided_intake(session,"I have diabetes")
        result=handle_guided_intake(session,"not-a-number")
        self.assertIn("Please enter a number",result.message)
        self.assertEqual(len(intake_state(session)["responses"]),0)
        for _ in range(6): handle_guided_intake(session,"skip")
        result=handle_guided_intake(session,"maybe something else")
        self.assertIn("Yes, No, or Not sure",result.message)
        self.assertEqual(len(intake_state(session)["responses"]),6)
        handle_guided_intake(session,"not sure")
        self.assertEqual(intake_state(session)["responses"][-1]["value"],"unknown")

    def test_confirmed_relationships_change_options_without_dose_escalation(self):
        session={"answers":{}}
        handle_guided_intake(session,"I have diabetes")
        state=intake_state(session)
        state["responses"]=[{"symptom_id":"sym_excess_urine","value":"yes"}]
        urine={o["name"].lower() for o in documented_options(state)}
        self.assertIn("relaxant",urine)
        self.assertNotIn("magnesium glycinate",urine)
        state["responses"]=[{"symptom_id":"sym_constipation","value":"yes"}, {"symptom_id":"sym_weight_gain","value":"yes"}]
        changed=documented_options(state)
        self.assertIn("magnesium glycinate",{o["name"].lower() for o in changed})
        self.assertNotIn("relaxant",{o["name"].lower() for o in changed})
        self.assertTrue(all(o["dose"] is None and o["review_required"] for o in changed))

    def test_reload_resumes_exact_question_and_reset_clears_progress(self):
        from app.services.chat.session_manager import SessionManager
        manager=SessionManager()
        session=manager.get_session("intake-reload",user_id="test-owner")
        handle_guided_intake(session,"I have diabetes")
        handle_guided_intake(session,"42")
        manager.save_session("intake-reload",session,user_id="test-owner")
        reloaded=SessionManager().get_session("intake-reload",user_id="test-owner")
        self.assertEqual(intake_state(reloaded)["responses"][0]["value"],"42")
        response=handle_guided_intake(reloaded,"none")
        self.assertIn("Question 3 of 20",response.message)
        handle_guided_intake(reloaded,"reset")
        self.assertIsNone(intake_state(reloaded))

    def test_symptom_reverse_link_requires_reported_condition(self):
        session={"answers":{}}
        handle_guided_intake(session,"I have constipation")
        state=intake_state(session)
        condition=next(q for q in state["questions"] if q.get("health_issue_id"))
        self.assertEqual(documented_options(state),[])
        state["responses"]=[{"question_id":condition["id"],"health_issue_id":condition["health_issue_id"],"value":"yes"}]
        self.assertIn("magnesium glycinate",{o["name"].lower() for o in documented_options(state)})

    def test_urgent_report_interrupts_before_question_continuation(self):
        session={"answers":{}}
        handle_guided_intake(session,"I have diabetes")
        result=classify_chat_intent(user_message="I cannot breathe",session=session,chat_turns=[])
        self.assertEqual(result.intent,"emergency_or_red_flag")

    def test_missing_openai_key_explains_configuration(self):
        from app.services.rag.qa import answer_basic_question
        response=answer_basic_question("What is diabetes?",[])
        self.assertIn("OpenAI connection is not configured",response.answer)
        self.assertFalse(response.retrieval_ready)


if __name__=="__main__": unittest.main()
