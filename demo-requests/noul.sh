#!/usr/bin/env bash
# Detect churn risk and anger in a support ticket

curl -s localhost:1474/detect \
  -H 'Content-Type: application/json' \
  -d '{
    "document": "If this is not resolved by Friday I am canceling my account and moving to a competitor.",
    "probes": {
      "churn_risk": "Does the user threaten to cancel or leave?",
      "attitude": "Does the user sound impatient or angry?"
    }
  }' | python3 -m json.tool
