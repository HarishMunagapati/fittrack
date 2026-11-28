#!/usr/bin/env python3
"""Render the FitTrack n8n workflow as a Mermaid diagram.

Usage:
    python3 n8n/workflows/diagram.py > docs/workflow-diagram.md
"""

import json
from collections import Counter
from pathlib import Path

WF = Path(__file__).resolve().parent / "fittrack.json"

# Output labels for the two branches of each IF node.
IF_LABELS = {
    "Authorized User?": ("authorized", "not authorized"),
    "Is Breakfast Logged?": ("logged", "not logged"),
    "Is Lunch Logged?": ("logged", "not logged"),
    "Is Dinner Logged?": ("logged", "not logged"),
    "Is Log Action?": ("log", "other"),
    "Is Today Action?": ("today", "other"),
    "Is Undo Action?": ("undo", "other"),
    "Is Cleanup Action?": ("cleanup", "other"),
    "Is Vision Action?": ("vision", "other"),
    "Is Ask Action?": ("ask", "other"),
    "Is Menu Action?": ("menu", "help"),
    "Has Meal to Undo?": ("yes", "no"),
    "Has Photo to Delete?": ("photo", "no photo"),
    "Has Existing File?": ("yes", "no"),
}

TYPE_CLASS = {
    "n8n-nodes-base.scheduleTrigger": "trigger",
    "n8n-nodes-base.manualTrigger": "trigger",
    "n8n-nodes-base.if": "cond",
    "n8n-nodes-base.code": "code",
    "n8n-nodes-base.github": "gh",
    "n8n-nodes-base.telegram": "tg",
    "n8n-nodes-base.httpRequest": "http",
}


def class_of(node):
    return TYPE_CLASS.get(node["type"], "node")


def edge_label(node, out):
    if node["type"] == "n8n-nodes-base.if":
        labels = IF_LABELS.get(node["name"], ("true", "false"))
        return labels[out]
    if node.get("onError") == "continueErrorOutput":
        return "ok" if out == 0 else "error"
    return ""


def detailed(wf, ids):
    lines = ["flowchart TD"]
    for node in wf["nodes"]:
        lines.append(f'  {ids[node["name"]]}["{node["name"]}"]:::{class_of(node)}')
    by_name = {n["name"]: n for n in wf["nodes"]}
    for src, conn in wf["connections"].items():
        node = by_name[src]
        for out, targets in enumerate(conn["main"]):
            label = edge_label(node, out)
            for target in targets:
                arrow = f'|{label}|' if label else ""
                lines.append(f'  {ids[src]} -->{arrow} {ids[target["node"]]}')
    lines += [
        "  classDef trigger fill:#1f6feb,stroke:#0b3d91,color:#fff",
        "  classDef cond fill:#8250df,stroke:#4c2889,color:#fff",
        "  classDef code fill:#bf8700,stroke:#7a5600,color:#fff",
        "  classDef gh fill:#24292f,stroke:#000,color:#fff",
        "  classDef tg fill:#229ed9,stroke:#0b6a94,color:#fff",
        "  classDef http fill:#2da44e,stroke:#1a6b31,color:#fff",
        "  classDef node fill:#6e7781,stroke:#424a53,color:#fff",
    ]
    return "\n".join(lines)


HIGH_LEVEL = """flowchart LR
  poll["Poll Telegram<br/>every POLL_SECONDS s"] --> auth{"Authorized?"}
  auth -->|no| deny["Unauthorized reply"]
  auth -->|yes| route{"Interpret Message"}

  route -->|log| fetch["Fetch today's YAML"]
  fetch --> merge["Merge every meal<br/>from this poll"]
  merge --> write["One GitHub commit<br/>retry / create→edit"]
  write --> confirm["Confirm each meal"]

  route -->|undo| undo["Remove last meal(s)"]
  undo --> photos["Delete their photos"]
  photos --> uconfirm["Confirm undo"]

  route -->|today| today["Summarize today"]
  route -->|vision| vision["Download photo →<br/>vision → store image"]
  vision --> vconfirm["Confirm estimate"]
  vconfirm -.->|"Yes / correction on next poll"| route

  route -->|menu / ask / help| menu["Menu, prompt, help"]
  route -->|cleanup| cleanup["Delete discarded photo"]

  cron["Meal + water crons"] --> nudges["Meal / water nudges"]
  sweep["Hourly photo sweep"] --> cleanup
  setup["Set Bot Commands<br/>(manual)"] --> commands["Register bot commands"]"""

STATE = """stateDiagram-v2
  [*] --> Idle
  Idle --> AwaitInput: Log Breakfast / Lunch / Dinner / Snack
  Idle --> AwaitConfirm: photo (category from clock)
  AwaitInput --> AwaitConfirm: photo
  AwaitInput --> Idle: Name, Calories, Protein
  AwaitInput --> Idle: /menu, /start, 30 min
  AwaitConfirm --> AwaitConfirm: another photo (old image deleted)
  AwaitConfirm --> Idle: Yes / correction (meal logged)
  AwaitConfirm --> Idle: /menu, /start, new meal, 30 min (image deleted)"""


def main():
    wf = json.loads(WF.read_text(encoding="utf-8"))
    ids = {n["name"]: f"n{i}" for i, n in enumerate(wf["nodes"])}
    counts = Counter(class_of(n) for n in wf["nodes"])
    triggers = [n["name"] for n in wf["nodes"] if class_of(n) == "trigger"]

    print(f"""# FitTrack n8n workflow

Generated from [`n8n/workflows/fittrack.json`](../n8n/workflows/fittrack.json) by
`python3 n8n/workflows/diagram.py`. Re-run that command after changing the workflow.

**{len(wf["nodes"])} nodes** · {counts["trigger"]} triggers · {counts["cond"]} branches ·
{counts["code"]} Code nodes · {counts["gh"]} GitHub nodes · {counts["tg"]} Telegram nodes ·
{counts["http"]} HTTP nodes.

Triggers: {", ".join(f"`{t}`" for t in triggers)}.

## High level

```mermaid
{HIGH_LEVEL}
```

## Detailed graph

Every node and connection in the workflow. Edge labels are the branch taken:
`log`/`other` for the action router, `yes`/`no` for boolean checks, `ok`/`error`
for nodes with an error output.

```mermaid
{detailed(wf, ids)}
```

### Legend

| Colour | Node type |
|---|---|
| Blue | Schedule / manual trigger |
| Purple | IF branch |
| Amber | Code node |
| Black | GitHub |
| Light blue | Telegram |
| Green | HTTP Request |
| Grey | Anything else |

## Pending-meal state machine

The workflow keeps one pending entry per chat in `$getWorkflowStaticData('global').pending`,
expired after 30 minutes.

```mermaid
{STATE}
```

## Write guarantees

- **One commit per poll.** Every `log` action in a poll is appended to one YAML
  snapshot, so two meals in the same minute cannot overwrite each other.
- **Retries are safe.** The snapshot is re-sent on failure; a `create` that
  actually succeeded but timed out falls back to `edit`, which writes the same
  snapshot instead of adding a second meal.
- **Photos are tracked.** A meal photo is stored at vision time and linked on
  confirmation. Discarding the pending meal (`/menu`, a new meal, a new photo,
  or the 30-minute expiry) deletes the image; the hourly sweep catches
  confirmations the user walked away from.

## Concurrency

The poll and the hourly sweep share workflow static data, and the poll is a
read-modify-write against the day's YAML. Run one production execution at a
time so they never overlap:

```bash
N8N_CONCURRENCY_PRODUCTION_LIMIT=1
```

In queue mode, run a single worker or set the limit on every worker. Without
it, two overlapping polls can process the same Telegram update, and the later
write can overwrite the earlier meal.
""")


if __name__ == "__main__":
    main()
