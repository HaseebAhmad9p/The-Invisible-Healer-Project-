"""Bounded one-question-at-a-time intake over the supplied entity graph.

General history prompts are authored intake questions, not attributed to the
Word files. Symptom checks and option references come from the local library.
Questionnaire progress lives in answers JSON, so normal session ownership and
database persistence apply without a parallel session store.
"""
from __future__ import annotations

import re
from ...orchestrator import get_orchestrator
from ...schemas.chat import ChatNormalResponse
from .health_issue_service import get_health_issue_service
from .intake_question_wording import question_text

STATE_KEY = "__guided_intake_v1"
YES = {"yes", "y", "true", "1", "i do", "yes i do"}
NO = {"no", "n", "false", "0", "i don t", "no i don t"}
UNKNOWN = {"not sure", "unsure", "unknown", "i don t know", "skip", "prefer not to say"}


def normalized(value):
    return " ".join("".join(c.lower() if c.isalnum() else " " for c in str(value or "")).split())


def intake_state(session):
    value = (session.get("answers") or {}).get(STATE_KEY)
    return value if isinstance(value, dict) and value.get("version") == 1 else None


def reported_entity(message, *, explicit=False):
    text = normalized(message)
    if not text: return None
    informational = ("what is ", "what are ", "tell me about ", "explain ", "how does ", "why does ")
    if not explicit and text.startswith(informational): return None
    prefixes = ("i have ", "i am having ", "i ve been diagnosed with ", "i was diagnosed with ",
                "i suffer from ", "i am experiencing ", "i feel ", "my problem is ", "my symptom is ")
    if any(phrase in text for phrase in ("do not have", "don t have", "never had")) and not explicit: return None
    orch = get_orchestrator()
    matches = []
    for table, aliases in (("health_issues", "aliases"), ("symptoms", "synonyms")):
        for row in orch.get_dataset(table):
            names = [normalized(row.get("name")), *(normalized(a) for a in row.get(aliases) or [])]
            if table == "health_issues" and normalized(row.get("name")).startswith("diabetes "):
                names.append("diabetes")
            for name in names:
                if not name: continue
                if text == name or ((explicit or text.startswith(prefixes)) and f" {name} " in f" {text} "):
                    matches.append((len(name), table, row))
    if matches:
        _,table,row = max(matches,key=lambda item:(item[1] == "health_issues", item[0]))
        return table,row
    # Existing health issue resolver supports shorter supplied aliases such as
    # 'diabetes' for the single imported Type 2 record. Never use it to infer a
    # disease from an unreported symptom.
    if explicit or text.startswith(prefixes):
        issue = get_health_issue_service().search(message)
        if issue and any(word in normalized(issue.get("name")).split() for word in text.split() if word not in {"type", "i", "have"}):
            return "health_issues",issue
    return None


def _general_questions(name):
    # History fields follow standard appointment/medication-review information;
    # they are not represented as clinically validated diagnostic questions.
    return [
        ("age", "What is your age?"),
        ("medicines", "Which medicines or supplements are you currently taking?"),
        ("allergies", "What medicine or ingredient allergies have you had?"),
        ("pregnancy", "Is pregnancy or breastfeeding relevant to your care?"),
        ("duration", f"How long have you had {name}?"),
        ("diagnosis", f"Has a clinician assessed or diagnosed your {name}?"),
        ("frequency", f"How often do you experience {name}?"),
        ("severity", f"How severe is {name} for you on a scale from 0 to 10?"),
        ("change", f"How has {name} changed since it started?"),
        ("triggers", f"What seems to bring on or worsen {name}?"),
        ("relief", f"What have you tried that has helped {name}?"),
        ("impact", f"How is {name} affecting your usual daily activities?"),
        ("conditions", "What other diagnosed health conditions do you have?"),
        ("other_symptoms", "What other symptoms are you experiencing?"),
        ("prior_reactions", "Have any previous treatments caused problems for you?"),
    ]


def build_plan(table, entity, reported_concern=""):
    general = _general_questions(entity["name"])
    checks = []
    if table == "health_issues":
        sources = (entity.get("content_json") or {}).get("intake_question_sources") or {}
        for question in entity.get("questions") or []:
            if question.get("type") != "yes_no" or not question.get("text"): continue
            checks.append({"id":question["id"],"text":question["text"],"type":"yes_no","origin":"document_question",
                           "source_path":f"health_issues/{entity['id']}/questions/{question['id']}","source_file":sources.get(question["id"])})
        orch = get_orchestrator()
        symptoms = {r["id"]:r for r in orch.get_dataset("symptoms")}
        report = f" {normalized(reported_concern)} "
        def relevance(link):
            symptom = symptoms.get(link.get("symptom_id"), {})
            names = [symptom.get("name", ""), *(symptom.get("synonyms") or [])]
            mentioned = any(normalized(name) and f" {normalized(name)} " in report for name in names)
            return (not mentioned, symptom.get("baseline_priority") or 999)
        links = sorted([r for r in orch.get_dataset("disease_symptoms") if r.get("disease_id") == entity["id"]], key=relevance)
        for link in links[:max(0,14-len(checks))]:
            symptom = symptoms.get(link.get("symptom_id"))
            if not symptom: continue
            checks.append({"id":"symptom_"+symptom["id"],"text":f"Are you currently experiencing {symptom['name']}?",
                           "type":"yes_no", "symptom_id":symptom["id"], "origin":"document_relationship",
                           "source_path":f"health_issues/{entity['id']}/symptoms/{symptom['id']}"})
    else:
        orch = get_orchestrator()
        issue_ids = list(dict.fromkeys(link.get("disease_id") for link in orch.get_dataset("disease_symptoms") if link.get("symptom_id") == entity["id"]))
        for iid in issue_ids[:4]:
            issue = orch.get_by_id("health_issues",iid)
            if issue:
                checks.append({"id":"condition_history_"+iid,"text":f"Has a clinician diagnosed you with {issue['name']}?",
                               "type":"yes_no","health_issue_id":iid,"origin":"document_relationship",
                               "source_path":f"health_issues/{iid}/symptoms/{entity['id']}"})
    checks = checks[:14]
    count_general = max(6, 15-len(checks))
    background = [{"id":key,"text":text,"type":"free_text","origin":"general_intake"}
                  for key,text in general[:count_general]]
    if table == "health_issues":
        questions = background[:1] + checks + background[1:]
    else:
        focus_ids = {"duration", "frequency", "severity", "change", "triggers", "relief", "impact"}
        focused = [q for q in background if q["id"] in focus_ids]
        for question in focused:
            question.update(context_symptom_id=entity["id"], origin="symptom_context", source_path=f"symptoms/{entity['id']}/intake")
        questions = background[:1] + focused + checks + [q for q in background[1:] if q["id"] not in focus_ids]
    if not 10 <= len(questions) <= 20: raise ValueError("Intake question count must be 10–20")
    return {"version":1,"entity_table":table,"entity_id":entity["id"],"entity_name":entity["name"],
            "questions":questions,"responses":[],"status":"asking","options":[],"reported_concern":reported_concern[:4000],
            "question_order_version":2}


def _upgrade_pending_order(state):
    """Improve saved v1 interviews only after accepting their displayed answer."""
    if state.get("question_order_version") == 2:
        return
    index = len(state["responses"])
    pending = state["questions"][index:]
    if state["entity_table"] == "health_issues":
        focused = [q for q in pending if q.get("symptom_id") or q.get("origin") == "document_question"]
    else:
        focused = [q for q in pending if q["id"] in {"duration", "frequency", "severity", "change", "triggers", "relief", "impact"}]
        for question in focused:
            question.update(context_symptom_id=state["entity_id"], origin="symptom_context", source_path=f"symptoms/{state['entity_id']}/intake")
    focused_ids = {q["id"] for q in focused}
    state["questions"][index:] = focused + [q for q in pending if q["id"] not in focused_ids]
    state["question_order_version"] = 2


def question_response(state, *, invalid=False):
    index = len(state["responses"])
    question = state["questions"][index]
    wording = question_text(state, question)
    prefix = "Please answer Yes, No, or Not sure.\n\n" if invalid else ""
    options = "\n\nYes / No / Not sure" if question["type"] == "yes_no" else "\n\nYou can say 'skip' if you prefer."
    return ChatNormalResponse(mode="normal",message=f"{prefix}**Question {index+1} of {len(state['questions'])}**\n\n{wording}{options}",
                              followup_suggestions=["Yes", "No", "Not sure"] if question["type"] == "yes_no" else [])


def _connect_diagnosed_symptoms(state, issue_id):
    """Use optional future slots for related checks only after reported diagnosis."""
    orch = get_orchestrator()
    next_index = len(state["responses"])
    known = {q.get("symptom_id") for q in state["questions"]} | {state["entity_id"]}
    related = []
    for link in orch.get_dataset("disease_symptoms"):
        if link.get("disease_id") != issue_id or link.get("symptom_id") in known:
            continue
        symptom = orch.get_by_id("symptoms", link.get("symptom_id"))
        if symptom:
            known.add(symptom["id"])
            related.append({"id":"symptom_"+symptom["id"], "text":f"Are you currently experiencing {symptom['name']}?",
                            "type":"yes_no", "symptom_id":symptom["id"], "origin":"document_relationship",
                            "source_path":f"health_issues/{issue_id}/symptoms/{symptom['id']}"})
    optional = {"diagnosis", "conditions", "other_symptoms"}
    for index in range(next_index, len(state["questions"])):
        if related and state["questions"][index]["id"] in optional:
            state["questions"][index] = related.pop(0)


def _working_copy_options(issue, confirmed_ids):
    """Keep literal per-symptom references; never convert draft dose prose to a dose rule."""
    from ..local_import import PRIORITY
    docs = (issue.get("content_json") or {}).get("documents") or []
    doc = next((d for d in docs if d.get("title") == "Complete - Diabetes working copy"),None)
    if not doc: return []
    # Priority numbers in this specific supplied file align with its symptom
    # names; match names as well so a later reordering cannot silently relink.
    blocks = re.split(r"(?m)^P(\d+)\s*[–—-]\s*",doc["text"])
    items = []
    for i in range(1,len(blocks)-1,2):
        priority = int(blocks[i])
        if priority >= len(PRIORITY): continue
        label,_,body = blocks[i+1].partition("\n")
        canonical = PRIORITY[priority]
        if normalized(label) != normalized(canonical) and not (canonical == "high blood pressure" and normalized(label) == "high bp"):
            continue
        from ..local_import import slug
        sid = "sym_"+slug(canonical)
        if sid not in confirmed_ids or "Recommendation:" not in body: continue
        raw = body.split("Recommendation:",1)[1].split("Source links",1)[0]
        for paragraph in raw.split("\n\n"):
            for line in paragraph.splitlines():
                line = line.strip()
                if not line or line.startswith("(") or len(line)>170: continue
                name = re.sub(r"\([^)]*(?:capsules?|daily|times|empty stomach|massage)[^)]*\)","",line,flags=re.I).strip()
                if not name or name.lower().startswith(("type ii diabetes", "questions", "overview")): continue
                from ..rag.chunks import _slugify
                items.append({"name":name,"symptom_id":sid,"source_file":doc["source_file"],"source_path":f"health_issues/{issue['id']}/documents/{_slugify(doc['source_file'])}/001", "dose":None,"review_required":True})
    return items


def documented_options(state):
    orch = get_orchestrator()
    confirmed = {r["symptom_id"] for r in state["responses"] if r.get("symptom_id") and r.get("value") == "yes"}
    if state["entity_table"] == "symptoms": confirmed.add(state["entity_id"])
    products = {p["id"]:p for p in orch.get_dataset("products")}
    options = []
    def add_product(pid, source_path, symptom_id=None):
        product = products.get(pid)
        if product:
            options.append({"id":pid,"name":product["name"],"symptom_id":symptom_id,"source_path":source_path,"dose":None,"review_required":True})
    if state["entity_table"] == "health_issues":
        issue = orch.get_by_id("health_issues",state["entity_id"]) or {}
        configured_refs = (issue.get("content_json") or {}).get("documented_question_options") or {}
        for answer in state["responses"]:
            if answer.get("value") == "yes":
                for ref in configured_refs.get(answer.get("question_id"),[]):
                    from ..rag.chunks import _slugify
                    options.append({**ref,"dose":None,"review_required":True,"source_path":f"health_issues/{issue['id']}/documents/{_slugify(ref['source_file'])}/001"})
        for pid in issue.get("baseline_product_ids") or []: add_product(pid,f"health_issues/{issue.get('id')}/baseline_products/{pid}")
        options += _working_copy_options(issue,confirmed)
        links = [r for r in orch.get_dataset("disease_symptoms") if r.get("disease_id") == state["entity_id"] and r.get("symptom_id") in confirmed]
        for link in links:
            for doc in link.get("doc_ingredient_chunks") or []:
                add_product(doc.get("product_id"),f"health_issues/{state['entity_id']}/symptoms/{link['symptom_id']}",link["symptom_id"])
    else:
        # A symptom alone does not establish its linked disease. Apply a
        # disease-context source only after the person reports that diagnosis.
        for answer in state["responses"]:
            if answer.get("health_issue_id") and answer.get("value") == "yes":
                issue = orch.get_by_id("health_issues",answer["health_issue_id"]) or {}
                options += _working_copy_options(issue,confirmed)
    for symptom in orch.get_dataset("symptoms"):
        if symptom["id"] not in confirmed: continue
        for link in symptom.get("linked_products") or []: add_product(link.get("product_id"),f"symptoms/{symptom['id']}/products/{link.get('product_id')}",symptom["id"])
    unique = {}
    for option in options:
        key = normalized(option["name"])
        if key not in unique: unique[key] = {**option,"matched_symptom_ids":[]}
        sid = option.get("symptom_id")
        if sid and sid not in unique[key]["matched_symptom_ids"]: unique[key]["matched_symptom_ids"].append(sid)
    return list(unique.values())


def completion_response(state):
    confirmed = [r for r in state["responses"] if r.get("symptom_id") and r.get("value") == "yes"]
    lines = [f"You have completed all {len(state['questions'])} questions for **{state['entity_name']}**."]
    if state["entity_table"] == "health_issues": lines.append(f"You confirmed {len(confirmed)} of the associated symptoms asked about.")
    lines.append("\n**Documented options for clinician or pharmacist review**")
    if state["options"]:
        for option in state["options"]: lines.append(f"- {option['name']}")
    else: lines.append("The supplied library does not contain a documented medicine option for the answers you provided.")
    lines.append("\nThese are source references, not a prescription. The documents do not provide a validated rule for changing your dose based on the number of symptoms. Product strength, interactions and your history need clinician/pharmacist review before treatment or dose changes.")
    return ChatNormalResponse(mode="normal",message="\n".join(lines),citations=[{"title":o["name"],"source_path":o["source_path"],"source_type":state["entity_table"],"source_id":state["entity_id"],"chunk_type":"documented_option"} for o in state["options"][:5]] or None)


def handle_guided_intake(session, message, *, explicit=False):
    state = intake_state(session)
    text = normalized(message)
    if text in {"reset", "start over", "restart questionnaire"} and state:
        session["answers"].pop(STATE_KEY,None)
        session.update(case=None,case_1_track=None,state="initial")
        return ChatNormalResponse(mode="normal",message="Questionnaire reset. Tell me the disease or symptom you want help with.")
    if state and state["status"] == "asking":
        question = state["questions"][len(state["responses"])]
        if question["type"] == "yes_no":
            value = "yes" if text in YES else "no" if text in NO else "unknown" if text in UNKNOWN else None
            if value is None: return question_response(state,invalid=True)
        else:
            if text.startswith(("why are you asking", "what do you mean", "can you explain")):
                return ChatNormalResponse(mode="normal",message="This collects background for review; it does not diagnose or prescribe.\n\n"+question_response(state).message)
            if question["id"] in {"age", "severity"} and text not in UNKNOWN:
                maximum = 130 if question["id"] == "age" else 10
                try:
                    number = float(message.strip())
                    if not 0 <= number <= maximum: raise ValueError
                except ValueError:
                    return ChatNormalResponse(mode="normal",message=f"Please enter a number from 0 to {maximum}, or say 'skip'.\n\n"+question_response(state).message)
            value = "unknown" if text in UNKNOWN else message[:4000]
        state["responses"].append({"question_id":question["id"],"question":question.get("display_text") or question["text"],"value":value,
                                   "symptom_id":question.get("symptom_id"),"context_symptom_id":question.get("context_symptom_id"),
                                   "health_issue_id":question.get("health_issue_id"),"origin":question["origin"]})
        _upgrade_pending_order(state)
        if state["entity_table"] == "symptoms" and question.get("health_issue_id") and value == "yes":
            _connect_diagnosed_symptoms(state, question["health_issue_id"])
        # Reuse the existing duration slot to follow a confirmed symptom;
        # do not grow the interview or treat free text as a diagnosis.
        if question.get("symptom_id") and value == "yes":
            next_index = len(state["responses"])
            pending_duration = next((i for i in range(next_index, len(state["questions"])) if state["questions"][i]["id"] == "duration"), None)
            symptom = get_orchestrator().get_by_id("symptoms", question["symptom_id"])
            if pending_duration is not None and symptom:
                followup = state["questions"].pop(pending_duration)
                followup.update(text=f"How long have you been experiencing {symptom['name']}?",
                                context_symptom_id=symptom["id"], origin="symptom_followup", source_path=question.get("source_path"))
                followup.pop("display_text", None)
                state["questions"].insert(next_index, followup)
        if len(state["responses"]) < len(state["questions"]): return question_response(state)
        state["options"] = documented_options(state)
        state["status"] = "completed"
        session["state"] = "intake_completed"
        return completion_response(state)
    entity = reported_entity(message,explicit=explicit)
    if entity is None: return None
    table,row = entity
    state = build_plan(table,row,message)
    for key in ("health_issue_id","health_issue","symptom_id","symptom","derived_health_issue","derived_from_symptom_id"):
        session.pop(key,None)
    session["confirmed_symptoms"] = []
    session["symptoms_to_check"] = []
    session.setdefault("answers",{})[STATE_KEY] = state
    session.update(case=1,case_1_track="health_issue" if table == "health_issues" else "symptom",state="asking_guided_intake")
    session["health_issue_id" if table == "health_issues" else "symptom_id"] = row["id"]
    session["health_issue" if table == "health_issues" else "symptom"] = row
    return question_response(state)
