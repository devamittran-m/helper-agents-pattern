"""Writing a helper's brief. A helper knows only its brief (plus the
conversation, if it's a fork), so the rules that must never break are repeated."""

def brief(task, rules, kind):
    lines = [f"You are building `{task.name}`. Goal: {task.goal}",
             "Work on your own: do not ask questions."]
    if kind == "fork":
        lines.append("You have the whole conversation so far; follow everything agreed in it.")
    lines += ["Rules that must not break:"] + [f"- {r}" for r in rules]
    lines.append("When finished, report: what you made, the files, test results, and any caveats.")
    return "\n".join(lines)
