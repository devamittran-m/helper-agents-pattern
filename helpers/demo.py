"""A replay of the real session this repo describes: five eval projects, three
docs and a website update, with the same split between the main agent and
three helpers. The work itself is scripted (it writes small placeholder files),
so the demo runs in a second with no API key."""
import json
import time

from .model import Report, Task

AUTHOR = "devamittran-m"
RULES = [
    f"Commit only as {AUTHOR}; no co-author lines and no other contributor.",
    "Do not push and do not create repositories.",
    "Run every test before reporting.",
]


def build_project(name, liar=False):
    def work(ctx):
        time.sleep(0.25)  # stands in for several minutes of real building
        folder = ctx["folder"]
        (folder / "README.md").write_text(f"# {name}\n\nBuilt from this brief:\n\n{ctx['brief']}\n")
        meta = {"author": AUTHOR, "tests_passed": True}
        if not liar:
            (folder / "TESTS_PASSED").write_text("all tests passed\n")
        (folder / "meta.json").write_text(json.dumps(meta))
        return Report(name, f"built {name}; all tests pass", ["README.md", "meta.json"], meta)
    return work


def check_project(folder, report):
    issues = []
    meta = json.loads((folder / "meta.json").read_text()) if (folder / "meta.json").exists() else {}
    if meta.get("author") != AUTHOR:
        issues.append(f"author is {meta.get('author')!r}, not {AUTHOR}")
    if report.claims.get("tests_passed") and not (folder / "TESTS_PASSED").exists():
        issues.append("report says tests passed, but there is no test result")
    return issues


def write(name, text, pause=0.05):
    def work(ctx):
        time.sleep(pause)
        (ctx["folder"] / "out.md").write_text(text + "\n")
        return Report(name, text, ["out.md"])
    return work


PROJECTS = ["expense-policy-eval", "vendor-bank-fraud-eval", "benefit-rules-eval",
            "trading-mandate-eval", "reconciliation-eval"]


def session_tasks(faulty_helper=False, project_work=None):
    """project_work, if given, replaces the scripted builder (for example with a model)."""
    tasks = [Task("plan-doc", "Write the feature plan doc", 5, user_facing=True, work=write("plan-doc", "Feature plan"))]
    for i, p in enumerate(PROJECTS):
        liar = faulty_helper and p == "trading-mandate-eval"
        tasks.append(Task(p, f"Build the {p} project with tests and docs", 30, needs_conversation=True,
                          work=(project_work(p) if project_work else build_project(p, liar)), check=check_project))
    tasks += [
        Task("package", "Zip every project and test each copy", 5, deps=tuple(PROJECTS), work=write("package", "5 zips")),
        Task("explainer-doc", "One page per project", 15, deps=tuple(PROJECTS), user_facing=True,
             work=write("explainer-doc", "Explainer")),
        Task("ideas-doc", "Safety and guardrail ideas", 10, user_facing=True, work=write("ideas-doc", "Ideas")),
        Task("portfolio-site", "Update the website on a review branch", 20, irreversible=True,
             shared_resource="repo:portfolio", work=write("portfolio-site", "Branch pushed")),
        Task("architecture-doc", "Explain how the session worked", 10, user_facing=True,
             deps=("package", "explainer-doc", "ideas-doc", "portfolio-site"), work=write("architecture-doc", "Architecture")),
    ]
    return tasks
