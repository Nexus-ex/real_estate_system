"""Knowledge Base Loader: loads and validates JSON rules and property taxonomy."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional


BASE_DIR = Path(__file__).resolve().parent


class KnowledgeBaseLoader:
    """Loads separated JSON rules and taxonomy without coupling to engine logic."""

    def __init__(
        self,
        rules_path: Optional[Path] = None,
        taxonomy_path: Optional[Path] = None,
    ) -> None:
        self.rules_path = rules_path or (BASE_DIR / "rules.json")
        self.taxonomy_path = taxonomy_path or (BASE_DIR / "property_taxonomy.json")
        self._rules_data: Dict[str, Any] = {}
        self._taxonomy_data: Dict[str, Any] = {}
        self.reload()

    def reload(self) -> None:
        with open(self.rules_path, "r", encoding="utf-8") as f:
            self._rules_data = json.load(f)
        with open(self.taxonomy_path, "r", encoding="utf-8") as f:
            self._taxonomy_data = json.load(f)

    @property
    def rules_version(self) -> str:
        return str(self._rules_data.get("version", "1.0.0"))

    def get_rules(
        self,
        category: Optional[str] = None,
        goal: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        rules = list(self._rules_data.get("rules", []))
        if category:
            cat_l = category.lower()
            rules = [r for r in rules if r.get("category", "").lower() == cat_l]
        if goal:
            rules = [
                r for r in rules
                if not r.get("goal_scope") or goal in r.get("goal_scope", [])
            ]
        return rules

    def get_rule_by_id(self, rule_id: str) -> Optional[Dict[str, Any]]:
        for r in self._rules_data.get("rules", []):
            if r.get("rule_id") == rule_id:
                return r
        return None

    def get_taxonomy(self) -> Dict[str, Any]:
        return dict(self._taxonomy_data)

    def get_user_goals(self) -> List[str]:
        return list(self._taxonomy_data.get("user_goals", []))

    def get_property_categories(self) -> Dict[str, List[str]]:
        return dict(self._taxonomy_data.get("property_categories", {}))

    def get_scoring_weights(self, goal: str) -> Dict[str, float]:
        weights_map = self._taxonomy_data.get("default_scoring_weights", {})
        if goal in weights_map:
            return dict(weights_map[goal])
        return dict(
            weights_map.get(
                "Buying",
                {
                    "financial": 0.25,
                    "location": 0.20,
                    "condition": 0.15,
                    "legal": 0.15,
                    "requirement_match": 0.15,
                    "investment": 0.10,
                },
            )
        )


_DEFAULT_KB: Optional[KnowledgeBaseLoader] = None


def get_knowledge_base() -> KnowledgeBaseLoader:
    global _DEFAULT_KB
    if _DEFAULT_KB is None:
        _DEFAULT_KB = KnowledgeBaseLoader()
    return _DEFAULT_KB
