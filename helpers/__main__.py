import argparse
import sys
import tempfile

from .demo import RULES, session_tasks
from .orchestrator import Session
from .planner import plan


def main(argv=None):
    p = argparse.ArgumentParser(prog="helpers", description="Run a main agent with helper agents.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan", help="show who does which task, and why")
    d = sub.add_parser("demo", help="replay the session")
    d.add_argument("--faulty-helper", action="store_true", help="one helper claims tests passed when they didn't")
    d.add_argument("--worker", help="let a model build the delegated projects: anthropic:MODEL or openai:MODEL")
    d.add_argument("--base-url")
    d.add_argument("--max-helpers", type=int, default=3)
    args = p.parse_args(argv)

    if args.cmd == "plan":
        for dec in plan(session_tasks()):
            who = "main agent" if dec.who == "main" else f"{dec.kind} helper"
            print(f"{dec.task:<24} {who:<13} {dec.reason}")
        return 0
    factory = None
    if args.worker:
        from .llm_worker import model_worker
        factory = model_worker(args.worker, args.base_url)
    with tempfile.TemporaryDirectory() as tmp:
        s = Session(session_tasks(args.faulty_helper, factory), RULES, tmp, max_helpers=args.max_helpers)
        report = s.run()
        print("Timeline (seconds)")
        for t, who, what in s.events:
            print(f"{t:6.2f}  {who:<32} {what}")
        print(f"\nMain agent and helpers worked at the same time for {s.overlap():.2f} s.\n")
        print(report)
        return 1 if any(s.problems.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
