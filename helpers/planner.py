"""How the main agent decides what to hand to a helper.

The rules, in order. The first that applies wins:
1. User-facing or irreversible work stays with the main agent.
2. Work that depends on other tasks stays with the main agent, which runs it
   once those are done.
3. Small work stays: writing a brief costs about as much as doing it.
4. Work that shares a resource with an already delegated task stays, so two
   agents never touch the same thing.
5. The main agent keeps a few eligible tasks for itself, so it isn't idle.
6. Everything else goes to a helper, up to the helper limit.
A helper is a fork if it needs the conversation so far, otherwise fresh.
"""
from .model import Decision

SMALL_MINUTES = 3


def plan(tasks, max_helpers=3, keep_for_main=2):
    decisions, used, kept, helpers = [], set(), 0, 0
    for t in tasks:
        if t.user_facing or t.irreversible:
            d = Decision(t.name, "main", reason="user-facing or irreversible")
        elif t.deps:
            d = Decision(t.name, "main", reason="depends on " + ", ".join(t.deps))
        elif t.minutes < SMALL_MINUTES:
            d = Decision(t.name, "main", reason="too small to brief")
        elif t.shared_resource and t.shared_resource in used:
            d = Decision(t.name, "main", reason=f"shares {t.shared_resource} with a helper")
        elif kept < keep_for_main:
            kept += 1
            d = Decision(t.name, "main", reason="kept so the main agent works in parallel")
        elif helpers >= max_helpers:
            d = Decision(t.name, "main", reason=f"helper limit of {max_helpers} reached")
        else:
            helpers += 1
            if t.shared_resource:
                used.add(t.shared_resource)
            kind = "fork" if t.needs_conversation else "fresh"
            d = Decision(t.name, "helper", kind,
                         "independent and large" + ("; needs the conversation" if kind == "fork" else ""))
        decisions.append(d)
    return decisions
