#!/usr/bin/env bash
# Run all three endpoints against the same document

DOC="I have been waiting 3 weeks for my invoice. If I do not receive it today I will switch providers."

echo "=== Classify ==="
curl -s localhost:1474/classify \
  -H 'Content-Type: application/json' \
  -d "{
    \"document\": \"$DOC\",
    \"instruction\": \"Which department should handle this?\",
    \"categories\": {
      \"billing\": \"invoices, payments, refunds\",
      \"technical\": \"bugs, outages, errors\",
      \"sales\": \"pricing, contracts\"
    }
  }" | python3 -m json.tool

echo ""
echo "=== Score ==="
curl -s localhost:1474/score \
  -H 'Content-Type: application/json' \
  -d "{
    \"document\": \"$DOC\",
    \"instruction\": \"How urgent is this?\",
    \"scale\": [\"low\", \"medium\", \"high\", \"critical\"]
  }" | python3 -m json.tool

echo ""
echo "=== Detect ==="
curl -s localhost:1474/detect \
  -H 'Content-Type: application/json' \
  -d "{
    \"document\": \"$DOC\",
    \"probes\": {
      \"churn_risk\": \"Does the user threaten to cancel?\",
      \"angry\": \"Does the user sound impatient or angry?\"
    }
  }" | python3 -m json.tool
