from __future__ import annotations

import json
import os
from typing import Optional, Tuple

import requests
from dotenv import load_dotenv

load_dotenv()

GQL = "https://api.github.com/graphql"


def gql(token: str, query: str, variables: dict) -> dict:
    r = requests.post(
        GQL,
        json={"query": query, "variables": variables},
        headers={"Authorization": f"Bearer {token}"},
        timeout=60,
    )
    r.raise_for_status()
    data = r.json()
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]


def get_repo_and_copilot_bot_id(token: str, owner: str, name: str) -> Tuple[str, Optional[str]]:
    # GitHub changed: suggestedActors now requires "capabilities" (plural).
    # This query matches GitHub’s own docs for Copilot coding agent discovery.
    q = """
    query($owner:String!, $name:String!) {
      repository(owner:$owner, name:$name) {
        id
        suggestedActors(capabilities: [CAN_BE_ASSIGNED], first: 100) {
          nodes {
            login
            __typename
            ... on Bot { id }
            ... on User { id }
          }
        }
      }
    }
    """
    data = gql(token, q, {"owner": owner, "name": name})
    repo = data["repository"]
    bot_id = None
    for n in repo["suggestedActors"]["nodes"]:
        if n.get("login") == "copilot-swe-agent":
            bot_id = n.get("id")
            break
    return repo["id"], bot_id


def create_issue(token: str, repo_id: str, title: str, body: str, assignee_ids=None) -> str:
    m = """
    mutation($input: CreateIssueInput!) {
      createIssue(input: $input) { issue { url } }
    }
    """
    inp = {"repositoryId": repo_id, "title": title, "body": body}
    if assignee_ids:
        inp["assigneeIds"] = assignee_ids
    data = gql(token, m, {"input": inp})
    return data["createIssue"]["issue"]["url"]


def main():
    token = os.environ["GITHUB_TOKEN"]
    owner, name = os.environ["GITHUB_REPO"].split("/", 1)

    with open("plan.json", "r", encoding="utf-8") as f:
        plan = json.load(f)

    repo_id, copilot_bot_id = get_repo_and_copilot_bot_id(token, owner, name)

    if not copilot_bot_id:
        print("⚠️ Copilot bot not found (likely not enabled or no Copilot plan).")
        print("Creating issues unassigned (still $0).")

    for item in plan.get("issues", []):
        agent = (item.get("agent") or "HUMAN").upper()
        labels = item.get("labels", [])
        body = (item.get("body") or "").strip()
        if labels:
            body = f"Labels: {', '.join(labels)}\n\n" + body

        assignees = [copilot_bot_id] if (agent == "COPILOT" and copilot_bot_id) else None
        url = create_issue(token, repo_id, item["title"], body, assignees)
        print(f"Created: {url} (agent={agent})")


if __name__ == "__main__":
    main()
