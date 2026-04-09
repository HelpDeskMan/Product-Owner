import re
from dataclasses import dataclass, field
from html import unescape
from typing import Any, Dict, List, Optional


@dataclass
class CriterionResult:
    passed: bool
    message: str
    recommendation: str = ""


@dataclass
class StoryEvaluation:
    id: int
    title: str
    url: str
    score: int
    criteria: Dict[str, CriterionResult]
    warnings: List[str] = field(default_factory=list)
    raw_fields: Dict[str, Any] = field(default_factory=dict)

    @property
    def failed_criteria(self) -> List[str]:
        return [name for name, result in self.criteria.items() if not result.passed]

    @property
    def passes_all(self) -> bool:
        return self.score == 100


def _strip_html(text: Optional[str]) -> str:
    if not text:
        return ""
    text = unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _normalize_text(text: Optional[str]) -> str:
    return _strip_html(text or "").strip()


def evaluate_description_format(description: Optional[str]) -> CriterionResult:
    text = _normalize_text(description)
    if not text:
        return CriterionResult(False, "Empty story description.", "Write a clear user story statement in the As a / I want / so that format.")

    pattern = re.compile(
        r"^As an? (?P<persona>[^,]+), I want (?P<activity>[^,]+), so that (?P<value>.+?)\.?$",
        re.IGNORECASE,
    )
    match = pattern.match(text)
    if not match:
        return CriterionResult(
            False,
            "Description does not follow As a / I want / so that format.",
            "Rewrite the description using 'As a [persona], I want [activity], so that [business value].'.",
        )

    persona = match.group("persona").strip()
    activity = match.group("activity").strip()
    value = match.group("value").strip()
    if len(persona) < 3 or len(activity) < 3 or len(value) < 3:
        return CriterionResult(
            False,
            "Description is too short or vague.",
            "Add more detail for the persona, activity, and business value.",
        )

    task_verbs = ["create", "fix", "implement", "update", "add", "remove", "build"]
    if any(activity.lower().startswith(verb) for verb in task_verbs):
        return CriterionResult(
            False,
            "Story is written like a task rather than a user feature.",
            "Convert the activity into user-centered language rather than a task action.",
        )

    return CriterionResult(True, "Description format is valid.")


def evaluate_acceptance_criteria(acceptance_criteria: Optional[str]) -> CriterionResult:
    text = _normalize_text(acceptance_criteria)
    if not text:
        return CriterionResult(
            False,
            "Acceptance criteria are missing.",
            "Add at least two acceptance criteria in Given/When/Then format.",
        )

    scenarios = re.findall(r"(?is)Given\b.*?When\b.*?Then\b.*?(?=(?:\r?\n\r?\n|$))", text)
    if len(scenarios) < 2:
        return CriterionResult(
            False,
            "Fewer than two Gherkin-style acceptance criteria.",
            "Provide at least two separate Given/When/Then scenarios.",
        )

    return CriterionResult(True, "Acceptance criteria are valid.")


def evaluate_story_points(story_points: Any) -> CriterionResult:
    if story_points is None:
        return CriterionResult(
            False,
            "Story Points are missing.",
            "Assign a numeric Story Points value greater than 0.",
        )

    try:
        value = float(story_points)
    except (TypeError, ValueError):
        return CriterionResult(
            False,
            "Story Points value is not numeric.",
            "Set Story Points to a numeric value greater than 0.",
        )

    if value <= 0:
        return CriterionResult(
            False,
            "Story Points must be greater than 0.",
            "Assign a positive numeric Story Points estimate.",
        )

    recommendation = ""
    if value > 13:
        recommendation = "Consider splitting this story, as Story Points exceed 13."
    return CriterionResult(True, "Story Points are set.", recommendation)


def evaluate_parent_link(relations: List[Dict[str, Any]]) -> CriterionResult:
    if not relations:
        return CriterionResult(
            False,
            "No parent link found.",
            "Link the story to a Feature or Epic using a parent relationship.",
        )

    has_parent = any(rel.get("rel") == "System.LinkTypes.Hierarchy-Reverse" for rel in relations)
    if not has_parent:
        return CriterionResult(
            False,
            "Story does not have a parent Feature/Epic.",
            "Add a parent link to a Feature or Epic work item.",
        )

    return CriterionResult(True, "Parent link exists.")


def evaluate_story(work_item: Dict[str, Any], work_item_url: str) -> StoryEvaluation:
    fields = work_item.get("fields", {})
    relations = work_item.get("relations") or []
    description = fields.get("System.Description")
    acceptance_criteria = fields.get("Microsoft.VSTS.Common.AcceptanceCriteria")
    story_points = fields.get("Microsoft.VSTS.Scheduling.StoryPoints")

    description_result = evaluate_description_format(description)
    acceptance_result = evaluate_acceptance_criteria(acceptance_criteria)
    story_points_result = evaluate_story_points(story_points)
    parent_result = evaluate_parent_link(relations)

    criteria = {
        "Description Format": description_result,
        "Acceptance Criteria": acceptance_result,
        "Story Points Estimated": story_points_result,
        "Linked to Feature/Epic": parent_result,
    }

    score = sum(25 for result in criteria.values() if result.passed)
    warnings: List[str] = []
    if story_points_result.passed and story_points_result.recommendation:
        warnings.append(story_points_result.recommendation)

    return StoryEvaluation(
        id=work_item.get("id"),
        title=fields.get("System.Title", "Untitled"),
        url=work_item_url,
        score=score,
        criteria=criteria,
        warnings=warnings,
        raw_fields=fields,
    )
