#!/usr/bin/env bash
# Rate the urgency of a support ticket

curl -s localhost:1474/score \
  -H 'Content-Type: application/json' \
  -d '{
    "document": "Our entire production database is down and we are losing revenue every minute. This needs to be fixed NOW.",
    "instruction": "How urgent is this support ticket?",
    "scale": ["not urgent", "moderate", "urgent", "critical"]
  }' | python3 -m json.tool
