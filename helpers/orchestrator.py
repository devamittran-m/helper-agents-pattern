"""The main agent's loop: plan, start helpers in the background, keep working,
take notifications as helpers finish, verify every report, report once."""
import queue
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .brief import brief
from .model import Notification, Report
from .planner import plan


class Session:
    def __init__(self, tasks, rules, workdir, max_helpers=3, keep_for_main=2):
        self.tasks = {t.name: t for t in tasks}
        self.order = [t.name for t in tasks]
        self.rules = rules
        self.workdir = Path(workdir)
        self.decisions = {d.task: d for d in plan(tasks, max_helpers, keep_for_main)}
        self.inbox = queue.Queue()
        self.events = []
        self.reports, self.problems, self.done = {}, {}, set()
        self._t0 = time.monotonic()
        self._lock = threading.Lock()

    def log(self, who, what):
        with self._lock:
            self.events.append((round(time.monotonic() - self._t0, 3), who, what))

    def _folder(self, name):
        path = self.workdir / name
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _run(self, name, who):
        t = self.tasks[name]
        self.log(who, f"start {name}")
        ctx = {"folder": self._folder(name), "rules": self.rules, "task": t,
               "brief": brief(t, self.rules, self.decisions[name].kind or "main")}
        report = t.work(ctx) if t.work else Report(name, "nothing to do")
        self.log(who, f"finish {name}")
        return report

    def _helper(self, name):
        try:
            self.inbox.put(Notification(name, self._run(name, f"helper:{name}")))
        except Exception as exc:  # a crashed helper is reported, never silently lost
            self.inbox.put(Notification(name, None, f"{type(exc).__name__}: {exc}"))

    def _verify(self, name, report):
        """Treat the report as a claim and check it against the real state."""
        t, folder, issues = self.tasks[name], self.workdir / name, []
        for f in report.files:
            if not (folder / f).exists():
                issues.append(f"claimed file {f} does not exist")
        if t.check:
            issues += t.check(folder, report)
        self.problems[name] = issues
        self.log("main", f"verified {name}: " + ("ok" if not issues else "; ".join(issues)))

    def _accept(self, name, report):
        self.reports[name] = report
        self._verify(name, report)
        self.done.add(name)

    def run(self):
        helpers = [n for n in self.order if self.decisions[n].who == "helper"]
        mine = [n for n in self.order if self.decisions[n].who == "main"]
        with ThreadPoolExecutor(max(1, len(helpers))) as pool:
            for n in helpers:
                self.log("main", f"start helper ({self.decisions[n].kind}) for {n}")
                pool.submit(self._helper, n)
            pending = list(mine)
            while pending or len(self.done) < len(self.order):
                ready = [n for n in pending if all(d in self.done for d in self.tasks[n].deps)]
                if ready:
                    n = ready[0]
                    pending.remove(n)
                    self._accept(n, self._run(n, "main"))
                    continue
                note = self.inbox.get()  # nothing to do until a helper reports
                self.log("main", f"notification from {note.task}")
                if note.error:
                    self.problems[note.task] = [f"helper crashed: {note.error}"]
                    self.done.add(note.task)
                else:
                    self._accept(note.task, note.report)
            while not self.inbox.empty():
                self.inbox.get()
        return self.final_report()

    def final_report(self):
        lines = ["Final report", ""]
        for n in self.order:
            d, issues = self.decisions[n], self.problems.get(n, [])
            who = "main agent" if d.who == "main" else f"{d.kind} helper"
            status = "OK" if not issues else "PROBLEM: " + "; ".join(issues)
            lines.append(f"- {n} ({who}): {status}")
        return "\n".join(lines)

    def overlap(self):
        """Seconds during which the main agent and at least one helper were both working."""
        spans = {}
        for t, who, what in self.events:
            if what.startswith(("start ", "finish ")) and not what.startswith("start helper"):
                key = (who, what.split(" ", 1)[1])
                spans.setdefault(key, []).append(t)
        main = [v for (w, _), v in spans.items() if w == "main" and len(v) == 2]
        help_ = [v for (w, _), v in spans.items() if w.startswith("helper") and len(v) == 2]
        return sum(max(0, min(a[1], b[1]) - max(a[0], b[0])) for a in main for b in help_)
