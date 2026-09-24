import logging
import os
import time
from contextlib import asynccontextmanager
from logging.handlers import RotatingFileHandler
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded

LOG_FILE = os.environ.get("LAYA_LOG_FILE", ".laya-serve.log")
LOG_MAX_BYTES = 10 * 1024 * 1024  # 10 MB
LOG_BACKUP_COUNT = 2


def _setup_logging():
    handler = RotatingFileHandler(
        LOG_FILE, maxBytes=LOG_MAX_BYTES, backupCount=LOG_BACKUP_COUNT,
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    for name in ("uvicorn", "uvicorn.access", "uvicorn.error"):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.addHandler(handler)
        logger.propagate = False


router_instance = None
tokenizer = None
MODEL_MAX_LEN = 512
HEAD_MAX_LEN = 192


@asynccontextmanager
async def lifespan(app: FastAPI):
    _setup_logging()
    global router_instance, tokenizer, MODEL_MAX_LEN, HEAD_MAX_LEN
    from laya.router import Router

    device = os.environ.get("LAYA_DEVICE", "mps")
    preload = os.environ.get("LAYA_PRELOAD", "1") in ("1", "true", "yes")
    router_instance = Router(device=device, preload=preload)
    agent = router_instance.load("english")
    tokenizer = agent.tok
    MODEL_MAX_LEN = agent.cfg.get("max_len", 512)
    HEAD_MAX_LEN = agent.cfg.get("head_max_len", 192)
    yield
    router_instance.unload()
    router_instance = None


def _get_client_ip(request: Request) -> str:
    return request.headers.get("CF-Connecting-IP", request.client.host)


limiter = Limiter(key_func=_get_client_ip)

app = FastAPI(
    title="Laya",
    description="Classification, scoring, and detection powered by the Laya System 1 model.",
    version="0.1.0",
    lifespan=lifespan,
)
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def _rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Rate limit exceeded. Try again shortly."},
    )


# -- Request / response models --

class ClassifyRequest(BaseModel):
    model_config = {"json_schema_extra": {"examples": [{
        "document": "Every time I try to export my monthly report the page freezes and then I get an email saying my card was declined, but the charge still went through on my bank statement.",
        "instruction": "Which department should handle this ticket?",
        "categories": {
            "billing": "invoices, payments, refunds, charges",
            "technical": "bugs, outages, system errors, performance",
            "sales": "pricing, new contracts, upgrades",
        },
    }]}}

    document: str = Field(..., description="The text to classify.")
    instruction: str = Field(
        "Classify this document.",
        description="What the model should decide.",
    )
    categories: dict[str, str] = Field(
        ...,
        description="Map of category name to description.",
    )


class CategoryScore(BaseModel):
    category: str
    confidence: float


class ClassifyResponse(BaseModel):
    model_config = {"json_schema_extra": {"examples": [{
        "best": "technical",
        "confidence": 0.2553,
        "act_probability": 1.0,
        "scores": [
            {"category": "technical", "confidence": 0.6157},
            {"category": "billing", "confidence": 0.3324},
            {"category": "sales", "confidence": 0.0519},
        ],
        "elapsed_ms": 42.1,
    }]}}

    best: str = Field(..., description="Top category.")
    confidence: float = Field(..., description="Calibrated confidence in the top category (0-1).")
    act_probability: float = Field(..., description="Model's confidence that a human should act on this vs escalate (0-1).")
    scores: list[CategoryScore] = Field(..., description="All categories ranked by confidence.")
    truncated: bool = Field(..., description="True if the document was truncated to fit the context window.")
    warning: str | None = Field(None, description="Truncation warning message, if applicable.")
    elapsed_ms: float


class ScoreRequest(BaseModel):
    model_config = {"json_schema_extra": {"examples": [{
        "document": "Hi there, just wanted to flag that the numbers in the compliance dashboard have not been updating since last Tuesday. No rush if you are busy, but our audit is in two weeks and the auditors will need those reports.",
        "instruction": "How urgent is this support ticket?",
        "scale": ["not urgent", "moderate", "urgent", "critical"],
    }]}}

    document: str = Field(..., description="The text to score.")
    instruction: str = Field(
        "Rate this document.",
        description="What the model should evaluate.",
    )
    scale: list[str] = Field(
        ...,
        description="Ordered labels from lowest to highest.",
    )


class ScoreResponse(BaseModel):
    model_config = {"json_schema_extra": {"examples": [{
        "label": "critical",
        "index": 3,
        "score": 2.581,
        "confidence": 0.0835,
        "act_probability": 1.0,
        "distribution": [0.0049, 0.0217, 0.3725, 0.6008],
        "elapsed_ms": 38.5,
    }]}}

    label: str = Field(..., description="Highest-probability scale label.")
    index: int = Field(..., description="0-based index of the highest-probability label.")
    score: float = Field(..., description="Continuous weighted score across the scale (e.g. 1.811 on a 0-3 scale).")
    confidence: float = Field(..., description="Calibrated confidence (0-1).")
    act_probability: float = Field(..., description="Model's confidence that a human should act on this vs escalate (0-1).")
    distribution: list[float] = Field(..., description="Probability for each scale label, in order.")
    truncated: bool = Field(..., description="True if the document was truncated to fit the context window.")
    warning: str | None = Field(None, description="Truncation warning message, if applicable.")
    elapsed_ms: float


class DetectRequest(BaseModel):
    model_config = {"json_schema_extra": {"examples": [{
        "document": "This is the third time this month I have had to call about the same issue. I spent 45 minutes on hold yesterday and the agent told me it was fixed, but here we are again. I honestly do not know what else to do at this point.",
        "probes": {
            "churn_risk": "Is this user likely to cancel their account?",
            "frustrated": "Does the user express frustration or dissatisfaction?",
            "escalation": "Should this be escalated to a manager or supervisor?",
        },
    }]}}

    document: str = Field(..., description="The text to analyze.")
    probes: dict[str, str] = Field(
        ...,
        description="Map of probe name to yes/no question.",
    )


class ProbeResult(BaseModel):
    probe: str
    probability: float = Field(..., description="Probability of yes (0-1).")
    confidence: float = Field(..., description="Calibrated confidence (0-1).")
    act_probability: float = Field(..., description="Model's confidence that a human should act on this vs escalate (0-1).")


class DetectResponse(BaseModel):
    model_config = {"json_schema_extra": {"examples": [{
        "results": [
            {"probe": "churn_risk", "probability": 0.0, "confidence": 0.0, "act_probability": 1.0},
            {"probe": "frustrated", "probability": 0.6769, "confidence": 0.6769, "act_probability": 1.0},
            {"probe": "escalation", "probability": 0.0548, "confidence": 0.0548, "act_probability": 0.82},
        ],
        "elapsed_ms": 51.3,
    }]}}

    results: list[ProbeResult]
    truncated: bool = Field(..., description="True if the document was truncated to fit the context window.")
    warning: str | None = Field(None, description="Truncation warning message, if applicable.")
    elapsed_ms: float


class HealthResponse(BaseModel):
    status: str
    device: str
    uptime_s: float


def _check_truncation(document: str) -> dict:
    doc_tokens = len(tokenizer.encode(document))
    doc_budget = MODEL_MAX_LEN - HEAD_MAX_LEN
    if doc_tokens > doc_budget:
        return {
            "truncated": True,
            "warning": "Document was truncated from %d to %d tokens. Results may miss information near the end." % (doc_tokens, doc_budget),
        }
    return {"truncated": False, "warning": None}


_started_at = time.monotonic()


# -- Endpoints --

@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok" if router_instance else "loading",
        device=os.environ.get("LAYA_DEVICE", "mps"),
        uptime_s=round(time.monotonic() - _started_at, 1),
    )


@app.post("/classify", response_model=ClassifyResponse)
@limiter.limit("180/minute")
def classify(request: Request, req: ClassifyRequest):
    t0 = time.perf_counter()
    trunc = _check_truncation(req.document)
    questions = {
        "result": {
            "type": "choice",
            "instructions": req.instruction,
            "criteria": req.categories,
        }
    }
    raw = router_instance.predict(
        state={"document": req.document},
        questions=questions,
    )
    answer = raw["answers"]["result"]
    scores = sorted(answer["probabilities"].items(), key=lambda kv: kv[1], reverse=True)
    return ClassifyResponse(
        best=answer["choice"],
        confidence=answer["confidence"],
        act_probability=answer["action"]["act_probability"],
        scores=[CategoryScore(category=k, confidence=v) for k, v in scores],
        elapsed_ms=round((time.perf_counter() - t0) * 1000, 1),
        **trunc,
    )


@app.post("/score", response_model=ScoreResponse)
@limiter.limit("180/minute")
def score(request: Request, req: ScoreRequest):
    t0 = time.perf_counter()
    trunc = _check_truncation(req.document)
    questions = {
        "result": {
            "type": "score",
            "instructions": req.instruction,
            "criteria": req.scale,
        }
    }
    raw = router_instance.predict(
        state={"document": req.document},
        questions=questions,
    )
    answer = raw["answers"]["result"]
    probs = answer["probabilities"]
    best_index = max(probs, key=lambda k: probs[k])
    return ScoreResponse(
        label=req.scale[int(best_index)],
        index=int(best_index),
        score=answer["score"],
        confidence=answer["confidence"],
        act_probability=answer["action"]["act_probability"],
        distribution=[probs[str(i)] for i in range(len(req.scale))],
        elapsed_ms=round((time.perf_counter() - t0) * 1000, 1),
        **trunc,
    )


@app.post("/detect", response_model=DetectResponse)
@limiter.limit("180/minute")
def detect(request: Request, req: DetectRequest):
    t0 = time.perf_counter()
    trunc = _check_truncation(req.document)
    questions = {
        name: {"type": "noul", "instructions": instruction}
        for name, instruction in req.probes.items()
    }
    raw = router_instance.predict(
        state={"document": req.document},
        questions=questions,
    )
    results = [
        ProbeResult(
            probe=name,
            probability=raw["answers"][name]["noul"],
            confidence=raw["answers"][name]["confidence"],
            act_probability=raw["answers"][name]["action"]["act_probability"],
        )
        for name in req.probes
    ]
    return DetectResponse(
        results=results,
        elapsed_ms=round((time.perf_counter() - t0) * 1000, 1),
        **trunc,
    )
