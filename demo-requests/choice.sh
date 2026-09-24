#!/usr/bin/env bash
# Route a support ticket to the right department

curl -s localhost:1474/classify \
  -H 'Content-Type: application/json' \
  -d '{
    "document": "I was charged twice for my subscription and I need a refund immediately.",
    "instruction": "Which department should handle this ticket?",
    "categories": {
      "billing": "invoices, payments, refunds, charges",
      "technical": "bugs, outages, system errors, performance",
      "sales": "pricing, new contracts, upgrades"
    }
  }' | python3 -m json.tool
