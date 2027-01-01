import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

RUNTIME = tempfile.TemporaryDirectory()
os.environ.update(DATABASE_BACKEND="sqlite", APP_ENV="development", OPENAI_API_KEY="",
                  ADMIN_ALLOWED_USER_IDS="",
                  LOCAL_DATABASE_PATH=str(Path(RUNTIME.name)/"runtime.sqlite3"),
                  LOCAL_UPLOADS_PATH=str(Path(RUNTIME.name)/"uploads"),
                  ORCH_PREWARM_BLOCKING="true", ORCH_PREWARM_LLM="false")

from app.core.local_database import LocalClient
from app.services.local_import import build_import, import_documents

DATA = Path(__file__).resolve().parents[2]/"Data"


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name)/"test.sqlite3"
        self.client = LocalClient(self.path)

    def tearDown(self): self.directory.cleanup()

    def test_persistence_filters_upsert_and_projection(self):
        self.client.table("chat_sessions").insert({"session_id":"one", "user_id":"alice", "answers":{"a":[1,2]}}).execute()
        self.client.table("chat_sessions").upsert({"session_id":"one", "phase":"next"},on_conflict="session_id").execute()
        self.client.table("chat_sessions").insert({"session_id":"two", "user_id":"bob"}).execute()
        reopened = LocalClient(self.path)
        row = reopened.table("chat_sessions").select("session_id,answers,phase").eq("user_id","alice").execute().data
        self.assertEqual(row,[{"session_id":"one", "answers":{"a":[1,2]}, "phase":"next"}])
        result = reopened.table("chat_sessions").select("id",count="exact").order("session_id",desc=True).range(0,0).execute()
        self.assertEqual(result.count,2)
        self.assertEqual(len(result.data),1)
        self.assertEqual(len(reopened.table("chat_sessions").select().in_("session_id",["two"]).execute().data),1)
        self.assertEqual(len(reopened.table("chat_sessions").select().is_("revoked_at","null").execute().data),2)

    def test_unique_transaction_and_sql_input_safety(self):
        from postgrest.exceptions import APIError
        with self.assertRaises(APIError):
            self.client.table("app_users").insert([{"email":"same@example.test"},{"email":"same@example.test"}]).execute()
        self.assertEqual(self.client.table("app_users").select().execute().data,[])
        self.client.table("app_users").insert({"email":"x' OR 1=1 --"}).execute()
        self.assertEqual(self.client.table("app_users").select().eq("email","other").execute().data,[])
        with self.assertRaises(ValueError): self.client.table('app_users; DROP TABLE app_users')
        with self.assertRaises(ValueError): self.client.table("app_users").eq("id') OR 1=1 --","x")

    def test_vector_search_filters_private_and_uses_persisted_vectors(self):
        for name,visibility,vector in [("diabetes","public",[1.,0.]),("private","private",[1.,0.]),("other","public",[0.,1.])]:
            self.client.table("rag_chunks").insert({"source_path":name,"title":name,"content":name,"embedding":vector,"visibility":visibility}).execute()
        result = self.client.rpc("search_rag_chunks",{"query_text":"diabetes", "query_embedding":[1.,0.],"match_count":5,"match_threshold":.8}).execute().data
        self.assertEqual([r["source_path"] for r in result],["diabetes"])

    def test_incremental_embeddings_and_changed_text_clear_old_vector(self):
        from app.services.rag.chunks import RagChunk
        from app.services.rag.indexer import sync_rag_chunks
        chunk = RagChunk(source_path="test/source",source_type="symptoms",source_id="sym_test",chunk_type="entity_content",title="Test",content="Original",metadata={})
        with patch("app.services.rag.indexer.get_supabase_client",return_value=self.client), patch("app.services.rag.indexer.build_existing_admin_chunks",return_value=[chunk]), patch("app.services.rag.indexer._embed_chunks",return_value={"test/source":[1.,0.]}) as embed:
            self.assertEqual(sync_rag_chunks().embedded,1)
            self.assertEqual(sync_rag_chunks().skipped_unchanged,1)
            self.assertEqual(embed.call_count,1)
        from dataclasses import replace
        with patch("app.services.rag.indexer.get_supabase_client",return_value=self.client), patch("app.services.rag.indexer.build_existing_admin_chunks",return_value=[replace(chunk,content="Changed")]):
            self.assertEqual(sync_rag_chunks(embed=False).upserted,1)
        row = self.client.table("rag_chunks").select().execute().data[0]
        self.assertIsNone(row["embedding"])
        self.assertIsNone(row["embedding_updated_at"])


class ImportTests(unittest.TestCase):
    def test_all_source_documents_mapped_and_references_valid(self):
        tables, report = build_import(DATA)
        self.assertEqual(report["documents"],len([p for p in DATA.rglob("*.docx") if not p.name.startswith("~$")]))
        self.assertEqual(len({r["source_file"] for r in report["sources"]}),report["documents"])
        self.assertEqual(report["counts"]["symptoms"],14)
        self.assertEqual(report["counts"]["disease_symptoms"],14)
        self.assertEqual(report["counts"]["health_issues"],len([p for p in (DATA/"Health Issues").iterdir() if p.is_dir()]))
        self.assertEqual(tables["health_issues"][0]["questions"],[])
        self.assertTrue(tables["products"][0]["flags"]["educational_only"])
        symptoms = {r["id"] for r in tables["symptoms"]}
        self.assertTrue(all(r["symptom_id"] in symptoms for r in tables["disease_symptoms"]))
        self.assertEqual(len({r["symptom_id"] for r in tables["disease_symptoms"]}),14)
        for rows in tables.values():
            for row in rows:
                for doc in (row.get("content_json") or {}).get("documents",[]):
                    restored = " ".join(s["text"] for s in doc["sections"])
                    self.assertEqual(" ".join(restored.split())," ".join(doc["text"].split()))

    def test_idempotent_import_protects_edits_and_unrelated_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            client = LocalClient(Path(directory)/"data.sqlite3")
            self.assertEqual(import_documents(DATA,client)["changed_rows"],sum(build_import(DATA)[1]["counts"].values()))
            self.assertEqual(import_documents(DATA,client)["changed_rows"],0)
            client.table("app_users").insert({"email":"preserve@example.test"}).execute()
            client.table("symptoms").update({"name":"Edited by admin"}).eq("id","sym_weight_gain").execute()
            with self.assertRaises(ValueError): import_documents(DATA,client)
            self.assertEqual(import_documents(DATA,client,replace=True)["changed_rows"],1)
            self.assertEqual(len(client.table("app_users").select().execute().data),1)

    def test_child_chunks_preserve_short_tail_and_boundary_words(self):
        from app.services.rag.chunks import _child_chunks_for_content
        text = " ".join(f"word{i}" for i in range(510)) + " ENDMARKER"
        chunks = _child_chunks_for_content(text)
        self.assertTrue(all(len(chunk)<=1400 for chunk in chunks))
        self.assertTrue(chunks[-1].endswith("ENDMARKER"))
        words = set(" ".join(chunks).split())
        self.assertTrue(set(text.split()) <= words)


class ApiTests(unittest.TestCase):
    def test_guest_entry_has_separate_owned_sessions_and_csrf(self):
        from fastapi.testclient import TestClient
        from app.main import app
        from app.core.rate_limit import limiter
        limiter.reset()
        first, second = TestClient(app), TestClient(app)
        origin = {"Origin": "http://localhost:8081"}
        a = first.post("/api/v1/auth/guest", headers=origin)
        b = second.post("/api/v1/auth/guest", headers=origin)
        self.assertEqual(a.status_code, 200, a.text)
        self.assertEqual(b.status_code, 200, b.text)
        self.assertNotEqual(a.json()["user"]["id"], b.json()["user"]["id"])
        self.assertTrue(a.json()["user"]["is_guest"])
        self.assertIsNone(a.json()["user"]["email"])
        self.assertTrue(any("HttpOnly" in v for v in a.headers.get_list("set-cookie") if v.startswith("tih_session=")))
        headers = {**origin, "X-CSRF-Token": first.cookies.get("tih_csrf")}
        repeat = first.post("/api/v1/auth/guest", headers=headers)
        self.assertEqual(repeat.json()["user"]["id"], a.json()["user"]["id"])
        denied = first.post("/api/v1/chat/message", json={"session_id":"guest-owned", "message":"hello"})
        self.assertEqual(denied.status_code, 403)
        message = first.post("/api/v1/chat/message", json={"session_id":"guest-owned", "message":"hello"}, headers=headers)
        self.assertEqual(message.status_code, 200, message.text)
        self.assertEqual(first.get("/api/v1/chat/history/guest-owned").status_code, 200)
        self.assertIn(second.get("/api/v1/chat/history/guest-owned").status_code, (403, 404))
        self.assertEqual(first.get("/admin/dashboard-data").status_code, 403)
        self.assertEqual(first.post("/api/v1/auth/logout", headers=headers).status_code, 204)
        self.assertEqual(first.get("/api/v1/auth/me").status_code, 401)

    def test_guest_entry_rejects_nonlocal_modes_and_cross_site_origins(self):
        from fastapi.testclient import TestClient
        from app.main import app
        from app.core.config import get_settings
        from app.core.rate_limit import limiter
        limiter.reset()
        client = TestClient(app)
        settings = get_settings()
        for field, value in (("APP_ENV", "production"), ("DATABASE_BACKEND", "supabase"), ("AUTH_LOCAL_GUEST_ENABLED", False)):
            with patch.object(settings, field, value):
                self.assertEqual(client.post("/api/v1/auth/guest").status_code, 404)
        for origin in ("https://untrusted.example", "null", "http://localhost.untrusted.example:8081", "http://["):
            self.assertEqual(client.post("/api/v1/auth/guest", headers={"Origin":origin}).status_code, 403)
        self.assertEqual(client.post("/api/v1/auth/guest", headers={"Sec-Fetch-Site":"cross-site"}).status_code, 403)

    def test_guest_entry_preserves_an_existing_password_account(self):
        from fastapi.testclient import TestClient
        from app.main import app
        from app.core.rate_limit import limiter
        limiter.reset()
        client = TestClient(app)
        account = client.post("/api/v1/auth/register", json={"email":"guest-preserve@example.test", "password":"long-test-password", "name":"Existing Account"})
        self.assertEqual(account.status_code, 201, account.text)
        headers = {"X-CSRF-Token":client.cookies.get("tih_csrf")}
        response = client.post("/api/v1/auth/guest", headers=headers)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["user"]["id"], account.json()["user"]["id"])
        self.assertFalse(response.json()["user"]["is_guest"])

    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from app.core.database import get_supabase_client
        from app.main import app
        import_documents(DATA,get_supabase_client())
        cls.no_supabase = patch("app.core.database.create_client",side_effect=AssertionError("Unexpected Supabase call"))
        cls.no_supabase.start()
        cls.api = TestClient(app)
        cls.api.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.api.__exit__(None,None,None)
        cls.no_supabase.stop()

    def test_authenticated_catalog_admin_csrf_and_session_isolation(self):
        from app.core.config import get_settings
        from app.core.database import get_supabase_client
        register = self.api.post("/api/v1/auth/register",json={"email":"admin@example.test","password":"long-test-password","name":"Test Admin"})
        self.assertEqual(register.status_code,201,register.text)
        uid = register.json()["user"]["id"]
        get_settings().ADMIN_ALLOWED_USER_IDS = uid
        self.assertEqual(self.api.get("/health/db").json()["categories_count"],build_import(DATA)[1]["counts"]["categories"])
        self.assertEqual(self.api.get("/api/v1/auth/me").json()["user"]["id"],uid)
        for table in ("health-issues","symptoms","products","categories"):
            response = self.api.get("/admin/"+table)
            self.assertEqual(response.status_code,200,response.text)
            self.assertTrue(response.json())
        detail = self.api.get("/admin/health-issues/dis_diabetes_type_2")
        self.assertEqual(detail.status_code,200,detail.text)
        self.assertEqual(len(detail.json()["related_symptoms"]),14)
        dashboard = self.api.get("/admin/dashboard-data")
        self.assertEqual(dashboard.status_code,200,dashboard.text)
        self.assertEqual(dashboard.json()["symptoms"]["count"],14)
        # Cookie-authenticated mutations must still require CSRF.
        denied = self.api.post("/admin/categories",json={"name":"Test category"})
        self.assertEqual(denied.status_code,403,denied.text)
        token = self.api.cookies.get("tih_csrf")
        headers = {"X-CSRF-Token":token}
        created = self.api.post("/admin/categories",json={"name":"Test category"},headers=headers)
        self.assertEqual(created.status_code,201,created.text)
        deleted = self.api.delete("/admin/categories/"+created.json()["id"],headers=headers)
        self.assertIn(deleted.status_code,(200,204),deleted.text)
        get_supabase_client().table("chat_sessions").insert({"session_id":"someone-elses","user_id":"other-user"}).execute()
        history = self.api.get("/api/v1/chat/history/someone-elses")
        self.assertIn(history.status_code,(403,404),history.text)
        greeting = self.api.post("/api/v1/chat/message",json={"session_id":"local-test","message":"hello"},headers=headers)
        self.assertEqual(greeting.status_code,200,greeting.text)
        logout = self.api.post("/api/v1/auth/logout",headers=headers)
        self.assertEqual(logout.status_code,204,logout.text)
        self.assertEqual(self.api.get("/admin/dashboard-data").status_code,401)
        wrong = self.api.post("/api/v1/auth/login",json={"email":"admin@example.test","password":"wrong-password"})
        self.assertEqual(wrong.status_code,401)
        login = self.api.post("/api/v1/auth/login",json={"email":"admin@example.test","password":"long-test-password"})
        self.assertEqual(login.status_code,200,login.text)
        # Non-admins cannot reach content management even if they know the URL.
        get_settings().ADMIN_ALLOWED_USER_IDS = ""
        self.assertEqual(self.api.get("/admin/dashboard-data").status_code,403)

    def test_retrieval_and_image_path_boundaries(self):
        from app.services.rag.retrieval import search_rag_chunks_multi_query
        results = search_rag_chunks_multi_query(["type 2 diabetes blood glucose", "berberine"])
        self.assertTrue(results)
        self.assertTrue(any("diabetes" in r.content.lower() or "berberine" in r.content.lower() for r in results))
        from app.services.rag.retrieval import search_local_rag_chunks
        self.assertEqual(search_local_rag_chunks(["zxqvbnmzzunmatched"]),[])
        self.assertEqual(self.api.get("/local-files/unknown/file.png").status_code,404)
        from app.core.local_files import image_path, save_image
        with self.assertRaises(ValueError): image_path("food-images","../secret.env")
        with self.assertRaises(ValueError): save_image("food-images","fake.png",b"not an image","image/png")
        data = b"\x89PNG\r\n\x1a\n" + b"local-test"
        url = save_image("food-images","test.png",data,"image/png")
        self.assertEqual(self.api.get(url).content,data)

    def test_qa_uses_local_context_and_returns_source_citations(self):
        from app.services.rag.qa import answer_basic_question, RagQueryPlan
        from unittest.mock import MagicMock
        from types import SimpleNamespace
        fake = MagicMock()
        fake.chat.completions.create.return_value = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="Answer from the local documents [1]."))])
        plan = RagQueryPlan(standalone_question="type 2 diabetes",search_queries=["type 2 diabetes"],answer_focus="overview")
        with patch("app.services.rag.qa.get_settings",return_value=SimpleNamespace(OPENAI_API_KEY="mock-key")), patch("app.services.rag.qa.build_query_plan",return_value=plan), patch("app.services.rag.qa._settings_client",return_value=fake):
            answer = answer_basic_question("type 2 diabetes",[])
        self.assertTrue(answer.citations)
        sent = fake.chat.completions.create.call_args.kwargs["messages"][1]["content"]
        self.assertIn("source_path:",sent)
        self.assertIn("Context chunks:",sent)
        self.assertIn("local documents",answer.answer)

    def test_guided_questionnaire_api_gates_preview_and_completes(self):
        from app.core.rate_limit import limiter
        from app.services.chat.session_manager import get_session_manager
        register=self.api.post("/api/v1/auth/register",json={"email":"intake@example.test","password":"long-test-password","name":"Intake User"})
        self.assertEqual(register.status_code,201,register.text)
        headers={"X-CSRF-Token":self.api.cookies.get("tih_csrf")}
        with patch.object(limiter,"enabled",False):
            first=self.api.post("/api/v1/chat/message",json={"session_id":"api-intake","message":"I have diabetes"},headers=headers)
            self.assertEqual(first.status_code,200,first.text)
            self.assertIn("Question 1 of 20",first.json()["message"])
            preview=self.api.get("/api/v1/chat/prescription/api-intake")
            self.assertFalse(preview.json()["ready"])
            for index in range(20):
                if index==5: get_session_manager()._cache.pop("api-intake",None)
                answer="skip" if index<6 else "yes" if index==6 else "no"
                response=self.api.post("/api/v1/chat/message",json={"session_id":"api-intake","message":answer},headers=headers)
                self.assertEqual(response.status_code,200,response.text)
            self.assertIn("completed all 20",response.json()["message"])
            preview=self.api.get("/api/v1/chat/prescription/api-intake")
            self.assertEqual(preview.status_code,200,preview.text)
            self.assertTrue(preview.json()["ready"])
            self.assertTrue(preview.json()["review_required"])
            self.assertTrue(all(p["dosage"] is None for p in preview.json()["products"]))


if __name__ == "__main__": unittest.main()
