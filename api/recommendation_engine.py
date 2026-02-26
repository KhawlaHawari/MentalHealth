from __future__ import annotations

from typing import Any, Dict, List


def build_recommendations(payload: Dict[str, Any], risk_level: str) -> List[Dict[str, str]]:
    recs: List[Dict[str, str]] = []
    if payload.get("stress_level", 0) >= 7:
        recs.append(
            {
                "category": "stress_management",
                "message": "Use 10-minute breathing or mindfulness exercises twice daily.",
                "priority": "high",
            }
        )
    if payload.get("sleep_hours", 24) < 6:
        recs.append(
            {
                "category": "sleep_hygiene",
                "message": "Target 7-8 hours of sleep with fixed sleep/wake times.",
                "priority": "high",
            }
        )
    if payload.get("social_support_score", 100) < 40:
        recs.append(
            {
                "category": "social_support",
                "message": "Schedule regular check-ins with trusted peers or support groups.",
                "priority": "medium",
            }
        )
    if payload.get("depression_score", 0) >= 20 or payload.get("anxiety_score", 0) >= 15:
        recs.append(
            {
                "category": "professional_help",
                "message": "Consult a licensed mental-health professional for assessment.",
                "priority": "high",
            }
        )
    if payload.get("physical_activity_days", 7) < 3:
        recs.append(
            {
                "category": "physical_activity",
                "message": "Add at least 20-30 minutes of movement on 3 days per week.",
                "priority": "medium",
            }
        )
    if risk_level == "High":
        recs.insert(
            0,
            {
                "category": "crisis_support",
                "message": "If immediate danger exists, call emergency services. US crisis line: dial 988.",
                "priority": "critical",
            },
        )
    return recs
