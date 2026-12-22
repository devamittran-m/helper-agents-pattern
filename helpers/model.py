"""The pieces: tasks, plans, briefs, reports, notifications."""
from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class Task:
    name: str
    goal: str
    minutes: float = 10            # rough effort estimate
    deps: tuple = ()               # tasks that must finish first
    user_facing: bool = False      # talks to the person, or produces something only the main agent should hand over
    irreversible: bool = False     # publishes, pushes, pays, deletes
    needs_conversation: bool = False  # depends on what was said earlier in the session
    shared_resource: Optional[str] = None  # e.g. "repo:portfolio"; two helpers must not share one
    work: Optional[Callable] = None  # what doing the task means (scripted, or a model)
    check: Optional[Callable] = None  # how the main agent verifies the result


@dataclass
class Decision:
    task: str
    who: str        # "main" or "helper"
    kind: str = ""  # for helpers: "fork" (inherits the conversation) or "fresh" (brief only)
    reason: str = ""


@dataclass
class Report:
    """What a helper hands back. A claim, not a fact."""
    task: str
    summary: str
    files: list = field(default_factory=list)
    claims: dict = field(default_factory=dict)


@dataclass
class Notification:
    """Delivered to the main agent when a helper stops."""
    task: str
    report: Optional[Report]
    error: Optional[str] = None
