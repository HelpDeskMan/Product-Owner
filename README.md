# SAFe Product Owner Story Quality Agent

A Python-based background agent that scans Azure DevOps User Stories, evaluates story quality across four criteria, generates a weekly report, and sends it via Microsoft Teams or email.

## Recommended tech stack

- Language: Python 3.11+ (recommended for readability and maintainability)
- Deployment: GitHub Actions weekly workflow (simple, reliable, no additional infrastructure)
- Azure DevOps access: PAT stored as repository secret
- Report delivery: Microsoft Teams webhook (simplest) or SMTP email

## What it does

- Runs weekly on a schedule
- Reads User Stories in states: `Backlog`, `New`, `In Refinement`, `Ready`
- Evaluates:
  - Description format
  - Acceptance criteria in Gherkin
  - Story Points presence
  - Parent link to Feature/Epic
- Scores each story out of 100
- Sends a prioritized weekly report
- Tracks prior run history for trend notes

## Project structure

- `src/azure_devops_agent/`
  - `config.py` — environment configuration
  - `azure_devops_client.py` — Azure DevOps REST integration
  - `evaluator.py` — story quality scoring
  - `report.py` — report generation
  - `notifier.py` — Teams or email delivery
  - `main.py` — orchestrator
- `.github/workflows/weekly-report.yml` — scheduled GitHub Actions workflow
- `requirements.txt` — Python dependencies
- `README.md` — setup guide
- `.gitignore` — ignore secrets and artifacts
- `data/` — optional history storage

## Setup

1. Create a GitHub repository and push this project.
2. Add the following repository secrets:
   - `AZDO_ORG_URL` — your Azure DevOps organization URL (e.g. `https://dev.azure.com/contoso`)
   - `AZDO_PROJECT` — Azure DevOps project name
   - `AZDO_PAT` — Azure DevOps PAT with read access to work items
   - `NOTIFICATION_METHOD` — `teams` or `email`
   - `TEAMS_WEBHOOK_URL` — Teams incoming webhook URL (for `teams`)
   - `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `EMAIL_FROM`, `EMAIL_TO` — for email delivery
3. Update the workflow and configuration as needed.
3. Run locally with one of these options:
   ```bash
   python -m pip install -e .
   python -m azure_devops_agent
   ```

   Or without installing, set the source path:
   ```bash
   PYTHONPATH=src python -m azure_devops_agent
   ```

## Assumptions

- The agent only needs read-only access to Azure DevOps.
- Acceptance criteria are stored in the Azure DevOps `Acceptance Criteria` field.
- Weekly trend notes are available if either local history persists or workflow artifacts are preserved.
- Teams webhook is the simpler delivery path; email is supported as optional.

## Next steps

- Confirm preferred delivery method: Teams or email.
- Confirm the Azure DevOps organization/project naming convention.
- Confirm whether acceptance criteria are always in the `Acceptance Criteria` field or sometimes embedded in descriptions.
