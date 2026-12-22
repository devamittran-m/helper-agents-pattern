# helper-agents-pattern

How one AI agent splits a large job between itself and helper agents that run at
the same time, and how it checks their work before reporting back.

This repo has two parts:

1. **An explanation of a real session.** One agent built five eval projects,
   three documents and a website update. It handed three projects to helper
   agents running in parallel and did the rest itself. The docs show the exact
   calls it made, how it decided what to hand off, and how it verified the
   results.
2. **A small, runnable model of the pattern** in plain Python: a planner that
   decides who does what, helpers that run in the background, notifications
   when they finish, and a main agent that checks every report. Helpers can be
   scripts, or real models through the Anthropic or OpenAI-style APIs.

The model reproduces the behaviour seen from inside the session. It is not the
source code of any agent product. The real environment's internals are not
public.

It needs Python 3.10 or later and has no dependencies.

## The flow in one picture

```mermaid
flowchart LR
    U[Person] -- requests --> M[Main agent]
    M -- one report --> U
    M -- plan --> P{Delegate?}
    P -- yes: brief --> H1[Helper 1]
    P -- yes: brief --> H2[Helper 2]
    P -- yes: brief --> H3[Helper 3]
    P -- no --> W[Main agent does it]
    H1 & H2 & H3 -- notification + report --> V[Main agent verifies]
    W --> V
    V --> R[Single final report]
```

More diagrams, including a sequence diagram of the real session, are in
[docs/FLOW.md](docs/FLOW.md).

## Run it

```sh
git clone https://github.com/devamittran-m/helper-agents-pattern
cd helper-agents-pattern

# who does which task, and why
python3 -m helpers plan

# replay the session: timeline, overlap, final report
python3 -m helpers demo

# the same, with one helper that claims its tests passed when they didn't
python3 -m helpers demo --faulty-helper

# let a real model act as the helpers (costs money on your key)
export ANTHROPIC_API_KEY=...
python3 -m helpers demo --worker anthropic:MODEL
```

[HOWTO.md](HOWTO.md) walks through each step and what you should see.

## How the main agent decides what to hand off

The rules, in order. The first that applies wins.

| # | Rule | Why |
|---|---|---|
| 1 | User-facing or irreversible work stays with the main agent | One agent talks to the person and owns anything that can't be undone |
| 2 | Work that depends on other tasks stays, and runs when they finish | A helper can't wait for results it never sees |
| 3 | Small work stays | Writing a good brief costs as much as doing it |
| 4 | Work sharing a resource with a delegated task stays | Two agents must never edit the same thing |
| 5 | The main agent keeps a few tasks for itself | So it isn't idle while helpers work |
| 6 | Everything else goes to a helper, up to a limit | Large, independent work is where parallel helpers pay off |

A helper is a **fork** if it needs the conversation so far (rules agreed
earlier, the style of earlier work), otherwise **fresh**, with only its brief.
Details and the real session's decisions are in
[docs/DECISIONS.md](docs/DECISIONS.md).

## How a helper is called

In the session, a helper was started with one tool call carrying three fields:

```json
{
  "description": "Build benefit-rules-eval project",
  "subagent_type": "fork",
  "prompt": "You are building project 3 of 5: `benefit-rules-eval` ... Do not ask questions, do not push ... Git: commit only as devamittran-m ..."
}
```

It returned at once, and the helper ran in the background. When it finished,
the session delivered a notification containing the helper's final report. Every
call, with the full brief text, is in [docs/CALLS.md](docs/CALLS.md).

In this repo the same steps are `Session.run()` in
[helpers/orchestrator.py](helpers/orchestrator.py): submit each helper to a
thread pool, keep working, read notifications from a queue, verify each report.

## Verify, don't trust

A helper's report is a claim. The main agent re-checks it against the real
state: files exist, commit authors are right, tests actually ran. Try
`python3 -m helpers demo --faulty-helper` to see a false "tests passed" claim
caught. This is the same failure that
[false-success-eval](https://github.com/devamittran-m/false-success-eval)
measures in single agents.

## Files

| File | What it is |
|---|---|
| `helpers/model.py` | Task, Decision, Report, Notification |
| `helpers/planner.py` | The delegation rules |
| `helpers/brief.py` | How a helper's brief is written |
| `helpers/orchestrator.py` | The main agent's loop: start helpers, keep working, take notifications, verify, report |
| `helpers/demo.py` | A replay of the real session's tasks |
| `helpers/llm_worker.py` | A real model as a helper, with file tools limited to its own folder |
| `helpers/adapters.py` | Anthropic and OpenAI-style API clients, standard library only |
| `docs/FLOW.md` | Flowcharts and sequence diagrams |
| `docs/CALLS.md` | The exact calls made in the session |
| `docs/DECISIONS.md` | How each delegation decision was made |

Run the tests with `pip install pytest && pytest`.

MIT license.
