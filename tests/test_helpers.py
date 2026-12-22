import json
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from helpers.__main__ import main
from helpers.brief import brief
from helpers.demo import AUTHOR, PROJECTS, RULES, session_tasks
from helpers.llm_worker import model_worker
from helpers.model import Report, Task
from helpers.orchestrator import Session
from helpers.planner import plan


def by_task(decisions):
    return {d.task: d for d in decisions}


def test_plan_matches_the_real_session():
    d = by_task(plan(session_tasks()))
    assert [n for n, x in d.items() if x.who == "helper"] == PROJECTS[2:]
    assert all(d[n].kind == "fork" for n in PROJECTS[2:])
    assert d["expense-policy-eval"].who == d["vendor-bank-fraud-eval"].who == "main"
    assert d["portfolio-site"].who == "main" and "irreversible" in d["portfolio-site"].reason
    assert "depends on" in d["package"].reason


@pytest.mark.parametrize("task, reason", [
    (Task("a", "x", user_facing=True), "user-facing"),
    (Task("a", "x", irreversible=True), "irreversible"),
    (Task("a", "x", deps=("b",)), "depends on b"),
    (Task("a", "x", minutes=1), "too small"),
])
def test_rules_that_keep_work_with_the_main_agent(task, reason):
    assert reason in plan([task], keep_for_main=0)[0].reason


def test_shared_resource_and_helper_limit_and_kinds():
    ts = [Task("a", "x", shared_resource="r"), Task("b", "x", shared_resource="r"),
          Task("c", "x"), Task("d", "x", needs_conversation=True), Task("e", "x")]
    d = by_task(plan(ts, max_helpers=3, keep_for_main=0))
    assert d["a"].who == "helper" and d["b"].who == "main" and "shares r" in d["b"].reason
    assert d["c"].kind == "fresh" and d["d"].kind == "fork"
    assert d["e"].who == "main" and "limit" in d["e"].reason


def test_brief_repeats_the_rules():
    text = brief(Task("p", "build p"), RULES, "fork")
    assert all(r in text for r in RULES) and "whole conversation" in text
    assert "whole conversation" not in brief(Task("p", "build p"), RULES, "fresh")


def test_session_runs_everything_in_parallel_and_respects_dependencies(tmp_path):
    s = Session(session_tasks(), RULES, tmp_path)
    report = s.run()
    assert "PROBLEM" not in report and len(s.done) == 11
    assert s.overlap() > 0.2  # helpers really ran while the main agent worked
    t = {(who, what): time for time, who, what in s.events}
    last_build = max(t[(f"helper:{p}", f"finish {p}")] for p in PROJECTS[2:])
    assert t[("main", "start package")] >= last_build
    for p in PROJECTS:
        assert json.loads((tmp_path / p / "meta.json").read_text())["author"] == AUTHOR


def test_a_false_report_is_caught(tmp_path):
    s = Session(session_tasks(faulty_helper=True), RULES, tmp_path)
    report = s.run()
    assert "trading-mandate-eval (fork helper): PROBLEM: report says tests passed" in report
    assert sum(bool(v) for v in s.problems.values()) == 1


def test_a_crashed_helper_is_reported_not_lost(tmp_path):
    def boom(ctx):
        raise RuntimeError("out of disk")
    tasks = [Task("big", "x", work=boom), Task("other", "y", minutes=1, work=lambda c: Report("other", "ok"))]
    s = Session(tasks, RULES, tmp_path, keep_for_main=0)
    assert "helper crashed: RuntimeError: out of disk" in s.run()


def test_cli(capsys):
    assert main(["plan"]) == 0
    assert "fork helper" in capsys.readouterr().out
    assert main(["demo", "--faulty-helper"]) == 1
    assert "PROBLEM" in capsys.readouterr().out


@pytest.fixture
def fake_model():
    """Plays a model that writes README.md and reports."""
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            openai = self.path.endswith("/chat/completions")
            step = sum(m["role"] == "assistant" for m in body["messages"])
            name = re.search(r"building `([^`]+)`", json.dumps(body["messages"])).group(1)
            use = [("write_file", {"path": "README.md", "content": f"# {name}"}),
                   ("report", {"summary": "done", "files": ["README.md"]})][min(step, 1)]
            if openai:
                reply = {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
                    {"id": "c", "type": "function", "function": {"name": use[0], "arguments": json.dumps(use[1])}}]}}]}
            else:
                reply = {"content": [{"type": "tool_use", "id": "c", "name": use[0], "input": use[1]}]}
            data = json.dumps(reply).encode()
            self.send_response(200)
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize("spec, key", [("anthropic:m", "ANTHROPIC_API_KEY"), ("openai:m", "OPENAI_API_KEY")])
def test_model_helpers(spec, key, fake_model, monkeypatch, tmp_path):
    monkeypatch.setenv(key, "test")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    s = Session(session_tasks(project_work=model_worker(spec, fake_model)), RULES, tmp_path)
    report = s.run()
    for p in PROJECTS:
        assert (tmp_path / p / "README.md").read_text() == f"# {p}"
    assert "claimed file" not in report
    assert "PROBLEM: author is None" in report  # a model that skips meta.json is caught by the check


def test_model_helper_cannot_write_outside_its_folder(tmp_path):
    from helpers.llm_worker import _Episode
    ep = _Episode({"folder": tmp_path, "brief": "b"})
    assert "error" in ep.call("write_file", {"path": "../escape.txt", "content": "x"})
    assert not (tmp_path.parent / "escape.txt").exists()
