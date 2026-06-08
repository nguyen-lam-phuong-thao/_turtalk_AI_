from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScenarioDefinition:
    scenario_id: str
    title: str
    description: str
    target_level: str
    entities: tuple[str, ...]
    guidance: str


DEFAULT_SCENARIO_ID = "coffee_shop_drink"


SCENARIOS: dict[str, ScenarioDefinition] = {
    DEFAULT_SCENARIO_ID: ScenarioDefinition(
        scenario_id=DEFAULT_SCENARIO_ID,
        title="Ordering a drink at a coffee shop",
        description=(
            "The student is ordering a drink in English at a coffee shop. "
            "Keep the conversation short, practical, and easy for A1-A2 students."
        ),
        target_level="A1-A2",
        entities=("coffee", "milk tea", "juice", "hot", "cold", "sugar", "size"),
        guidance=(
            "Stay inside the coffee shop scenario. If the student says 'I don't know', "
            "offer a short sentence pattern. If the student goes off-topic, guide them "
            "back gently."
        ),
    ),
}


def get_scenario(scenario_id: str) -> ScenarioDefinition:
    if scenario_id not in SCENARIOS:
        raise KeyError(f"Unknown scenario_id: {scenario_id}")
    return SCENARIOS[scenario_id]
