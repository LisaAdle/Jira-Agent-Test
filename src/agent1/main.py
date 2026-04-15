from __future__ import annotations

import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException

from .models import Agent1WebhookInput
from .services import Agent1Dependencies, build_structured_step_list
from .storage import JsonStore


load_dotenv()

APP_NAME = os.getenv("AGENT1_APP_NAME", "agent1-requirements")
DATA_DIR = os.getenv("AGENT1_DATA_DIR", "./data")

app = FastAPI(title=APP_NAME)
store = JsonStore(DATA_DIR)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": APP_NAME}


@app.post("/agent1/process")
def process(payload: Agent1WebhookInput) -> dict:
    deps = Agent1Dependencies(store=store)
    try:
        output = build_structured_step_list(payload, deps)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unhandled error: {exc}") from exc

    return {"result": output.model_dump()}
