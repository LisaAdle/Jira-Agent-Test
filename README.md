# Agent 1 - Requirements Agent (Starter)

This repository contains a starter implementation of **Agent 1** from your three-agent QA automation flow.

## What this Agent does

Input:
- Jira key
- Git trigger context (repo, branch, commit)
- Commit diff text
- Optional Figma link

Output:
- Structured JSON test step list
- Status set to `pending_rag_check`
- Draft record saved to local `jira_test_progress`
- Handoff event written for Agent 2

## How the flow maps to your design

Implemented pipeline:
1. Receive commit diff and Jira key (API endpoint)
2. Fetch Jira story and acceptance criteria (placeholder or override input)
3. Consume commit diff details (input payload)
4. Fetch Figma details if provided
5. Build combined context summary
6. Search `jira_test_progress` for similar stories (simple token similarity)
7. Produce structured, tool-agnostic JSON step list
8. Save draft with `pending_rag_check`
9. Emit handoff message for Agent 2

## Run locally (without Docker)

```bash
pip install -r requirements.txt
uvicorn src.agent1.main:app --reload --port 8080
```

Open:
- `GET /health`
- `POST /agent1/process`

## Run with Docker

```bash
docker compose up --build
```

## Sample request

Use `sample_payload.json`:

```bash
curl -X POST http://localhost:8080/agent1/process \
  -H "Content-Type: application/json" \
  --data-binary @sample_payload.json
```

## Local storage files

When running, these are created in `data/`:
- `jira_test_progress.json`: saved Agent 1 outputs
- `agent2_handoff.jsonl`: handoff events for Agent 2

## Current placeholders and next upgrades

Current placeholders:
- Jira API fetch (currently supports inline override payload)
- Figma API fetch (currently supports inline override payload)
- Embeddings/vector search (currently token-similarity fallback)
- Real DB persistence (currently file-based)

Suggested next upgrades:
1. Replace placeholder Jira fetch with real Jira REST call.
2. Replace file store with PostgreSQL table `jira_test_progress`.
3. Replace token similarity with embedding + vector DB search.
4. Replace outbox file with queue/topic for Agent 2 handoff.
