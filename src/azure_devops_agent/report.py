import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from azure_devops_agent.evaluator import StoryEvaluation


def load_previous_history(path: str) -> Optional[Dict[str, Any]]:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        return None
    except json.JSONDecodeError:
        return None


def save_history(path: str, metrics: Dict[str, Any]) -> None:
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(metrics, handle, indent=2)
    except OSError:
        pass


def build_summary_metrics(evaluations: List[StoryEvaluation]) -> Dict[str, Any]:
    total = len(evaluations)
    passing_all = sum(1 for eval_ in evaluations if eval_.passes_all)
    breakdown = {
        "Description Format": sum(1 for eval_ in evaluations if not eval_.criteria["Description Format"].passed),
        "Acceptance Criteria": sum(1 for eval_ in evaluations if not eval_.criteria["Acceptance Criteria"].passed),
        "Story Points Estimated": sum(1 for eval_ in evaluations if not eval_.criteria["Story Points Estimated"].passed),
        "Linked to Feature/Epic": sum(1 for eval_ in evaluations if not eval_.criteria["Linked to Feature/Epic"].passed),
    }
    return {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "total_stories": total,
        "passing_all": passing_all,
        "pass_rate": round((passing_all / total * 100) if total else 0, 1),
        "breakdown": breakdown,
    }


def build_trend_note(current: Dict[str, Any], previous: Optional[Dict[str, Any]]) -> str:
    if not previous:
        return "No prior run available to build a trend note."

    improvement = current["pass_rate"] - previous.get("pass_rate", 0)
    if improvement > 0:
        return f"Overall pass rate improved {improvement:.1f}% since last run."
    if improvement < 0:
        return f"Overall pass rate declined {abs(improvement):.1f}% since last run."
    return "Pass rate is unchanged since the prior run."


def build_markdown_report(
    evaluations: List[StoryEvaluation],
    metrics: Dict[str, Any],
    trend_note: str,
    run_date: Optional[str] = None,
) -> str:
    run_date = run_date or datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"# Azure DevOps Story Quality Report",
        f"**Run date:** {run_date}",
        "",
        f"**Total stories reviewed:** {metrics['total_stories']}",
        f"**Passing all criteria:** {metrics['passing_all']} ({metrics['pass_rate']}%)",
        "",
        "## Failure breakdown",
    ]

    for criterion, count in metrics["breakdown"].items():
        percent = round((count / metrics["total_stories"] * 100) if metrics["total_stories"] else 0, 1)
        lines.append(f"- **{criterion}**: {count} story(ies) failing ({percent}%)")

    lines.extend(["", "## Trend note", f"{trend_note}", ""])

    prioritized = sorted(evaluations, key=lambda e: e.score)
    lines.append("## Stories needing attention")
    if not prioritized:
        lines.append("No stories found in the configured states.")
    else:
        for evaluation in prioritized[:20]:
            failed = evaluation.failed_criteria
            failure_text = ", ".join(failed) if failed else "None"
            recommendations = "; ".join(
                result.recommendation for name, result in evaluation.criteria.items() if not result.passed and result.recommendation
            )
            warnings = "; ".join(evaluation.warnings)
            lines.append(f"### [{evaluation.title}]({evaluation.url})")
            lines.append(f"- Score: **{evaluation.score}/100**")
            lines.append(f"- Failed criteria: {failure_text}")
            if recommendations:
                lines.append(f"- Recommendations: {recommendations}")
            if warnings:
                lines.append(f"- Notes: {warnings}")
            lines.append("")

    quick_wins = [e for e in evaluations if len(e.failed_criteria) == 1]
    lines.append("## Quick Wins")
    if quick_wins:
        for evaluation in quick_wins[:10]:
            lines.append(f"- [{evaluation.title}]({evaluation.url}) — {evaluation.score}/100, fails {evaluation.failed_criteria[0]}")
    else:
        lines.append("No quick-win stories identified this week.")

    lines.append("")
    lines.append("---")
    lines.append("*This report is generated from Azure DevOps read-only data and is intended to help improve story quality before Sprint planning.*")
    return "\n".join(lines)
