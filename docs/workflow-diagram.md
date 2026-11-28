# FitTrack n8n workflow

Generated from [`n8n/workflows/fittrack.json`](../n8n/workflows/fittrack.json) by
`python3 n8n/workflows/diagram.py`. Re-run that command after changing the workflow.

**72 nodes** · 7 triggers · 16 branches ·
16 Code nodes · 12 GitHub nodes · 15 Telegram nodes ·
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
  n28["Is Prayer Log Action?"]:::cond
  n29["Log Prayer"]:::code
  n30["Is Meditation Log Action?"]:::cond
  n31["Log Meditation"]:::code
  n32["Is Log Action?"]:::cond
  n33["Is Today Action?"]:::cond
  n34["Is Undo Action?"]:::cond
  n35["Is Cleanup Action?"]:::cond
  n36["Delete Cleanup Photo"]:::gh
  n37["Is Vision Action?"]:::cond
  n38["Is Ask Action?"]:::cond
  n39["Is Menu Action?"]:::cond
  n40["Ask For Meal"]:::tg
  n41["Send Menu"]:::tg
  n42["Help Message"]:::tg
  n43["Get Telegram File"]:::http
  n44["Download Photo"]:::http
  n45["Prepare Image"]:::code
  n46["Vision Analysis"]:::http
  n47["Store Image"]:::http
  n48["Parse Vision"]:::code
  n49["Confirm Vision"]:::tg
  n50["Fetch Today Summary"]:::gh
  n51["Summarize Today"]:::code
  n52["Today Summary Message"]:::tg
  n53["Fetch Today Undo"]:::gh
  n54["Remove Last Meal"]:::code
  n55["Fan Out Removed"]:::code
  n56["Has Meal to Undo?"]:::cond
  n57["Update After Undo"]:::gh
  n58["Has Photo to Delete?"]:::cond
  n59["Delete Photo"]:::gh
  n60["Undo Confirmation"]:::tg
  n61["Undo Failed"]:::tg
  n62["Nothing to Undo"]:::tg
  n63["Fetch Log for Update"]:::gh
  n64["Merge YAML"]:::code
  n65["Has Existing File?"]:::cond
  n66["Update GitHub File"]:::gh
  n67["Create GitHub File"]:::gh
  n68["Fan Out Logged"]:::code
  n69["Log Confirmation"]:::tg
  n70["Log Failed"]:::tg
  n71["Poll Telegram Schedule"]:::trigger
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
  n71 --> n22
  n22 --> n23
  n23 --> n24
  n24 --> n25
  n25 -->|authorized| n27
  n25 -->|not authorized| n26
  n27 --> n32
  n32 -->|log| n63
  n32 -->|other| n33
  n33 -->|today| n50
  n33 -->|other| n34
  n34 -->|undo| n53
  n34 -->|other| n35
  n35 -->|cleanup| n36
  n35 -->|other| n37
  n37 -->|vision| n43
  n37 -->|other| n38
  n38 -->|ask| n40
  n38 -->|other| n39
  n39 -->|menu| n41
  n39 -->|help| n42
  n50 --> n51
  n51 --> n52
  n53 --> n54
  n54 --> n56
  n56 -->|yes| n57
  n56 -->|no| n62
  n57 -->|ok| n55
  n57 -->|error| n61
  n55 --> n58
  n58 -->|photo| n60
  n58 -->|photo| n59
  n58 -->|no photo| n60
  n43 --> n44
  n44 --> n45
  n45 --> n46
  n46 --> n47
  n47 --> n48
  n48 --> n49
  n63 --> n64
  n64 --> n65
  n65 -->|yes| n66
  n65 -->|no| n67
  n66 -->|ok| n68
  n66 -->|error| n70
  n67 -->|ok| n68
  n67 -->|error| n66
  n68 --> n69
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

