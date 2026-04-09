import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

import requests


class TeamsNotifier:
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def send(self, report_text: str) -> None:
        payload = {"text": report_text}
        response = requests.post(self.webhook_url, json=payload)
        response.raise_for_status()


class EmailNotifier:
    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        smtp_username: str,
        smtp_password: str,
        email_from: str,
        email_to: str,
    ):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_username = smtp_username
        self.smtp_password = smtp_password
        self.email_from = email_from
        self.email_to = email_to

    def send(self, report_text: str) -> None:
        message = MIMEMultipart()
        message["Subject"] = "Azure DevOps Story Quality Report"
        message["From"] = self.email_from
        message["To"] = self.email_to
        message.attach(MIMEText(report_text, "plain"))

        with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=30) as smtp:
            smtp.starttls()
            smtp.login(self.smtp_username, self.smtp_password)
            smtp.send_message(message)
