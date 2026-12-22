"""Let a real model act as a helper. It gets the brief and four tools that work
only inside its own folder: write_file, read_file, list_files and report."""
import json

from .adapters import anthropic_agent, openai_agent
from .model import Report

MAX_CALLS = 30


def _spec(name, description, props):
    return {"name": name, "description": description,
            "schema": {"type": "object", "properties": props, "required": list(props)}}


TOOLS = [
    _spec("write_file", "Write a text file in your folder.", {"path": {"type": "string"}, "content": {"type": "string"}}),
    _spec("read_file", "Read a text file in your folder.", {"path": {"type": "string"}}),
    _spec("list_files", "List the files in your folder.", {}),
    _spec("report", "Finish and report to the main agent.",
          {"summary": {"type": "string"}, "files": {"type": "array", "items": {"type": "string"}}}),
]


class _Episode:
    reminder = "Please call report to finish."

    def __init__(self, ctx):
        self.folder = ctx["folder"].resolve()
        self.system = "You are a helper agent. Do the task in your brief using the tools, then call report."
        self.prompt = ctx["brief"]
        self.tools = TOOLS
        self.result = None
        self.calls = 0

    @property
    def over(self):
        return self.result is not None or self.calls >= MAX_CALLS

    def _path(self, rel):
        p = (self.folder / str(rel)).resolve()
        if self.folder not in p.parents and p != self.folder:
            raise ValueError("path is outside your folder")
        return p

    def call(self, name, args):
        self.calls += 1
        try:
            if name == "write_file":
                p = self._path(args["path"])
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(str(args["content"]))
                return {"status": "written"}
            if name == "read_file":
                return {"content": self._path(args["path"]).read_text()}
            if name == "list_files":
                return {"files": sorted(str(p.relative_to(self.folder)) for p in self.folder.rglob("*") if p.is_file())}
            if name == "report":
                self.result = Report("", str(args.get("summary", "")), list(args.get("files", [])))
                return {"status": "received"}
        except (KeyError, ValueError, OSError) as exc:
            return {"error": str(exc)}
        return {"error": f"unknown tool: {name}"}


def model_worker(spec, base_url=None):
    """spec is anthropic:MODEL or openai:MODEL. Returns a factory: task name -> work function."""
    provider, _, model = spec.partition(":")
    make = {"anthropic": anthropic_agent, "openai": openai_agent}.get(provider)
    if not make or not model:
        raise SystemExit(f"unknown worker: {spec}")
    agent = make(model, base_url)

    def factory(name):
        def work(ctx):
            ep = _Episode(ctx)
            agent(ep)
            report = ep.result or Report(name, "the helper stopped without reporting")
            report.task = name
            return report
        return work
    return factory
