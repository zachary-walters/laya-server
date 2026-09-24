# Laya Server

HTTP API for the [Laya](https://huggingface.co/convaiinnovations/laya) System 1 decision model.
Three endpoints for text classification, scoring, and detection, running on Apple Silicon with MPS acceleration.

## Prerequisites

- macOS with Apple Silicon
- [just](https://github.com/casey/just): `brew install just`
- [uv](https://github.com/astral-sh/uv): `curl -LsSf https://astral.sh/uv/install.sh | sh`

Python 3.13 and all dependencies are installed automatically on first run.

## Usage

```bash
just up      # start server (downloads model weights on first run, ~800MB)
just down    # stop server
just status  # check if running
just logs    # tail server logs
```

The server runs on `http://localhost:1474`.
Swagger UI at `http://localhost:1474/docs`.

## Endpoints

**POST /classify** - Route text into unordered categories.

```bash
curl -s localhost:1474/classify -H 'Content-Type: application/json' -d '{
  "document": "I was charged twice and need a refund.",
  "instruction": "Which department should handle this?",
  "categories": {"billing": "payments, refunds", "technical": "bugs, errors"}
}'
```

**POST /score** - Rate text on an ordered scale.

```bash
curl -s localhost:1474/score -H 'Content-Type: application/json' -d '{
  "document": "Production database is down, losing revenue every minute.",
  "instruction": "How urgent is this?",
  "scale": ["not urgent", "moderate", "urgent", "critical"]
}'
```

**POST /detect** - Run yes/no probes against text.

```bash
curl -s localhost:1474/detect -H 'Content-Type: application/json' -d '{
  "document": "If this is not fixed by Friday I am canceling my account.",
  "probes": {"churn_risk": "Does the user threaten to cancel?"}
}'
```

**GET /health** - Server health check.

## Demo Requests

Runnable examples are in `demo-requests/`:

```bash
./demo-requests/choice.sh
./demo-requests/score.sh
./demo-requests/noul.sh
./demo-requests/combined.sh
```
