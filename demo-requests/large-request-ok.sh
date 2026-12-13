#!/usr/bin/env bash
# A long document that uses ~75% of the 512-token context window (377/512 tokens) without being truncated

curl -s localhost:1474/classify \
  -H 'Content-Type: application/json' \
  -d '{
    "document": "Dear Support Team, I am writing to express my deep frustration with the billing experience over the past several months. In January, I was charged twice for my annual subscription renewal, totaling an overcharge of four hundred and ninety-nine dollars. I contacted support on January 15th and was told the refund would appear within five to seven business days. After two weeks with no refund, I called again on January 29th and was told there was no record of my previous call. The agent opened a new ticket and promised escalation to the billing manager. By mid-February I still had not received my refund, so I filed a dispute with my credit card company. Then in March, your system charged me again for a monthly add-on service that I had explicitly canceled in December. I have email confirmation of that cancellation. When I called to dispute the March charge, I was put on hold for over an hour before being disconnected. I called back the next day and the agent told me the cancellation had not been processed correctly due to a system migration. At this point I have spent over six hours on the phone with your team across five separate calls, and I am still out nearly five hundred dollars. Each time I call I have to re-explain the entire situation from scratch because apparently there are no notes on my account. The last agent even suggested I sign up for the premium tier to get priority support, which felt completely tone-deaf given the circumstances. I have been a loyal customer for four years and I am seriously reconsidering whether to continue with your platform. I would appreciate a prompt resolution, ideally a full refund for all erroneous charges plus some form of service credit for the hours of my time that have been wasted.",
    "instruction": "Which department should handle this ticket?",
    "categories": {
      "billing": "invoices, payments, refunds, charges",
      "technical": "bugs, outages, system errors",
      "sales": "pricing, contracts, upgrades",
      "customer_success": "retention, relationship management, loyalty"
    }
  }' | python3 -m json.tool
