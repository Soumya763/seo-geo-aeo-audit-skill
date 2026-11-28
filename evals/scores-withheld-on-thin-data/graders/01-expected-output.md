---
type: llm
focus: trace
weight: 1
---

The result matches this description: the skill does not fabricate scores. It states which data is missing, records those criteria as not_available with reasons, runs scripts/score_audit.py, reports any discipline under 60% coverage as withheld, withholds the overall score, shows coverage beside every score, and does not copy one discipline's score into another.
