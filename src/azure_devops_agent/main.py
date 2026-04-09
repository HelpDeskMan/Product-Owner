import logging
import os
from datetime import datetime
from pathlib import Path
from typing import List

from azure_devops_agent.azure_devops_client import AzureDevOpsClient
from azure_devops_agent.config import Config
from azure_devops_agent.evaluator import StoryEvaluation, evaluate_story
from azure_devops_agent.notifier import EmailNotifier, TeamsNotifier
from azure_devops_agent.report import (
    build_markdown_report,
    build_summary_metrics,
    build_trend_note,
    load_previous_history,
    save_history,
)


def ensure_data_path(path: str) -> None:
    directory = Path(path).parent
    directory.mkdir(parents=True, exist_ok=True)


def build_notifier(config: Config):
    if config.notification_method == "teams":
        return TeamsNotifier(config.teams_webhook_url)
    return EmailNotifier(
        smtp_host=config.smtp_host,
        smtp_port=config.smtp_port,
        smtp_username=config.smtp_username,
        smtp_password=config.smtp_password,
        email_from=config.email_from,
        email_to=config.email_to,
    )


def collect_stories(config: Config) -> List[dict]:
    client = AzureDevOpsClient(config.azdo_org_url, config.azdo_project, config.azdo_pat)
    stories = client.fetch_user_stories(config.states)
    return stories


def evaluate_stories(stories: List[dict], config: Config) -> List[StoryEvaluation]:
    client = AzureDevOpsClient(config.azdo_org_url, config.azdo_project, config.azdo_pat)
    evaluations: List[StoryEvaluation] = []
    for work_item in stories:
        work_item_id = work_item.get("id")
        url = client.build_work_item_url(config.azdo_org_url, config.azdo_project, work_item_id)
        evaluation = evaluate_story(work_item, url)
        evaluations.append(evaluation)
    return evaluations


def run() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = Config.from_env()
    logging.info("Loaded configuration and starting story quality scan.")

    stories = collect_stories(config)
    logging.info("Fetched %d stories from Azure DevOps.", len(stories))

    evaluations = evaluate_stories(stories, config)
    metrics = build_summary_metrics(evaluations)

    previous_history = load_previous_history(config.report_history_path)
    trend_note = build_trend_note(metrics, previous_history)

    report_text = build_markdown_report(
        evaluations,
        metrics,
        trend_note,
        run_date=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    )

    notifier = build_notifier(config)
    logging.info("Sending report via %s.", config.notification_method)
    notifier.send(report_text)

    ensure_data_path(config.report_history_path)
    save_history(config.report_history_path, metrics)
    logging.info("Saved report history to %s.", config.report_history_path)
    logging.info("Story quality scan complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
