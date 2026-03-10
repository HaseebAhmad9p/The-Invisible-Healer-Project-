from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DatasetDefinition:
    name: str
    table: str
    id_field: str = "id"


DATASET_DEFINITIONS = [
    DatasetDefinition(name="health_issues", table="health_issues"),
    DatasetDefinition(name="symptoms", table="symptoms"),
    DatasetDefinition(name="remedies", table="remedies"),
    DatasetDefinition(name="products", table="products"),
    DatasetDefinition(name="categories", table="categories"),
    DatasetDefinition(name="red_flags", table="red_flags"),
    DatasetDefinition(name="foods", table="foods"),
    DatasetDefinition(name="food_categories", table="food_categories"),
    DatasetDefinition(name="disease_symptoms", table="disease_symptoms"),
    DatasetDefinition(name="food_symptoms", table="food_symptoms"),
    DatasetDefinition(name="health_issue_foods", table="health_issue_foods"),
    DatasetDefinition(name="blog_posts", table="blog_posts"),
    DatasetDefinition(name="videos", table="videos"),
]

DATASET_REGISTRY = {definition.name: definition for definition in DATASET_DEFINITIONS}
