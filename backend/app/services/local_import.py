"""Deterministic DOCX import; no LLM calls or invented clinical fields."""
from __future__ import annotations

from collections import defaultdict
import hashlib
from html import escape
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W = "{" + NS["w"] + "}"
ISSUE_ID = "dis_diabetes_type_2"
GLUCOSE = "cat_glucose_homeostasis_system"
SYMPTOM_ALIASES = {
    "excess urine": ["frequent urination", "polyuria", "excessive urination"],
    "often thirsty": ["excessive thirst", "polydipsia"],
    "inflammation": ["chronic inflammation and muscular pain"],
    "cold feet & hands": ["cold hands and feet", "peripheral cold sensation"],
    "slow healing of wounds": ["slow wound healing", "delayed wound healing"],
    "high blood pressure": ["high bp", "hypertension"],
    "underactive thyroid": ["hypothyroidism"],
    "fatty liver": ["nafld", "masld"],
    "neuropathy": ["peripheral neuropathy", "autonomic neuropathy"],
}
PRIORITY = ["excess urine", "often thirsty", "weight gain", "inflammation", "stress and anxiety",
            "high blood pressure", "slow healing of wounds", "cold feet & hands", "blurred vision",
            "neuropathy", "constipation", "underactive thyroid", "fatty liver", "sleep apnea"]


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_")


def read_docx(path: Path, root: Path) -> dict:
    # Only read Word XML; embedded files/macros are never extracted or executed.
    with ZipFile(path) as archive:
        if sum(info.file_size for info in archive.infolist()) > 32 * 1024 * 1024:
            raise ValueError(f"DOCX exceeds import size limit: {path.name}")
        xml = archive.read("word/document.xml")
        if b"<!DOCTYPE" in xml or b"<!ENTITY" in xml:
            raise ValueError("DTD/entity declarations are not accepted")
        body = ET.fromstring(xml).find("w:body", NS)
        blocks, sections, current = [], [], None
        def paragraph(node):
            return "".join((part.text or "") if part.tag == W+"t" else "\t" if part.tag == W+"tab" else "\n"
                           for part in node.iter() if part.tag in {W+"t", W+"tab", W+"br"}).strip()
        for element in body:
            if element.tag == W+"p":
                text = paragraph(element)
                style = element.find("w:pPr/w:pStyle", NS)
                is_heading = style is not None and style.get(W+"val", "").lower().startswith(("heading", "title"))
            elif element.tag == W+"tbl":
                rows = []
                for row in element.findall("w:tr", NS):
                    rows.append(" | ".join(" / ".join(paragraph(p) for p in cell.findall(".//w:p", NS)) for cell in row.findall("w:tc", NS)))
                text, is_heading = "\n".join(rows), False
            else:
                continue
            if not text: continue
            blocks.append(text)
            if current is None or is_heading:
                current = {"title": text if is_heading else path.stem, "parts": []}
                sections.append(current)
            current["parts"].append(text)
        # Preserve hyperlink destinations (Word may display only a citation label).
        links = []
        if "word/_rels/document.xml.rels" in archive.namelist():
            rels_xml = archive.read("word/_rels/document.xml.rels")
            if b"<!DOCTYPE" in rels_xml or b"<!ENTITY" in rels_xml: raise ValueError("Invalid relationships XML")
            for rel in ET.fromstring(rels_xml):
                target = rel.get("Target", "")
                if rel.get("Type", "").endswith("/hyperlink") and target.startswith(("https://", "http://")):
                    if target not in links: links.append(target)
        if links:
            text = "Source links\n" + "\n".join(links)
            blocks.append(text)
            sections.append({"title": "Source links", "parts": [text]})
    if not blocks: raise ValueError(f"Empty document: {path}")
    return {"source_file": path.relative_to(root).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "title": path.stem, "text": "\n\n".join(blocks),
            "sections": [{"title": s["title"], "text": "\n\n".join(s["parts"])} for s in sections]}


def _content(documents):
    return {"content_text": "\n\n".join(d["title"]+"\n\n"+d["text"] for d in documents),
            "content_html": "".join("<h2>"+escape(d["title"])+"</h2>" + "".join("<p>"+escape(p)+"</p>" for p in d["text"].split("\n\n")) for d in documents),
            "content_json": {"importer": "local-docx-v1", "documents": documents}}


def _overview(documents):
    basic = sorted(documents, key=lambda d: ("detailed" in d["title"].lower(), len(d["text"])))
    paragraphs = basic[0]["text"].split("\n\n")
    return next((p for p in paragraphs if len(p) > 160), basic[0]["text"])[:2500]


def build_import(root: Path):
    root = root.resolve()
    documents = [read_docx(p, root) for p in sorted(root.rglob("*.docx")) if not p.name.startswith("~$")]
    if not documents: raise ValueError("No DOCX files found in data directory")
    groups = defaultdict(list)
    for doc in documents:
        parts = Path(doc["source_file"]).parts
        groups[(parts[0].lower(), parts[1].strip())].append(doc)
    tables = defaultdict(list)
    manifest, gaps = [], []
    def record(table, row, docs):
        tables[table].append({**row, **({} if table == "disease_symptoms" else {"version": 1})})
        for doc in docs: manifest.append({"source_file":doc["source_file"], "sha256":doc["sha256"], "table":table, "id":row["id"]})
    for (kind,name), docs in groups.items():
        if kind in {"catagory", "category", "categories"}:
            record("categories", {"id":"cat_"+slug(name), "name":name, "description":_overview(docs), "status":"active", **_content(docs)}, docs)
    category_ids = {r["id"] for r in tables["categories"]}
    if GLUCOSE not in category_ids: raise ValueError("Glucose Homeostasis System category missing")
    symptoms = {}
    for (kind,name), docs in groups.items():
        if kind != "symptoms": continue
        sid = "sym_"+slug(name)
        category = "cat_digestive_system" if name.lower() in {"constipation", "fatty liver"} else "cat_endocrine_system" if name.lower() == "underactive thyroid" else GLUCOSE
        priority = PRIORITY.index(name.lower())+1 if name.lower() in PRIORITY else None
        row = {"id":sid, "name":name, "overview":_overview(docs), "category_id":category,
               "synonyms":SYMPTOM_ALIASES.get(name.lower(), []), "patient_phrases":[], "baseline_priority":priority,
               "linked_products":[], "linked_remedies":[], **_content(docs)}
        record("symptoms", row, docs)
        symptoms[name.lower()] = row
    issue_docs = groups.get(("health issues", "Diabetes Type 2"), [])
    if not issue_docs: raise ValueError("Diabetes Type 2 folder missing")
    baseline = [d for d in issue_docs if "Baseline Product" in d["source_file"]]
    product_id = "prod_blood_sugar_balance"
    ingredients = [{"ingredient": d["title"], "amount":"", "doc_text":d["text"]} for d in baseline]
    if baseline:
        record("products", {"id":product_id, "name":"Blood Sugar Balance", "category_id":GLUCOSE,
               "formulation":[{"ingredient":i["ingredient"], "amount":""} for i in ingredients],
               "flags":{"educational_only":True, "rx_reference":False}, "warnings":[], "image_urls":[],
               "linked_symptoms":[], **_content(baseline)}, baseline)
        gaps.append("Blood Sugar Balance ingredient amounts and verified product dosage are absent; left blank and educational_only=true.")
    relation_docs = []
    general_docs = []
    relaxant_docs = [d for d in issue_docs if Path(d["source_file"]).stem == "Symp _-_Prod - Relaxant"]
    relaxant_ingredients = []
    if relaxant_docs:
        ingredient_names = ["Hypericum perforatum (St. John’s Wort)", "Passiflora incarnata (Passionflower)",
                            "Rhodiola rosea (Rhodiola)", "Valeriana officinalis (Valerian)",
                            "Withania somnifera (Ashwagandha)", "Lavandula angustifolia Extract (10:1)",
                            "Lemon Balm Powder (Melissa officinalis)"]
        text = relaxant_docs[0]["text"]
        positions = [(name,text.index(name)) for name in ingredient_names]
        for index,(name,start) in enumerate(positions):
            end = positions[index+1][1] if index+1 < len(positions) else len(text)
            relaxant_ingredients.append({"ingredient":name,"amount":"","doc_text":text[start:end].strip()})
        symptom = symptoms["excess urine"]
        record("products", {"id":"prod_relaxant", "name":"Relaxant", "category_id":GLUCOSE,
               "formulation":[{"ingredient":i["ingredient"],"amount":""} for i in relaxant_ingredients],
               "flags":{"educational_only":True,"rx_reference":False}, "warnings":[], "image_urls":[],
               "linked_symptoms":[{"symptom_id":symptom["id"],"doc_text":text,"ingredient_docs":relaxant_ingredients}],
               **_content(relaxant_docs)}, relaxant_docs)
        symptom["linked_products"] = [{"product_id":"prod_relaxant", "doc_text":text, "ingredient_docs":relaxant_ingredients}]
        # record() creates the stored row separately from the routing lookup.
        next(r for r in tables["symptoms"] if r["id"] == symptom["id"])["linked_products"] = symptom["linked_products"]
        gaps.append("Relaxant source ingredient claims are unverified; amounts and dosage left blank, educational_only=true.")
    for doc in issue_docs:
        if doc in baseline or doc in relaxant_docs: continue
        if "Diabetes _-_ Symptoms" in doc["source_file"]:
            filename = Path(doc["source_file"]).stem.lower()
            match = next((sym for name,sym in symptoms.items() if any(term in filename for term in [name, *SYMPTOM_ALIASES.get(name, [])])), None)
            if match and not filename.startswith("symp"):
                relation_docs.append((match,doc))
                continue
        general_docs.append(doc)
    for sym,doc in relation_docs:
        ingredient_links = [{"product_id":"prod_relaxant","ingredients":relaxant_ingredients}] if sym["id"] == "sym_excess_urine" and relaxant_ingredients else []
        record("disease_symptoms", {"id":"link_"+slug(sym["id"]), "disease_id":ISSUE_ID, "symptom_id":sym["id"],
               "weight":.5, "is_hallmark":False, "typical":"common", "doc_hi_sym_text":doc["text"],
               "doc_hi_sym_html":"<p>"+escape(doc["text"])+"</p>", "doc_ingredient_chunks":ingredient_links, "doc_remedy_chunks":[]}, [doc])
    record("health_issues", {"id":ISSUE_ID, "name":"Diabetes Type 2", "category_id":GLUCOSE,
           "overview":_overview([d for d in general_docs if "Overview" in d["source_file"]] or general_docs),
           "category_doc_text":next(r["content_text"] for r in tables["categories"] if r["id"] == GLUCOSE),
           "aliases":["Type II Diabetes", "T2DM", "Diabetes Mellitus Type 2", "Adult-onset diabetes", "NIDDM", "High blood sugar", "Sugar disease"],
           "red_flag_ids":[], "baseline_product_ids":[product_id] if baseline else [], "baseline_remedy_ids":[],
           "baseline_product_docs":[{"product_id":product_id, "ingredient_chunks":ingredients}] if baseline else [],
           "baseline_remedy_docs":[], "questions":[], "status":"published", **_content(general_docs)}, general_docs)
    # Additional condition folders are imported as their own entities, never
    # silently discarded by the original diabetes-specific mapping.
    extra_groups = [(name,docs) for (kind,name),docs in groups.items() if kind == "health issues" and name != "Diabetes Type 2"]
    if extra_groups:
        record("categories", {"id":"cat_uncategorized","name":"Uncategorized", "description":"Imported health issues awaiting category selection.","status":"active"}, [])
    for name,docs in extra_groups:
        iid = "dis_"+slug(name)
        questions, question_sources, option_refs = [], {}, {}
        question_doc = next((d for d in docs if d["title"].lower() == "ai anxiety querstions"),None)
        if question_doc:
            for paragraph in question_doc["text"].split("\n\n"):
                text = paragraph.strip()
                if text.endswith("?") and len(text) < 500:
                    qid = "q"+str(len(questions)+1)
                    questions.append({"id":qid,"text":text,"type":"yes_no","order":len(questions)+1})
                    question_sources[qid] = question_doc["source_file"]
        content = _content(docs)
        content["content_json"]["intake_question_sources"] = question_sources
        # Preserve source mappings separately from prescriptions. Dose prose is
        # retained in original documents, not elevated to a patient dose rule.
        treatment = next((d for d in docs if d["title"].lower() == "ai anxiety querstions and treatment"),None)
        if treatment:
            blocks = treatment["text"].split("\n\n")
            for index,block in enumerate(blocks[:-1]):
                if not block.strip().endswith("?"): continue
                product_line = blocks[index+1].strip()
                if not product_line.startswith("Product:"): continue
                matched = next((q for q in questions if normalized_question(q["text"]) == normalized_question(block)),None)
                if not matched: continue
                raw_name = product_line.removeprefix("Product:").strip()
                label = raw_name.split("(",1)[0].strip()
                if label:
                    option_refs[matched["id"]] = [{"name":label,"source_file":treatment["source_file"],"dose":None,"review_required":True}]
        content["content_json"]["documented_question_options"] = option_refs
        aliases = ["anxiety", "stress"] if "anxiety" in name.lower() else ["high blood pressure", "high bp"] if name.lower() == "hypertension" else []
        narrative = [d for d in docs if "integrated" in d["title"].lower()] or docs
        record("health_issues", {"id":iid,"name":name,"category_id":"cat_uncategorized","overview":_overview(narrative),
               "aliases":aliases,"red_flag_ids":[],"baseline_product_ids":[],"baseline_remedy_ids":[],
               "baseline_product_docs":[],"baseline_remedy_docs":[],"questions":questions,"status":"published",**content},docs)
        gaps.append(f"{name}: imported {len(docs)} documents and {len(questions)} source questions; category awaits selection and dosing rules require clinical review.")
        if any("High Blood Pressure" in d["title"] and "Questions" in d["title"] for d in docs):
            gaps.append("Hypertension question sheet includes reversed blood-pressure notation; numerical treatment branches were not activated.")
    gaps += ["Working copy has empty Questions sections; no questionnaires invented.",
             "Relationship weights use the schema default 0.5; no clinical scoring inferred.",
             "Category assignment uses supplied folder context; no additional medical categories invented.",
             "No verified product brands, images, doctors, foods catalog or red-flag rules were supplied; those tables remain empty.",
             "Working-copy symptom recommendations are retained as source text, not converted into verified dosage or product prescriptions."]
    if len(manifest) != len(documents): raise ValueError("Not all documents mapped exactly once")
    if len({m["source_file"] for m in manifest}) != len(documents): raise ValueError("Duplicate document mapping")
    ids = {name:{r["id"] for r in rows} for name,rows in tables.items()}
    for table in ("symptoms", "health_issues", "products"):
        for row in tables[table]:
            if row["category_id"] not in ids["categories"]: raise ValueError("Category reference missing")
    return tables, {"documents":len(documents), "counts":{k:len(v) for k,v in tables.items()}, "sources":manifest, "gaps":gaps}


def normalized_question(text):
    return " ".join(str(text).lower().split())


def import_documents(root: Path, client, *, dry_run=False, replace=False):
    tables, report = build_import(root)
    changes = []
    for table,rows in tables.items():
        for row in rows:
            old = client.table(table).select("*").eq("id",row["id"]).execute().data
            if old and all(old[0].get(key) == value for key,value in row.items()):
                continue
            if old and not replace:
                raise ValueError(f"Existing/changed {table}/{row['id']}; use --replace-imported to explicitly overwrite imported fields")
            changes.append((table,row))
    if not dry_run:
        # Single transaction: a failed import never leaves partially updated entities.
        with client.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            from datetime import datetime, timezone
            now = datetime.now(timezone.utc).isoformat()
            for table,row in changes:
                old = db.execute(f'SELECT row FROM "{table}" WHERE id=?',[row["id"]]).fetchone()
                data = json.loads(old[0]) if old else {"created_at":now}
                data.update(row)
                if table != "disease_symptoms": data["updated_at"] = now
                db.execute(f'INSERT INTO "{table}" (id,row) VALUES (?,?) ON CONFLICT(id) DO UPDATE SET row=excluded.row', [data["id"],json.dumps(data,ensure_ascii=False)])
    report["changed_rows"] = len(changes)
    report["dry_run"] = dry_run
    return report
