# How each delegation decision was made

## The real session

| Task | Who | Why |
|---|---|---|
| Feature plan doc | Main agent | Written for the person to read while work ran |
| expense-policy-eval | Main agent | Kept so the main agent worked in parallel, and it set the pattern for the others |
| vendor-bank-fraud-eval | Main agent | Kept for the same reason |
| benefit-rules-eval | Fork helper | Large, independent, needed the rules agreed earlier |
| trading-mandate-eval | Fork helper | Same |
| reconciliation-eval | Fork helper | Same |
| Packaging | Main agent | Depended on all five projects |
| Explainer and ideas docs | Main agent | For the person, and depended on knowing what had been built |
| Portfolio site and profile | Main agent | Public, and changes the person's own pages |
| Creating repos and pushing | Main agent | Irreversible and public |
| This explanation | Main agent | Asked for last, about the whole session |

In the follow-up, the main agent built this repo itself and again handed three
independent evals (guardrail-cost-eval, reviewer-agent-eval, pii-leak-eval) to
three fork helpers.

## Why three helpers, not five

- The main agent had useful work of its own (the plan doc and two projects).
  More helpers would have left it idle and still waiting.
- Each helper costs a full context of its own, so more helpers mean more compute
  for the same result.
- The main agent must verify every report. Three was a number it could check
  carefully as they arrived.

## Fork or fresh

All helpers were forks. Each needed things said earlier in the conversation: the
authorship rule, the structure of false-success-eval, how the README and HOWTO
should read. A fresh helper would have needed all of that written into its brief,
and anything missed would have been done differently.

A fresh helper fits a self-contained job, such as searching a codebase or
reviewing one file, where the history would only add noise.

## In the code

`helpers/planner.py` encodes these rules. `python3 -m helpers plan` prints the
same split as the table above for the replayed session.
