"""Hybrid Forward & Backward Chaining Inference Engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from knowledge_base.loader import KnowledgeBaseLoader, get_knowledge_base


SEVERITY_PRIORITY = {
    "critical": 4,
    "high": 3,
    "moderate": 2,
    "low": 1,
    "positive": 0,
}


@dataclass
class InferenceResult:
    fired_rules: List[Dict[str, Any]] = field(default_factory=list)
    unfired_rules: List[Dict[str, Any]] = field(default_factory=list)
    skipped_missing_data: List[Dict[str, Any]] = field(default_factory=list)
    missing_facts_needed: List[str] = field(default_factory=list)
    conflicts_detected: List[str] = field(default_factory=list)
    score_adjustments: Dict[str, float] = field(default_factory=dict)


class InferenceEngine:
    """Evaluates structured JSON rules with forward/backward chaining & conflict resolution."""

    def __init__(self, kb: Optional[KnowledgeBaseLoader] = None) -> None:
        self.kb = kb or get_knowledge_base()

    def backward_chain_required_facts(self, goal: str) -> List[str]:
        """Backward chaining: identify all facts needed to evaluate rules for a given goal."""
        rules = self.kb.get_rules(goal=goal)
        needed: Set[str] = set()
        for rule in rules:
            for rf in rule.get("required_facts", []):
                needed.add(rf)
            for cond in rule.get("conditions", []):
                if "fact" in cond:
                    needed.add(cond["fact"])
                if "value_fact" in cond:
                    needed.add(cond["value_fact"])
        return sorted(needed)

    def _eval_condition(
        self, cond: Dict[str, Any], facts: Dict[str, Any]
    ) -> Tuple[Optional[bool], List[str]]:
        """
        Evaluate a single condition.
        Returns (True/False, []) if evaluable, or (None, [missing_fact_names]) if missing.
        """
        fact_name = cond.get("fact", "")
        op = cond.get("op", "==")
        negate = bool(cond.get("negate", False))

        if fact_name not in facts or facts[fact_name] is None or facts[fact_name] == "":
            return None, [fact_name]

        lhs = facts[fact_name]
        if "value_fact" in cond:
            vf = cond["value_fact"]
            if vf not in facts or facts[vf] is None or facts[vf] == "":
                return None, [vf]
            rhs = facts[vf]
        else:
            rhs = cond.get("value")

        try:
            if op == "==":
                res = lhs == rhs
            elif op == "!=":
                res = lhs != rhs
            elif op == "<":
                res = float(lhs) < float(rhs)
            elif op == "<=":
                res = float(lhs) <= float(rhs)
            elif op == ">":
                res = float(lhs) > float(rhs)
            elif op == ">=":
                res = float(lhs) >= float(rhs)
            elif op == "in":
                res = lhs in (rhs or [])
            elif op == "not_in":
                res = lhs not in (rhs or [])
            else:
                res = False
        except (TypeError, ValueError):
            return False, []

        if negate:
            res = not res
        return res, []

    def forward_chain(self, facts: Dict[str, Any], goal: str) -> InferenceResult:
        """Forward chaining: evaluate all applicable rules against known facts."""
        rules = self.kb.get_rules(goal=goal)
        fired: List[Dict[str, Any]] = []
        unfired: List[Dict[str, Any]] = []
        skipped: List[Dict[str, Any]] = []
        missing_all: Set[str] = set()
        score_adjustments: Dict[str, float] = {}

        for rule in rules:
            logic_op = rule.get("operator", "AND").upper()
            conditions = rule.get("conditions", [])
            eval_results: List[Optional[bool]] = []
            missing_for_rule: List[str] = []

            for cond in conditions:
                res, missing = self._eval_condition(cond, facts)
                eval_results.append(res)
                missing_for_rule.extend(missing)

            if logic_op == "AND":
                if any(r is False for r in eval_results):
                    unfired.append({"rule_id": rule["rule_id"], "name": rule["name"]})
                elif any(r is None for r in eval_results):
                    skipped.append(
                        {
                            "rule_id": rule["rule_id"],
                            "name": rule["name"],
                            "missing_facts": sorted(set(missing_for_rule)),
                        }
                    )
                    missing_all.update(missing_for_rule)
                elif all(r is True for r in eval_results):
                    fired.append(rule)
            elif logic_op == "OR":
                if any(r is True for r in eval_results):
                    fired.append(rule)
                elif any(r is None for r in eval_results):
                    skipped.append(
                        {
                            "rule_id": rule["rule_id"],
                            "name": rule["name"],
                            "missing_facts": sorted(set(missing_for_rule)),
                        }
                    )
                    missing_all.update(missing_for_rule)
                else:
                    unfired.append({"rule_id": rule["rule_id"], "name": rule["name"]})
            elif logic_op == "NOT":
                # Fires only if all conditions are explicitly False
                if any(r is None for r in eval_results):
                    skipped.append(
                        {
                            "rule_id": rule["rule_id"],
                            "name": rule["name"],
                            "missing_facts": sorted(set(missing_for_rule)),
                        }
                    )
                    missing_all.update(missing_for_rule)
                elif all(r is False for r in eval_results):
                    fired.append(rule)
                else:
                    unfired.append({"rule_id": rule["rule_id"], "name": rule["name"]})

        # Sort fired rules by severity priority (critical/safety-first)
        fired.sort(key=lambda r: SEVERITY_PRIORITY.get(r.get("severity", "low"), 1), reverse=True)

        # Accumulate score impacts
        for r in fired:
            for dim, delta in (r.get("score_impact") or {}).items():
                score_adjustments[dim] = score_adjustments.get(dim, 0.0) + float(delta)

        # Detect rule conflicts (e.g. positive financial/investment rule vs critical/high warning)
        conflicts: List[str] = []
        severities = {r.get("severity") for r in fired}
        if "positive" in severities and ("critical" in severities or "high" in severities):
            conflicts.append(
                "Conflicting signals detected: positive financial/investment rule(s) fired alongside "
                "critical/high risk or affordability warning(s). Safety and legal warnings take precedence."
            )

        return InferenceResult(
            fired_rules=fired,
            unfired_rules=unfired,
            skipped_missing_data=skipped,
            missing_facts_needed=sorted(missing_all),
            conflicts_detected=conflicts,
            score_adjustments=score_adjustments,
        )
