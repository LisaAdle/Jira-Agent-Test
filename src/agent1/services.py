from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .models import Agent1Output, Agent1WebhookInput, FigmaStory, JiraStory, TestStep
from .storage import JsonStore


@dataclass
class Agent1Dependencies:
    store: JsonStore


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9_]+", text.lower()))


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a.intersection(b))
    union = len(a.union(b))
    return inter / union if union else 0.0


def _normalize_jira_key(jira_key: str) -> str:
    cleaned = jira_key.strip().upper()
    if not re.match(r"^[A-Z][A-Z0-9]+-\d+$", cleaned):
        raise ValueError("jira_key must look like ABC-123")
    return cleaned


def fetch_jira_story(payload: Agent1WebhookInput) -> JiraStory:
    if payload.jira_story_override:
        raw = payload.jira_story_override
        return JiraStory(
            key=payload.jira_key,
            summary=raw.get("summary", f"Story {payload.jira_key}"),
            description=raw.get("description", ""),
            acceptance_criteria=raw.get("acceptance_criteria", []),
        )

    # Placeholder until Jira API integration is configured.
    return JiraStory(
        key=payload.jira_key,
        summary=f"Story {payload.jira_key}",
        description="Jira integration not configured yet. Using placeholder story.",
        acceptance_criteria=[
            "User can open the target screen.",
            "User can complete primary action without error.",
            "Validation and error states behave correctly.",
        ],
    )


def fetch_figma_story(payload: Agent1WebhookInput) -> FigmaStory | None:
    if payload.figma_story_override:
        raw = payload.figma_story_override
        return FigmaStory(
            link=raw.get("link", payload.figma_link or ""),
            notes=raw.get("notes", ""),
            screens=raw.get("screens", []),
        )
    if payload.figma_link:
        return FigmaStory(link=payload.figma_link, notes="Figma link provided.")
    return None


def search_similar_stories(store: JsonStore, jira_story: JiraStory, commit_diff: str) -> list[str]:
    existing = store.load_progress()
    query_tokens = _tokenize(
        " ".join([jira_story.summary, jira_story.description, commit_diff])
    )
    scored: list[tuple[str, float]] = []

    for row in existing:
        row_text = " ".join(
            [
                str(row.get("jira_key", "")),
                str(row.get("context_summary", "")),
                " ".join(step.get("action", "") for step in row.get("test_steps", [])),
            ]
        )
        score = _jaccard(query_tokens, _tokenize(row_text))
        if score >= 0.15:
            scored.append((str(row.get("story_id", "")), score))

    scored.sort(key=lambda item: item[1], reverse=True)
    return [story_id for story_id, _ in scored[:5] if story_id]


def _steps_from_acceptance_criteria(criteria: list[str]) -> list[TestStep]:
    steps: list[TestStep] = []
    for idx, criterion in enumerate(criteria, start=1):
        steps.append(
            TestStep(
                id=idx,
                title=f"Validate acceptance criterion {idx}",
                action=criterion,
                expected_result="Behavior matches requirement with no unhandled errors.",
                priority="high" if idx <= 2 else "medium",
                tags=["acceptance", "functional"],
            )
        )
    return steps


def _steps_from_commit_diff(start_id: int, commit_diff: str) -> list[TestStep]:
    if not commit_diff.strip():
        return []

    keywords = [
        ("auth", "Verify login and permission behavior around changed paths."),
        ("ui", "Verify UI render and field interaction on changed screens."),
        ("api", "Verify request/response contract for changed endpoint behavior."),
        ("validation", "Verify required field and invalid input handling."),
    ]

    lowered = commit_diff.lower()
    extra_actions = [desc for key, desc in keywords if key in lowered]
    if not extra_actions:
        extra_actions = ["Run targeted regression around changed files and flows."]

    steps: list[TestStep] = []
    for offset, action in enumerate(extra_actions, start=0):
        step_id = start_id + offset
        steps.append(
            TestStep(
                id=step_id,
                title=f"Diff-driven regression {offset + 1}",
                action=action,
                expected_result="Changed behavior is correct and no regressions are found.",
                priority="medium",
                tags=["regression", "diff-driven"],
            )
        )
    return steps


def build_structured_step_list(payload: Agent1WebhookInput, deps: Agent1Dependencies) -> Agent1Output:
    jira_key = _normalize_jira_key(payload.jira_key)
    jira_story = fetch_jira_story(payload)
    figma_story = fetch_figma_story(payload)

    similar_story_ids = search_similar_stories(deps.store, jira_story, payload.commit_diff)

    base_steps = _steps_from_acceptance_criteria(jira_story.acceptance_criteria)
    diff_steps = _steps_from_commit_diff(len(base_steps) + 1, payload.commit_diff)
    all_steps = base_steps + diff_steps

    context_lines = [
        f"Jira: {jira_story.summary}",
        f"Acceptance criteria: {len(jira_story.acceptance_criteria)}",
        f"Commit diff chars: {len(payload.commit_diff)}",
    ]
    if figma_story:
        context_lines.append(f"Figma linked: {figma_story.link}")
    if similar_story_ids:
        context_lines.append(f"Similar prior stories found: {len(similar_story_ids)}")

    story_id = f"{jira_key}:{payload.trigger.commit_sha[:8]}"
    output = Agent1Output(
        story_id=story_id,
        jira_key=jira_key,
        generated_at_utc=Agent1Output.now_iso(),
        trigger=payload.trigger,
        context_summary=" | ".join(context_lines),
        similar_past_story_ids=similar_story_ids,
        test_steps=all_steps,
        handoff={
            "next_agent": "agent2-rag-confidence",
            "status": "ready",
            "reason": "Step list generated and awaiting snippet coverage scoring.",
        },
        debug={
            "has_figma": bool(figma_story),
            "criteria_count": len(jira_story.acceptance_criteria),
            "diff_step_count": len(diff_steps),
        },
    )

    row = output.model_dump()
    deps.store.append_progress(row)
    deps.store.append_outbox(
        {
            "event": "agent1.completed",
            "story_id": output.story_id,
            "jira_key": output.jira_key,
            "status": output.status,
            "handoff": output.handoff,
        }
    )
    return output
