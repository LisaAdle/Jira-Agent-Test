from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class GitTriggerContext(BaseModel):
    repo: str = Field(..., description="Repository name")
    branch: str = Field(..., description="Branch name")
    commit_sha: str = Field(..., description="Commit SHA")
    commit_url: str | None = None
    pr_url: str | None = None


class Agent1WebhookInput(BaseModel):
    jira_key: str
    trigger: GitTriggerContext
    commit_diff: str = Field(
        default="",
        description="Unified diff or commit summary text from GitHub Actions.",
    )
    figma_link: str | None = None

    # Optional direct context payloads. Useful while integrations are not ready.
    jira_story_override: dict[str, Any] | None = None
    figma_story_override: dict[str, Any] | None = None


class JiraStory(BaseModel):
    key: str
    summary: str
    description: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)


class FigmaStory(BaseModel):
    link: str
    notes: str = ""
    screens: list[str] = Field(default_factory=list)


class TestStep(BaseModel):
    id: int
    title: str
    action: str
    expected_result: str
    priority: str = "medium"
    tags: list[str] = Field(default_factory=list)


class Agent1Output(BaseModel):
    story_id: str
    jira_key: str
    generated_at_utc: str
    status: str = "pending_rag_check"
    trigger: GitTriggerContext
    context_summary: str
    similar_past_story_ids: list[str] = Field(default_factory=list)
    test_steps: list[TestStep]
    handoff: dict[str, Any]
    debug: dict[str, Any] = Field(default_factory=dict)

    @staticmethod
    def now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()
