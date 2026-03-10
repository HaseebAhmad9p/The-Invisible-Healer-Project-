"""
Recommendation service.

Handles product and remedy recommendations based on health issues and symptoms.
"""
import logging
import os
import re
from typing import Optional

from ....orchestrator import get_orchestrator

logger = logging.getLogger(__name__)

# Feature flag for structured recommendations
USE_STRUCTURED_RECOMMENDATIONS = os.getenv("USE_STRUCTURED_RECOMMENDATIONS", "true").lower() == "true"


def _humanize(value: Optional[str]) -> str:
    if not value:
        return "Not set"
    return value.replace("_", " ").strip().title()


def _library_link(path: str, label: str = "Open in Library") -> str:
    if not path:
        return ""
    return f"[{label}]({path})"


def _format_line(label: str, value: str) -> str:
    if not value:
        return ""
    return f"{label}: {value}"


def _join_non_empty(parts: list[str], sep: str = " · ") -> str:
    return sep.join([part for part in parts if part])


def _compare_dosages(dosage_a: str, dosage_b: str) -> int:
    """Compare two dosage strings. Returns positive if a > b, negative if a < b, 0 if equal."""
    def _extract_max_number(s: str) -> float:
        numbers = re.findall(r'[\d.]+', s or "")
        return max(float(n) for n in numbers) if numbers else 0.0
    val_a = _extract_max_number(dosage_a)
    val_b = _extract_max_number(dosage_b)
    if val_a > val_b:
        return 1
    elif val_a < val_b:
        return -1
    return 0


def _normalize_priority(value: object, default: int) -> int:
    """Normalize nullable/malformed priority values into sortable integers."""
    if value is None:
        return default
    if isinstance(value, int):
        return value
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class RecommendationService:
    """Service for product and remedy recommendations."""

    def get_products_by_ids(self, product_ids: list[str]) -> list[dict]:
        """Fetch products by their IDs."""
        if not product_ids:
            return []

        try:
            orchestrator = get_orchestrator()
            products = orchestrator.get_dataset("products")
            wanted = set(product_ids)
            return [product for product in products if product.get("id") in wanted]
        except Exception as e:
            logger.error(f"Get products error: {e}")
            return []

    def get_remedies_by_ids(self, remedy_ids: list[str]) -> list[dict]:
        """Fetch remedies by their IDs."""
        if not remedy_ids:
            return []

        try:
            orchestrator = get_orchestrator()
            remedies = orchestrator.get_dataset("remedies")
            wanted = set(remedy_ids)
            return [remedy for remedy in remedies if remedy.get("id") in wanted]
        except Exception as e:
            logger.error(f"Get remedies error: {e}")
            return []

    def get_symptom_products(self, symptom_ids: list[str]) -> list[dict]:
        """Get products linked to specific symptoms."""
        if not symptom_ids:
            return []

        try:
            orchestrator = get_orchestrator()
            symptoms = orchestrator.get_dataset("symptoms")
            product_links: dict[str, dict[str, object]] = {}
            wanted_symptoms = set(symptom_ids)

            for symptom in symptoms:
                if symptom.get("id") not in wanted_symptoms:
                    continue
                for link in symptom.get("linked_products") or []:
                    product_id = link.get("product_id")
                    if not product_id:
                        continue
                    priority = _normalize_priority(link.get("priority"), 99)
                    notes = link.get("notes", "")
                    existing = product_links.get(product_id)
                    existing_priority = _normalize_priority(
                        existing.get("priority") if existing else None,
                        99,
                    )
                    if existing is None or priority < existing_priority:
                        product_links[product_id] = {"priority": priority, "notes": notes}

            all_products = orchestrator.get_dataset("products")
            matched_products = []
            for product in all_products:
                product_id = product.get("id")
                if product_id in product_links:
                    product["_priority"] = _normalize_priority(
                        product_links[product_id].get("priority"),
                        99,
                    )
                    product["_notes"] = product_links[product_id].get("notes", "")
                    matched_products.append(product)

            matched_products.sort(key=lambda x: _normalize_priority(x.get("_priority"), 99))
            return matched_products

        except Exception as e:
            logger.error(f"Get symptom products error: {e}")
            return []

    def get_symptom_remedies(self, symptom_ids: list[str]) -> list[dict]:
        """Get remedies linked to specific symptoms."""
        if not symptom_ids:
            return []

        try:
            orchestrator = get_orchestrator()
            symptoms = orchestrator.get_dataset("symptoms")
            remedy_links: dict[str, dict[str, object]] = {}
            wanted_symptoms = set(symptom_ids)

            for symptom in symptoms:
                if symptom.get("id") not in wanted_symptoms:
                    continue
                for link in symptom.get("linked_remedies") or []:
                    remedy_id = link.get("remedy_id")
                    if not remedy_id:
                        continue
                    priority = _normalize_priority(link.get("priority"), 99)
                    notes = link.get("notes", "")
                    existing = remedy_links.get(remedy_id)
                    existing_priority = _normalize_priority(
                        existing.get("priority") if existing else None,
                        99,
                    )
                    if existing is None or priority < existing_priority:
                        remedy_links[remedy_id] = {"priority": priority, "notes": notes}

            all_remedies = orchestrator.get_dataset("remedies")
            matched_remedies = []
            for remedy in all_remedies:
                remedy_id = remedy.get("id")
                if remedy_id in remedy_links:
                    remedy["_priority"] = _normalize_priority(
                        remedy_links[remedy_id].get("priority"),
                        99,
                    )
                    remedy["_notes"] = remedy_links[remedy_id].get("notes", "")
                    matched_remedies.append(remedy)

            matched_remedies.sort(key=lambda x: _normalize_priority(x.get("_priority"), 99))
            return matched_remedies

        except Exception as e:
            logger.error(f"Get symptom remedies error: {e}")
            return []

    def get_foods_for_health_issue(self, health_issue_id: str) -> tuple[list[dict], list[dict]]:
        """Get foods to include and avoid for a health issue (HealthIssue ↔ Food links)."""
        if not health_issue_id:
            return [], []

        try:
            orchestrator = get_orchestrator()

            # Find health issue record
            health_issues = orchestrator.get_dataset("health_issues") or []
            health_issue = next((hi for hi in health_issues if hi.get("id") == health_issue_id), None)
            if not health_issue:
                return [], []

            include_links = health_issue.get("foods_to_include") or []
            avoid_links = health_issue.get("foods_to_avoid") or []

            foods_dataset = orchestrator.get_dataset("foods") or []
            foods_map = {f.get("id"): f for f in foods_dataset if f.get("id")}

            def _materialize(links: list[dict]) -> list[dict]:
                results: list[dict] = []
                for link in links:
                    food_id = link.get("food_id")
                    if not food_id:
                        continue
                    food = foods_map.get(food_id)
                    if not food:
                        continue
                    if food.get("status") != "published":
                        continue

                    food_copy = dict(food)
                    food_copy["_link_data"] = {
                        "reason": link.get("reason"),
                        "notes": link.get("notes"),
                        "priority": _normalize_priority(link.get("priority"), 5),
                        "doc_text": link.get("doc_text"),
                        "doc_html": link.get("doc_html"),
                    }
                    results.append(food_copy)

                results.sort(key=lambda x: _normalize_priority(x.get("_link_data", {}).get("priority"), 5))
                return results

            return _materialize(include_links), _materialize(avoid_links)

        except Exception as e:
            logger.error(f"Get foods for health issue error: {e}")
            return [], []

    def get_symptom_foods(self, symptom_ids: list[str]) -> tuple[list[dict], list[dict]]:
        """Get foods that help or worsen specific symptoms."""
        if not symptom_ids:
            return [], []

        try:
            orchestrator = get_orchestrator()
            all_foods = [
                food for food in orchestrator.get_dataset("foods") if food.get("status") == "published"
            ]

            helping_foods = []
            worsening_foods = []

            for food in all_foods:
                linked = food.get("linked_symptoms", []) or []
                for link in linked:
                    if link.get("symptom_id") in symptom_ids:
                        food_copy = dict(food)
                        food_copy["_link_data"] = {
                            "reason": link.get("reason"),
                            "priority": _normalize_priority(link.get("priority"), 5),
                        }
                        if link.get("relationship_type") == "helps":
                            if food_copy["id"] not in [f["id"] for f in helping_foods]:
                                helping_foods.append(food_copy)
                        else:
                            if food_copy["id"] not in [f["id"] for f in worsening_foods]:
                                worsening_foods.append(food_copy)
                        break

            helping_foods.sort(
                key=lambda x: _normalize_priority(x.get("_link_data", {}).get("priority"), 5)
            )
            worsening_foods.sort(
                key=lambda x: _normalize_priority(x.get("_link_data", {}).get("priority"), 5)
            )

            return helping_foods, worsening_foods

        except Exception as e:
            logger.error(f"Get symptom foods error: {e}")
            return [], []

    def get_red_flags_by_ids(self, red_flag_ids: list[str]) -> list[dict]:
        if not red_flag_ids:
            return []
        try:
            orchestrator = get_orchestrator()
            red_flags = orchestrator.get_dataset("red_flags")
            wanted = set(red_flag_ids)
            return [flag for flag in red_flags if flag.get("id") in wanted]
        except Exception as e:
            logger.error(f"Get red flags error: {e}")
            return []

    def _determine_length(
        self,
        confirmed_symptoms: list[dict],
        products: list[dict],
        remedies: list[dict],
        include_foods: list[dict],
        avoid_foods: list[dict],
        severity: Optional[str],
    ) -> str:
        total_items = len(products) + len(remedies) + len(include_foods) + len(avoid_foods)
        symptom_count = len(confirmed_symptoms)

        if severity in {"severe", "critical"} or symptom_count >= 3 or total_items >= 8:
            return "long"
        if total_items <= 2 and symptom_count <= 1:
            return "short"
        return "medium"

    def _format_product_line(self, product: dict, length: str) -> str:
        name = product.get("name", "Unknown")
        product_id = product.get("id")
        link = _library_link(f"/products/{product_id}") if product_id else ""
        if length == "short":
            return _join_non_empty([f"• {name}", link], sep=" — ")

        dosage = product.get("recommended_dosage") or ""
        directions = product.get("directions") or ""
        duration = product.get("duration_of_use") or ""
        warnings = product.get("warnings", []) or []
        warning_text = "; ".join(warnings[:2]) if warnings else ""

        if length == "medium":
            detail = _join_non_empty(
                [
                    _format_line("Dosage", dosage),
                    _format_line("Directions", directions),
                ],
                sep=" · ",
            )
            return _join_non_empty([f"• {name}", detail, link], sep=" — ")

        detail = _join_non_empty(
            [
                _format_line("Dosage", dosage),
                _format_line("Directions", directions),
                _format_line("Duration", duration),
                _format_line("Warnings", warning_text),
            ],
            sep=" · ",
        )
        return _join_non_empty([f"• {name}", detail, link], sep=" — ")

    def _format_remedy_line(self, remedy: dict, length: str) -> str:
        name = remedy.get("name", "Unknown")
        remedy_id = remedy.get("id")
        link = _library_link(f"/remedies/{remedy_id}") if remedy_id else ""
        instructions = remedy.get("instructions") or ""
        dosage = remedy.get("dosage_amount") or ""
        duration = remedy.get("duration") or ""
        warnings = remedy.get("warnings", []) or []
        warning_text = "; ".join(warnings[:2]) if warnings else ""

        if length == "short":
            return _join_non_empty([f"• {name}", link], sep=" — ")
        if length == "medium":
            detail = _join_non_empty(
                [
                    _format_line("How to use", instructions),
                    _format_line("Amount", dosage),
                ],
                sep=" · ",
            )
            return _join_non_empty([f"• {name}", detail, link], sep=" — ")

        detail = _join_non_empty(
            [
                _format_line("How to use", instructions),
                _format_line("Amount", dosage),
                _format_line("Duration", duration),
                _format_line("Warnings", warning_text),
            ],
            sep=" · ",
        )
        return _join_non_empty([f"• {name}", detail, link], sep=" — ")

    def _format_food_line(self, food: dict, length: str, include: bool) -> str:
        name = food.get("name", "Unknown")
        food_id = food.get("id")
        link = _library_link(f"/foods/{food_id}") if food_id else ""
        link_data = food.get("_link_data", {})
        reason = link_data.get("reason") or ""
        benefits = food.get("benefits", []) or []
        risks = food.get("risks", []) or []

        if length == "short":
            return _join_non_empty([f"• {name}", link], sep=" — ")

        if length == "medium":
            detail = reason or (benefits[0] if include and benefits else risks[0] if risks else "")
            return _join_non_empty([f"• {name}", detail, link], sep=" — ")

        detail = _join_non_empty(
            [
                reason,
                benefits[0] if include and benefits else "",
                risks[0] if (not include) and risks else "",
            ],
            sep=" · ",
        )
        return _join_non_empty([f"• {name}", detail, link], sep=" — ")

    def get_structured_recommendations(self, session: dict) -> dict:
        """
        Get structured recommendations using the 4-layer architecture.

        Returns a dict that can be:
        1. Rendered directly by frontend as structured data
        2. Formatted into text via format_structured_recommendations()

        This is the NEW approach - a DECISION SUMMARY, not an educational document.
        """
        from .builder import build_recommendation_panel
        return build_recommendation_panel(session)

    def format_structured_recommendations(self, session: dict) -> str:
        """
        Format recommendations using the structured 4-layer approach.

        This produces a cleaner, more focused output that answers:
        "WHY am I being shown this?" instead of dumping all information.
        """
        from .builder import build_recommendation_panel, format_recommendation_as_text
        panel = build_recommendation_panel(session)
        return format_recommendation_as_text(panel)

    def format_recommendations(self, session: dict) -> str:
        """Format the final recommendations for Case 1 (clinical tone, variable length)."""
        # Recommendation output is route-driven by default to match rules exactly.
        return self.format_structured_recommendations(session)
        health_issue = session.get("health_issue", {})
        confirmed_symptoms = session.get("confirmed_symptoms", [])

        response = "Clinical Summary\n"
        condition_name = health_issue.get("name", "Unknown")
        condition_id = health_issue.get("id") or ""
        condition_link = _library_link(f"/health-issues/{condition_id}", "View condition profile") if condition_id else ""
        response += _join_non_empty([_format_line("Condition", condition_name), condition_link], sep=" — ") + "\n"

        severity = health_issue.get("severity_class")
        if severity:
            response += f"{_format_line('Severity', _humanize(severity))}\n"

        overview = health_issue.get("overview") or ""
        if overview:
            response += f"{_format_line('Overview', overview)}\n"

        if confirmed_symptoms:
            symptom_names = ", ".join([s.get("name", "Unknown") for s in confirmed_symptoms])
            response += f"{_format_line('Confirmed symptoms', symptom_names)}\n"
        else:
            response += "Confirmed symptoms: None reported\n"

        # Get baseline products and remedies
        baseline_product_ids = health_issue.get("baseline_product_ids", []) or []
        baseline_remedy_ids = health_issue.get("baseline_remedy_ids", []) or []

        baseline_products = self.get_products_by_ids(baseline_product_ids)
        baseline_remedies = self.get_remedies_by_ids(baseline_remedy_ids)

        # Get symptom-specific recommendations
        confirmed_symptom_ids = [s.get("id") for s in confirmed_symptoms if s.get("id")]
        symptom_products = self.get_symptom_products(confirmed_symptom_ids)
        symptom_remedies = self.get_symptom_remedies(confirmed_symptom_ids)

        # Merge and deduplicate (with dose-aware comparison)
        all_products = {p["id"]: p for p in baseline_products}
        for p in symptom_products:
            pid = p["id"]
            if pid not in all_products:
                all_products[pid] = p
            else:
                # Same product from baseline + symptom — keep the one with higher dosage
                existing_dosage = all_products[pid].get("recommended_dosage") or ""
                new_dosage = p.get("recommended_dosage") or ""
                if new_dosage and _compare_dosages(new_dosage, existing_dosage) > 0:
                    all_products[pid] = p

        all_remedies = {r["id"]: r for r in baseline_remedies}
        for r in symptom_remedies:
            if r["id"] not in all_remedies:
                all_remedies[r["id"]] = r

        # Get food recommendations
        health_issue_id = health_issue.get("id")
        foods_to_include, foods_to_avoid = self.get_foods_for_health_issue(health_issue_id)
        symptom_include, symptom_avoid = self.get_symptom_foods(confirmed_symptom_ids)

        all_include = {f["id"]: f for f in foods_to_include}
        for f in symptom_include:
            if f["id"] not in all_include:
                all_include[f["id"]] = f

        all_avoid = {f["id"]: f for f in foods_to_avoid}
        for f in symptom_avoid:
            if f["id"] not in all_avoid:
                all_avoid[f["id"]] = f

        length = self._determine_length(
            confirmed_symptoms=confirmed_symptoms,
            products=list(all_products.values()),
            remedies=list(all_remedies.values()),
            include_foods=list(all_include.values()),
            avoid_foods=list(all_avoid.values()),
            severity=severity,
        )

        if all_products:
            response += "\nProducts\n"
            for product in all_products.values():
                response += f"{self._format_product_line(product, length)}\n"

        if all_remedies:
            response += "\nHome Remedies\n"
            for remedy in all_remedies.values():
                response += f"{self._format_remedy_line(remedy, length)}\n"

        if all_include:
            response += "\nFoods to Include\n"
            for food in all_include.values():
                response += f"{self._format_food_line(food, length, include=True)}\n"

        if all_avoid:
            response += "\nFoods to Avoid\n"
            for food in all_avoid.values():
                response += f"{self._format_food_line(food, length, include=False)}\n"

        if not all_products and not all_remedies and not all_include and not all_avoid:
            response += "\nGeneral Guidance\n"
            response += "• Prioritize rest and hydration.\n"
            response += "• Monitor symptoms for any changes.\n"
            response += "• Seek medical advice if symptoms worsen or persist.\n"

        red_flag_ids = health_issue.get("red_flag_ids", []) or []
        if red_flag_ids:
            response += "\nWhen to Seek Medical Care\n"
            red_flags = self.get_red_flags_by_ids(red_flag_ids)
            if red_flags:
                for flag in red_flags:
                    urgency = _humanize(flag.get("urgency"))
                    name = flag.get("name", "Warning sign")
                    message = flag.get("message", "")
                    line = _join_non_empty([f"• {name} ({urgency})", message], sep=" — ")
                    response += f"{line}\n"
            else:
                response += "• Seek medical care urgently if symptoms become severe, persistent, or rapidly worsen.\n"

        response += "\nNext Steps\n"
        response += "• Ask about dosage, warnings, ingredients, or duration for any item above.\n"
        response += "• If you want a new assessment, type restart.\n\n"
        response += "Important: This information is educational and not a medical diagnosis. "
        response += "Please consult a licensed clinician for personalized medical advice."

        return response

    def format_summary(self, session: dict) -> str:
        """Format the final summary for Case 2 (symptom-based flow, clinical tone)."""
        health_issue = session.get("health_issue")
        symptoms = session.get("matched_symptoms", [])

        response = "Assessment Summary\n"

        if symptoms:
            symptom_names = ", ".join([s.get("name", "Unknown") for s in symptoms])
            response += f"{_format_line('Symptoms identified', symptom_names)}\n"

        if health_issue:
            condition_name = health_issue.get("name", "Unknown")
            condition_id = health_issue.get("id") or ""
            condition_link = _library_link(f"/health-issues/{condition_id}", "View condition profile") if condition_id else ""
            response += _join_non_empty([_format_line("Possible condition", condition_name), condition_link], sep=" — ") + "\n"
            response += f"{_format_line('Overview', health_issue.get('overview', 'No information available.'))}\n"

            severity = health_issue.get("severity_class")
            if severity:
                response += f"{_format_line('Severity', _humanize(severity))}\n"

        response += "\nImportant: This is not a medical diagnosis. "
        response += "Please consult a healthcare provider for proper evaluation and treatment.\n"

        if health_issue:
            red_flag_ids = health_issue.get("red_flag_ids", [])
            if red_flag_ids:
                response += "\nNote: Some symptoms may require urgent attention. "
                response += "If you experience severe symptoms, seek medical help immediately."

        return response


# Singleton instance
_recommendation_service: Optional[RecommendationService] = None


def get_recommendation_service() -> RecommendationService:
    """Get the singleton recommendation service instance."""
    global _recommendation_service
    if _recommendation_service is None:
        _recommendation_service = RecommendationService()
    return _recommendation_service
