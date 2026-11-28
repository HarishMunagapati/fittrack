# FitTrack n8n workflow

Generated from [`n8n/workflows/fittrack.json`](../n8n/workflows/fittrack.json) by
`python3 n8n/workflows/diagram.py`. Re-run that command after changing the workflow.

**70 nodes** · 5 triggers · 14 branches ·
12 Code nodes · 12 GitHub nodes · 16 Telegram nodes ·
2 HTTP nodes.

Triggers: `Cron Breakfast`, `Cron Lunch`, `Cron Dinner`, `Water Reminder`, `Cleanup Expired Photos`.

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
  n17["Cleanup Expired Photos"]:::trigger
  n18["Find Expired Photos"]:::code
  n19["Delete Expired Photo"]:::gh
  n20["Authorized User?"]:::cond
  n21["Send Unauthorized Reply"]:::tg
  n22["Interpret Message"]:::code
  n23["Is Log Action?"]:::cond
  n24["Is Today Action?"]:::cond
  n25["Is Undo Action?"]:::cond
  n26["Is Cleanup Action?"]:::cond
  n27["Delete Cleanup Photo"]:::gh
  n28["Is Vision Action?"]:::cond
  n29["Is Ask Action?"]:::cond
  n30["Is Menu Action?"]:::cond
  n31["Ask For Meal"]:::tg
  n32["Send Menu"]:::tg
  n33["Help Message"]:::tg
  n34["Get Telegram File"]:::tg
  n35["Prepare Image"]:::code
  n36["Vision Analysis"]:::http
  n37["Store Image"]:::http
  n38["Parse Vision"]:::code
  n39["Confirm Vision"]:::tg
  n40["Fetch Today Summary"]:::gh
  n41["Summarize Today"]:::code
  n42["Today Summary Message"]:::tg
  n43["Fetch Today Undo"]:::gh
  n44["Remove Last Meal"]:::code
  n45["Fan Out Removed"]:::code
  n46["Has Meal to Undo?"]:::cond
  n47["Update After Undo"]:::gh
  n48["Has Photo to Delete?"]:::cond
  n49["Delete Photo"]:::gh
  n50["Undo Confirmation"]:::tg
  n51["Undo Failed"]:::tg
  n52["Nothing to Undo"]:::tg
  n53["Fetch Log for Update"]:::gh
  n54["Merge YAML"]:::code
  n55["Has Existing File?"]:::cond
  n56["Update GitHub File"]:::gh
  n57["Create GitHub File"]:::gh
  n58["Fan Out Logged"]:::code
  n59["Log Confirmation"]:::tg
  n60["Log Failed"]:::tg
  n61["Trigger Context - Breakfast"]:::node
  n62["Trigger Context - Lunch"]:::node
  n63["Trigger Context - Dinner"]:::node
  n64["Trigger Context - Water"]:::node
  n65["Trigger Context - Cleanup"]:::node
  n66["Config"]:::node
  n67["Route Trigger"]:::node
  n68["Telegram Trigger"]:::node
  n69["Trigger Context - Telegram Update"]:::node
  n0 --> n61
  n1 --> n2
  n2 --> n3
  n3 -->|not logged| n4
  n5 --> n62
  n6 --> n7
  n7 --> n8
  n8 -->|not logged| n9
  n10 --> n63
  n11 --> n12
  n12 --> n13
  n13 -->|not logged| n14
  n15 --> n64
  n17 --> n65
  n18 --> n19
  n20 -->|authorized| n22
  n20 -->|not authorized| n21
  n22 --> n23
  n23 -->|log| n53
  n23 -->|other| n24
  n24 -->|today| n40
  n24 -->|other| n25
  n25 -->|undo| n43
  n25 -->|other| n26
  n26 -->|cleanup| n27
  n26 -->|other| n28
  n28 -->|vision| n34
  n28 -->|other| n29
  n29 -->|ask| n31
  n29 -->|other| n30
  n30 -->|menu| n32
  n30 -->|help| n33
  n40 --> n41
  n41 --> n42
  n43 --> n44
  n44 --> n46
  n46 -->|yes| n47
  n46 -->|no| n52
  n47 -->|ok| n45
  n47 -->|error| n51
  n45 --> n48
  n48 -->|photo| n50
  n48 -->|photo| n49
  n48 -->|no photo| n50
  n34 --> n35
  n35 --> n36
  n36 --> n37
  n37 --> n38
  n38 --> n39
  n53 --> n54
  n54 --> n55
  n55 -->|yes| n56
  n55 -->|no| n57
  n56 -->|ok| n58
  n56 -->|error| n60
  n57 -->|ok| n58
  n57 -->|error| n56
  n58 --> n59
  n61 --> n66
  n62 --> n66
  n63 --> n66
  n64 --> n66
  n65 --> n66
  n66 --> n67
  n67 --> n1
  n67 --> n6
  n67 --> n11
  n67 --> n16
  n67 --> n18
  n67 --> n20
  n68 --> n69
  n69 --> n66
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

