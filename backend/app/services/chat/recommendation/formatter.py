"""
Formats a recommendation panel into a readable Markdown text.
"""

from typing import Any

from .base import to_text, compute_product_overlap, get_resolved_dosage


def format_recommendation_as_text(panel: dict) -> str:
    lines: list[str] = []

    context = panel.get("layer_1_context") or {}
    logic = panel.get("layer_2_logic") or {}
    recommendations = panel.get("layer_3_recommendations") or {}
    safety = panel.get("layer_4_safety") or {}

    condition_name = to_text(context.get("condition_name")) or "your condition"
    condition_id = to_text(context.get("condition_id"))
    condition_overview = to_text(context.get("brief_summary"))
    condition_link = f"/health-issues/{condition_id}" if condition_id else ""

    baseline_products = recommendations.get("baseline_products") or []
    baseline_remedies = recommendations.get("remedies") or []
    symptom_targeted = recommendations.get("symptom_targeted") or []
    foods_block = recommendations.get("foods") or {}
    foods_to_include = foods_block.get("foods_to_include") or []
    foods_to_avoid = foods_block.get("foods_to_avoid") or []

    overlap_map = compute_product_overlap(baseline_products, symptom_targeted)

    lines.append("**PRESCRIPTION**")
    lines.append("")
    lines.append(
        f"**Health Issue:** [{condition_name}]({condition_link})"
        if condition_link
        else f"**Health Issue:** {condition_name}"
    )
    if condition_overview:
        lines.append(condition_overview)

    confirmed_symptoms = logic.get("confirmed_symptom_names") or []
    if confirmed_symptoms:
        lines.append("")
        lines.append(f"**Confirmed Symptoms:** {', '.join(confirmed_symptoms)}")

    if safety.get("has_red_flags"):
        lines.append("")
        lines.append("**Important Safety Information**")
        for rf in safety.get("red_flags") or []:
            msg = to_text(rf.get("message"))
            if msg:
                lines.append(f"- {msg}")

    item_no = 1

    if baseline_products:
        lines.append("")
        lines.append("**Baseline Products / Remedies (Condition-Level)**")
        for product in baseline_products:
            product_id = to_text(product.get("product_id"))
            product_name = to_text(product.get("product_name")) or product_id
            link = f"/products/{product_id}" if product_id else ""
            dosage = get_resolved_dosage(product_id, product.get("dosage"), overlap_map)
            overlap_symptoms = overlap_map.get(product_id, {}).get("symptoms") or []

            lines.append(
                f"{item_no}. [**{product_name}**]({link})" if link else f"{item_no}. **{product_name}**"
            )
            if dosage:
                lines.append(f"   **Dosage:** {dosage}")
            if overlap_symptoms:
                lines.append(f"   **Also for symptoms:** {', '.join(overlap_symptoms)}")
            item_no += 1

    if baseline_remedies:
        if not baseline_products:
            lines.append("")
            lines.append("**Baseline Products / Remedies (Condition-Level)**")
        for remedy in baseline_remedies:
            remedy_id = to_text(remedy.get("remedy_id"))
            remedy_name = to_text(remedy.get("remedy_name")) or remedy_id
            link = f"/remedies/{remedy_id}" if remedy_id else ""
            instructions = to_text(remedy.get("instructions"))
            duration = to_text(remedy.get("duration"))

            lines.append(
                f"{item_no}. [**{remedy_name}**]({link})" if link else f"{item_no}. **{remedy_name}**"
            )
            if instructions:
                lines.append(f"   **Instructions:** {instructions}")
            if duration:
                lines.append(f"   **Duration:** {duration}")
            item_no += 1

    shown_products = {to_text(p.get("product_id")) for p in baseline_products if to_text(p.get("product_id"))}
    shown_remedies: set[str] = set()

    if symptom_targeted:
        lines.append("")
        lines.append("**Symptom-Targeted Recommendations**")

    for symptom_item in symptom_targeted:
        symptom_name = to_text(symptom_item.get("symptom_name"))
        symptom_id = to_text(symptom_item.get("symptom_id"))
        symptom_link = f"/symptoms/{symptom_id}" if symptom_id else ""
        hi_symptom_doc = to_text(symptom_item.get("relationship_doc"))
        products = symptom_item.get("recommended_products") or []
        remedies = symptom_item.get("recommended_remedies") or []

        available_products = [p for p in products if to_text(p.get("product_id")) not in shown_products]
        available_remedies = [r for r in remedies if to_text(r.get("remedy_id")) not in shown_remedies]

        if not available_products and not available_remedies:
            continue

        lines.append("")
        lines.append(
            f"**Symptom:** [{symptom_name}]({symptom_link})" if symptom_link else f"**Symptom:** {symptom_name}"
        )
        if hi_symptom_doc:
            lines.append(hi_symptom_doc)

        for product in available_products:
            product_id = to_text(product.get("product_id"))
            product_name = to_text(product.get("product_name")) or product_id
            link = f"/products/{product_id}" if product_id else ""
            dosage = get_resolved_dosage(product_id, product.get("dosage"), overlap_map)
            overlap_symptoms = overlap_map.get(product_id, {}).get("symptoms") or []

            lines.append(
                f"{item_no}. [**{product_name}**]({link})" if link else f"{item_no}. **{product_name}**"
            )
            if dosage:
                lines.append(f"   **Dosage:** {dosage}")
            if overlap_symptoms:
                lines.append(f"   **For symptoms:** {', '.join(overlap_symptoms)}")

            relationship_doc = to_text(
                product.get("question_product_doc")
                or product.get("hi_symptom_product_doc")
                or product.get("direct_symptom_product_doc")
            )
            if relationship_doc:
                lines.append(f"   **Why this was selected:** {relationship_doc[:220]}")

            ingredient_docs = product.get("ingredient_docs") or []
            for ing in ingredient_docs[:3]:
                ing_name = to_text(ing.get("ingredient"))
                ing_doc = to_text(ing.get("doc"))
                if ing_name and ing_doc:
                    lines.append(f"   - **{ing_name}:** {ing_doc[:220]}")

            shown_products.add(product_id)
            item_no += 1

        for remedy in available_remedies:
            remedy_id = to_text(remedy.get("remedy_id"))
            remedy_name = to_text(remedy.get("remedy_name")) or remedy_id
            link = f"/remedies/{remedy_id}" if remedy_id else ""
            instructions = to_text(remedy.get("instructions"))
            duration = to_text(remedy.get("duration"))
            doc = to_text(remedy.get("doc"))

            lines.append(
                f"{item_no}. [**{remedy_name}**]({link})" if link else f"{item_no}. **{remedy_name}**"
            )
            if instructions:
                lines.append(f"   **Instructions:** {instructions}")
            if duration:
                lines.append(f"   **Duration:** {duration}")
            if doc:
                lines.append(f"   **How it helps:** {doc[:220]}")

            shown_remedies.add(remedy_id)
            item_no += 1

    if foods_to_include:
        lines.append("")
        lines.append("**Foods to Include**")
        for food in foods_to_include:
            food_name = to_text(food.get("food_name"))
            food_id = to_text(food.get("food_id"))
            link = f"/foods/{food_id}" if food_id else ""
            reason = to_text(food.get("reason")) or to_text(food.get("food_overview"))
            lines.append(f"- [{food_name}]({link}): {reason}" if link else f"- {food_name}: {reason}")

    if foods_to_avoid:
        lines.append("")
        lines.append("**Foods to Avoid**")
        for food in foods_to_avoid:
            food_name = to_text(food.get("food_name"))
            food_id = to_text(food.get("food_id"))
            link = f"/foods/{food_id}" if food_id else ""
            reason = to_text(food.get("reason")) or to_text(food.get("food_overview"))
            lines.append(f"- [{food_name}]({link}): {reason}" if link else f"- {food_name}: {reason}")

    if not safety.get("has_red_flags") and safety.get("default_safety_message"):
        lines.append("")
        lines.append(f"_{to_text(safety.get('default_safety_message'))}_")

    return "\n".join(lines).strip()