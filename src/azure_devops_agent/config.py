import os
from dataclasses import dataclass
from typing import List, Optional

from dotenv import load_dotenv

load_dotenv()

DEFAULT_STATES = ["Backlog", "New", "In Refinement", "Ready"]


@dataclass
class Config:
    azdo_org_url: str
    azdo_project: str
    azdo_pat: str
    states: List[str]
    notification_method: str
    teams_webhook_url: Optional[str]
    smtp_host: Optional[str]
    smtp_port: Optional[int]
    smtp_username: Optional[str]
    smtp_password: Optional[str]
    email_from: Optional[str]
    email_to: Optional[str]
    report_history_path: str

    @classmethod
    def from_env(cls) -> "Config":
        azdo_org_url = os.getenv("AZDO_ORG_URL", "").strip().rstrip("/")
        azdo_project = os.getenv("AZDO_PROJECT", "").strip()
        azdo_pat = os.getenv("AZDO_PAT", "").strip()
        notification_method = os.getenv("NOTIFICATION_METHOD", "teams").strip().lower()
        teams_webhook_url = os.getenv("TEAMS_WEBHOOK_URL", "").strip() or None
        smtp_host = os.getenv("SMTP_HOST", "").strip() or None
        smtp_port = int(os.getenv("SMTP_PORT", "0")) if os.getenv("SMTP_PORT") else None
        smtp_username = os.getenv("SMTP_USERNAME", "").strip() or None
        smtp_password = os.getenv("SMTP_PASSWORD", "").strip() or None
        email_from = os.getenv("EMAIL_FROM", "").strip() or None
        email_to = os.getenv("EMAIL_TO", "").strip() or None
        report_history_path = os.getenv("REPORT_HISTORY_PATH", "data/report_history.json").strip()
        states = [s.strip() for s in os.getenv("AZDO_STATES", ",".join(DEFAULT_STATES)).split(",") if s.strip()]

        if not azdo_org_url:
            raise ValueError("AZDO_ORG_URL is required")
        if not azdo_project:
            raise ValueError("AZDO_PROJECT is required")
        if not azdo_pat:
            raise ValueError("AZDO_PAT is required")
        if notification_method not in {"teams", "email"}:
            raise ValueError("NOTIFICATION_METHOD must be 'teams' or 'email'")
        if notification_method == "teams" and not teams_webhook_url:
            raise ValueError("TEAMS_WEBHOOK_URL is required when NOTIFICATION_METHOD=teams")
        if notification_method == "email":
            if not all([smtp_host, smtp_port, smtp_username, smtp_password, email_from, email_to]):
                raise ValueError(
                    "SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, EMAIL_FROM, and EMAIL_TO are required for email delivery"
                )

        return cls(
            azdo_org_url=azdo_org_url,
            azdo_project=azdo_project,
            azdo_pat=azdo_pat,
            states=states,
            notification_method=notification_method,
            teams_webhook_url=teams_webhook_url,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            smtp_username=smtp_username,
            smtp_password=smtp_password,
            email_from=email_from,
            email_to=email_to,
            report_history_path=report_history_path,
        )
