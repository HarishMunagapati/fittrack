# FitTrack n8n workflow

Generated from [`n8n/workflows/fittrack.json`](../n8n/workflows/fittrack.json) by
`python3 n8n/workflows/diagram.py`. Re-run that command after changing the workflow.

**68 nodes** · 7 triggers · 14 branches ·
14 Code nodes · 12 GitHub nodes · 15 Telegram nodes ·
6 HTTP nodes.

Triggers: `Cron Breakfast`, `Cron Lunch`, `Cron Dinner`, `Water Reminder`, `Set Bot Commands`, `Cleanup Expired Photos`, `Poll Telegram Schedule`.

## High level

```mermaid
flowchart LR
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
  setup["Set Bot Commands<br/>(manual)"] --> commands["Register bot commands"]
```

## Detailed graph

Every node and connection in the workflow. Edge labels are the branch taken:
`log`/`other` for the action router, `yes`/`no` for boolean checks, `ok`/`error`
for nodes with an error output.

```mermaid
flowchart TD
  n0["Cron Breakfast"]:::trigger
  n1["Fetch Breakfast YAML"]:::gh
  n2["Check Breakfast Category"]:::code
  n3["Is Breakfast Logged?"]:::cond
  n4["Prompt Breakfast"]:::tg
  n5["Cron Lunch"]:::trigger
  n6["Fetch Lunch YAML"]:::gh
  n7["Check Lunch Category"]:::code
  n8["Is Lunch Logged?"]:::cond
  n9["Prompt Lunch"]:::tg
  n10["Cron Dinner"]:::trigger
  n11["Fetch Dinner YAML"]:::gh
  n12["Check Dinner Category"]:::code
  n13["Is Dinner Logged?"]:::cond
  n14["Prompt Dinner"]:::tg
  n15["Water Reminder"]:::trigger
  n16["Water Reminder Message"]:::tg
  n17["Set Bot Commands"]:::trigger
  n18["Set Telegram Commands"]:::http
  n19["Cleanup Expired Photos"]:::trigger
  n20["Find Expired Photos"]:::code
  n21["Delete Expired Photo"]:::gh
  n22["Load Offset"]:::code
  n23["Get Telegram Updates"]:::http
  n24["Parse Updates & Advance Offset"]:::code
  n25["Authorized User?"]:::cond
  n26["Send Unauthorized Reply"]:::tg
  n27["Interpret Message"]:::code
  n28["Is Log Action?"]:::cond
  n29["Is Today Action?"]:::cond
  n30["Is Undo Action?"]:::cond
  n31["Is Cleanup Action?"]:::cond
  n32["Delete Cleanup Photo"]:::gh
  n33["Is Vision Action?"]:::cond
  n34["Is Ask Action?"]:::cond
  n35["Is Menu Action?"]:::cond
  n36["Ask For Meal"]:::tg
  n37["Send Menu"]:::tg
  n38["Help Message"]:::tg
  n39["Get Telegram File"]:::http
  n40["Download Photo"]:::http
  n41["Prepare Image"]:::code
  n42["Vision Analysis"]:::http
  n43["Store Image"]:::http
  n44["Parse Vision"]:::code
  n45["Confirm Vision"]:::tg
  n46["Fetch Today Summary"]:::gh
  n47["Summarize Today"]:::code
  n48["Today Summary Message"]:::tg
  n49["Fetch Today Undo"]:::gh
  n50["Remove Last Meal"]:::code
  n51["Fan Out Removed"]:::code
  n52["Has Meal to Undo?"]:::cond
  n53["Update After Undo"]:::gh
  n54["Has Photo to Delete?"]:::cond
  n55["Delete Photo"]:::gh
  n56["Undo Confirmation"]:::tg
  n57["Undo Failed"]:::tg
  n58["Nothing to Undo"]:::tg
  n59["Fetch Log for Update"]:::gh
  n60["Merge YAML"]:::code
  n61["Has Existing File?"]:::cond
  n62["Update GitHub File"]:::gh
  n63["Create GitHub File"]:::gh
  n64["Fan Out Logged"]:::code
  n65["Log Confirmation"]:::tg
  n66["Log Failed"]:::tg
  n67["Poll Telegram Schedule"]:::trigger
  n0 --> n1
  n1 --> n2
  n2 --> n3
  n3 -->|not logged| n4
  n5 --> n6
  n6 --> n7
  n7 --> n8
  n8 -->|not logged| n9
  n10 --> n11
  n11 --> n12
  n12 --> n13
  n13 -->|not logged| n14
  n15 --> n16
  n17 --> n18
  n19 --> n20
  n20 --> n21
  n67 --> n22
  n22 --> n23
  n23 --> n24
  n24 --> n25
  n25 -->|authorized| n27
  n25 -->|not authorized| n26
  n27 --> n28
  n28 -->|log| n59
  n28 -->|other| n29
  n29 -->|today| n46
  n29 -->|other| n30
  n30 -->|undo| n49
  n30 -->|other| n31
  n31 -->|cleanup| n32
  n31 -->|other| n33
  n33 -->|vision| n39
  n33 -->|other| n34
  n34 -->|ask| n36
  n34 -->|other| n35
  n35 -->|menu| n37
  n35 -->|help| n38
  n46 --> n47
  n47 --> n48
  n49 --> n50
  n50 --> n52
  n52 -->|yes| n53
  n52 -->|no| n58
  n53 -->|ok| n51
  n53 -->|error| n57
  n51 --> n54
  n54 -->|photo| n56
  n54 -->|photo| n55
  n54 -->|no photo| n56
  n39 --> n40
  n40 --> n41
  n41 --> n42
  n42 --> n43
  n43 --> n44
  n44 --> n45
  n59 --> n60
  n60 --> n61
  n61 -->|yes| n62
  n61 -->|no| n63
  n62 -->|ok| n64
  n62 -->|error| n66
  n63 -->|ok| n64
  n63 -->|error| n62
  n64 --> n65
  classDef trigger fill:#1f6feb,stroke:#0b3d91,color:#fff
  classDef cond fill:#8250df,stroke:#4c2889,color:#fff
  classDef code fill:#bf8700,stroke:#7a5600,color:#fff
  classDef gh fill:#24292f,stroke:#000,color:#fff
  classDef tg fill:#229ed9,stroke:#0b6a94,color:#fff
  classDef http fill:#2da44e,stroke:#1a6b31,color:#fff
  classDef node fill:#6e7781,stroke:#424a53,color:#fff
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
stateDiagram-v2
  [*] --> Idle
  Idle --> AwaitInput: Log Breakfast / Lunch / Dinner / Snack
  Idle --> AwaitConfirm: photo (category from clock)
  AwaitInput --> AwaitConfirm: photo
  AwaitInput --> Idle: Name, Calories, Protein
  AwaitInput --> Idle: /menu, /start, 30 min
  AwaitConfirm --> AwaitConfirm: another photo (old image deleted)
  AwaitConfirm --> Idle: Yes / correction (meal logged)
  AwaitConfirm --> Idle: /menu, /start, new meal, 30 min (image deleted)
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

