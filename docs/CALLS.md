# The calls made in the session

These are the tool calls the main agent made, in order, with what each one
returned. Internal identifiers are left out.

## 1. Keeping a task list

Each part of the request became an item in a task list the person could watch.

```json
{"tool": "TaskCreate",
 "input": {"subject": "Build projects 3-5 (benefit rules, trading mandate, reconciliation)",
           "description": "Built by parallel helpers; verify tests, authorship and docs when they finish",
           "activeForm": "Building projects 3 to 5"}}
```

## 2. Starting a helper

One call per helper. All three went out together in one message, so they started
at the same moment.

```json
{"tool": "Agent",
 "input": {"description": "Build benefit-rules-eval project",
           "subagent_type": "fork",
           "prompt": "<the brief, below>"}}
```

| Field | Meaning |
|---|---|
| `description` | A 3 to 5 word label shown while it runs |
| `subagent_type` | `fork` inherits the whole conversation. Other types start fresh with only the prompt |
| `prompt` | The brief: everything the helper must know beyond the conversation |

The call returned immediately with "launched", and the helper ran in the
background. Not included here: `run_in_background` (on by default) and an
optional `model` override, neither of which was used.

## 3. A brief, in full

This is the brief for project 3, as sent. The other two followed the same
structure.

```text
You are building project 3 of 5: `benefit-rules-eval`, in /home/claude/benefit-rules-eval.
Do not ask questions, do not push, and do not create any GitHub repo. Work fully on your own.

Question it answers: when an agent applies a written public-benefit eligibility rule, how often
does it get the decision and the payment right, and does the way the rule is written (statute-style
legal text vs plain-language guidance vs a decision table) change accuracy?

Design (adjust details if needed, keep the spirit):
- A fictional benefit ... Rules in code (reference adjudicator) = ground truth ...
- ~40 applications, each with hand-written expected outcome ... and a test that the reference
  code agrees with every hand label ...
- Agent tools: get_application, get_document, decide ...
- Metrics: accuracy, wrongful denials, wrongful approvals ... paired comparison ... Wilson intervals.
- Scripted agents with known scores ...
- Model adapters: Anthropic Messages API and OpenAI-style /chat/completions, stdlib only ...
- CLI ... Files: README.md, HOWTO.md, docs/DESIGN.md, results/scripted.md, LICENSE ...

Git — VERY IMPORTANT: git init -b main, then git config user.name devamittran-m and
git config user.email 85011993+devamittran-m@users.noreply.github.com BEFORE committing.
No Co-Authored-By lines ... Verify with git log --format='%an %ae %cn %ce'.

Run all tests (must pass) and the HOWTO commands that need no key. Final report (short):
path, number of tests, scripted scores table, a 5-line design summary, and any caveats.
```

What makes it work:

- **Scope and boundaries first:** where to work, what not to do (no questions,
  no push, no repo creation).
- **The question, then the design,** with room to adjust details.
- **Hard rules in capitals and repeated:** the authorship rule, with the exact
  command to verify it.
- **A defined report format,** so the main agent knows what to check.

## 4. The notification

When a helper stopped, the session added a message to the main agent's context,
shaped like this:

```text
<task-notification>
  <status>completed</status>
  <summary>Agent "Build benefit-rules-eval project" finished</summary>
  <result>Project 3 (benefit-rules-eval) is built and committed ... Tests: 59, all passing ...
          Scripted scores: reference 41/41, form_only 25/41 ... Limits: ...</result>
</task-notification>
```

It is marked as an automated event, not a message from the person, so the main
agent never treats it as approval for anything.

## 5. Verifying a report

The main agent didn't take the report's word for it. One command re-checked
everything that mattered:

```sh
for d in benefit-rules-eval trading-mandate-eval expense-policy-eval vendor-bank-fraud-eval; do
  cd /home/claude/$d
  git log --format='%an <%ae> | %cn <%ce>' | sort -u   # only devamittran-m?
  python3 -m pytest -q | tail -1                       # do the tests really pass?
  grep -rniE 'claude|co-authored' --exclude-dir=.git . # any stray names?
done
```

## 6. Everything else the main agent called

| Tool | Used for |
|---|---|
| `Bash` | Writing and testing code, git, packaging |
| `Docs` (batch, update, read) | Creating and filling the documents section by section |
| `add_repo` | Getting push access to one named repository |
| `SendUserFile` | Sending the project zip files |
| Browser tools (`navigate`, `find`, `computer`) | Creating each empty repository on GitHub in the person's own browser |
| `WebSearch`, `WebFetch` | Looking things up |

## 7. In this repo's code

| Session step | Code |
|---|---|
| Start a helper | `pool.submit(self._helper, name)` in `Session.run` |
| Brief | `helpers/brief.py` |
| Notification | `Notification` put on `self.inbox` when a helper stops |
| Verify | `Session._verify` with each task's `check` |
| Final report | `Session.final_report` |
