"""Ranking strategies for eligible listing recommendations (FR-21)."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
import re


def skill_set(value: str | None) -> set[str]:
    return {part.strip().casefold() for part in re.split(r"[,;\n]", value or "") if part.strip()}


def deadline_key(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


class RankingStrategy(ABC):
    @abstractmethod
    def key(self, listing: dict) -> tuple:
        """Return an ascending sort key."""


class SkillMatchRanking(RankingStrategy):
    def __init__(self, student_skills: str | None):
        self.skills = skill_set(student_skills)

    def key(self, listing: dict) -> tuple:
        matches = len(self.skills & skill_set(listing.get("skills")))
        return (-matches, deadline_key(listing["deadline"]), listing["id"])


class DeadlineRanking(RankingStrategy):
    def key(self, listing: dict) -> tuple:
        return (deadline_key(listing["deadline"]), listing["id"])


def ranking_strategy(name: str, student_skills: str | None) -> RankingStrategy:
    if name == "deadline":
        return DeadlineRanking()
    return SkillMatchRanking(student_skills)
