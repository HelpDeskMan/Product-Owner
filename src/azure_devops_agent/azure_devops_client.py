import base64
import math
from typing import Any, Dict, List, Optional

import requests

DEFAULT_FIELDS = [
    "System.Id",
    "System.Title",
    "System.State",
    "System.Description",
    "Microsoft.VSTS.Common.AcceptanceCriteria",
    "Microsoft.VSTS.Scheduling.StoryPoints",
    "System.WorkItemType",
]


class AzureDevOpsClient:
    def __init__(self, org_url: str, project: str, pat: str):
        self.org_url = org_url.rstrip("/")
        self.project = project
        self.auth_header = self._build_auth_header(pat)

    def _build_auth_header(self, pat: str) -> Dict[str, str]:
        token = f":{pat}".encode("utf-8")
        token_b64 = base64.b64encode(token).decode("utf-8")
        return {"Authorization": f"Basic {token_b64}", "Content-Type": "application/json"}

    def fetch_user_stories(self, states: List[str]) -> List[Dict[str, Any]]:
        query = self._build_wiql_query(states)
        url = f"{self.org_url}/{self.project}/_apis/wit/wiql?api-version=7.1-preview.2"
        response = requests.post(url, json={"query": query}, headers=self.auth_header)
        response.raise_for_status()
        work_items = response.json().get("workItems", [])
        ids = [item["id"] for item in work_items]
        return self._fetch_work_items(ids)

    def _build_wiql_query(self, states: List[str]) -> str:
        state_list = ", ".join(f"'{state}'" for state in states)
        return (
            "SELECT [System.Id] FROM workitems "
            "WHERE [System.WorkItemType] = 'User Story' "
            f"AND [System.State] IN ({state_list}) "
            "ORDER BY [System.ChangedDate] DESC"
        )

    def _fetch_work_items(self, ids: List[int]) -> List[Dict[str, Any]]:
        if not ids:
            return []

        fields = ",".join(DEFAULT_FIELDS)
        chunk_size = 150
        work_items: List[Dict[str, Any]] = []

        for start in range(0, len(ids), chunk_size):
            chunk = ids[start : start + chunk_size]
            ids_param = ",".join(str(_id) for _id in chunk)
            url = (
                f"{self.org_url}/_apis/wit/workitems?ids={ids_param}"
                f"&fields={fields}&$expand=relations&api-version=7.1-preview.3"
            )
            response = requests.get(url, headers=self.auth_header)
            response.raise_for_status()
            batch = response.json().get("value", [])
            work_items.extend(batch)

        return work_items

    @staticmethod
    def build_work_item_url(org_url: str, project: str, work_item_id: int) -> str:
        return f"{org_url}/{project}/_workitems/edit/{work_item_id}"
