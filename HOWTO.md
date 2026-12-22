# How to run it, step by step

Steps 1 to 5 are free and need no API key.

## 1. Check your Python version

```sh
python3 --version
```

You need 3.10 or later. There is nothing else to install.

## 2. Download the code

```sh
git clone https://github.com/devamittran-m/helper-agents-pattern
cd helper-agents-pattern
```

## 3. See the plan

```sh
python3 -m helpers plan
```

Each task, who does it, and why. Three projects go to fork helpers; everything
user-facing, irreversible or dependent stays with the main agent.

## 4. Replay the session

```sh
python3 -m helpers demo
```

You'll see a timeline: the main agent starts three helpers, works on its own
tasks while they run, takes their notifications, verifies each one, then does
the tasks that depended on them. The line "worked at the same time for ... s"
shows the parallel time. The final report should say OK for every task.

## 5. Watch a false report get caught

```sh
python3 -m helpers demo --faulty-helper
```

One helper reports "all tests pass" without having run them. The final report
shows `PROBLEM: report says tests passed, but there is no test result`, and the
command exits with status 1.

## 6. Use a real model as the helpers

```sh
export ANTHROPIC_API_KEY="your-key"
python3 -m helpers demo --worker anthropic:MODEL
```

For an OpenAI-style server, set `OPENAI_API_KEY` and use `openai:MODEL`, adding
`--base-url` if needed. Each delegated project becomes a model working in its
own folder with four tools: write, read, list and report. The main agent's checks
still run. A model that doesn't write `meta.json` with the right author is
flagged, the same way the real session checked commit authors.

## 7. Change the rules

Edit `helpers/planner.py` or the tasks in `helpers/demo.py`, then run step 3
again. For example, `python3 -m helpers demo --max-helpers 1` shows what happens
with fewer helpers: less overlap, same result.

## 8. Run the tests

```sh
pip install pytest
pytest
```
