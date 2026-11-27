# FitTrack 🏋️‍♂️📊

FitTrack is a lightweight, static fitness and nutrition tracking dashboard designed around a **Local-First Markdown Workflow**. It provides sleek multi-metric performance analytics, dynamic time range filters, light/dark mode persistence, and a dedicated chronological daily logs viewer without requiring heavy frameworks or complex backend servers.

---

## 🌟 Key Features

1. **Markdown-First Workflow:**
   - Log your daily calories, itemized meals, macros, steps, workouts, and weights directly in structured Markdown files (`year/MMM/DD/YYYY-MM-DD.md`).
   - No interactive input forms on the dashboard—data is cleanly driven by your manual markdown logs.

2. **Dedicated Daily Logs Viewer (`logs.html`):**
   - A dedicated chronological page to review all past daily markdown entries in a clean code-styled layout.

3. **Consolidated Unified Toolbar (`index.html`):**
   - Switch between **Today**, **This Week**, **This Month**, **All Time**, or pick a **Custom Date Range** using an inline calendar picker.
   - Instantly updates both the dashboard metric cards (Calories, Nutrition/Macros, Steps & Workouts) and the analytics charts simultaneously.

4. **Multi-Metric Performance Analytics Canvas:**
   - Dual-axis custom HTML5 Canvas chart tracking **Weight**, **Calories**, and **Protein** (Achieved vs Target).
   - Interactive series toggles to show/hide specific metrics.
   - Hover tooltips showing exact values and dates.

5. **Automated Build & Deployment:**
   - Includes a Python data extraction script (`update_data.py`) that parses markdown files into structured JSON bridges (`data.json` and `logs.json`).
   - GitHub Actions workflow (`.github/workflows/deploy.yml`) automatically builds and commits updated data on every `git push`.

---

## 📂 Project Structure

```text
site-hfitness/
├── 2026/
│   └── Nov/
│       └── 27/
│           ├── user-img/          # Folder for progress and meal photos
│           └── 2026-11-27.md      # Daily markdown log
├── .github/
│   └── workflows/
│       └── deploy.yml             # GitHub Actions auto-build workflow
├── data.json                      # Parsed analytics bridge for charts
├── logs.json                      # Parsed chronological log bridge
├── index.html                     # Main dashboard view
├── logs.html                      # Dedicated daily logs viewer page
├── styles.css                     # Theme-aware CSS styles & variables
├── scripts.js                     # Dashboard logic, charts, and data loading
├── template.md                    # Template for new daily logs
└── update_data.py                 # Markdown-to-JSON extraction script
```

---

## 🚀 Getting Started & Local Development

### 1. Prerequisites
- Python 3.x installed on your machine.
- A modern web browser.

### 2. Run Locally
Clone the repository and spin up a lightweight local HTTP server:

```bash
python3 -m http.server 8081
```

Then open your browser and navigate to:
- **Dashboard:** [http://localhost:8081/index.html](http://localhost:8081/index.html)
- **Daily Logs:** [http://localhost:8081/logs.html](http://localhost:8081/logs.html)

---

## 📝 How to Add & Update Daily Logs

1. **Create a New Daily Log:**
   Copy the `template.md` file into your folder structure following the `YYYY/MMM/DD/` convention (e.g., `2026/Nov/28/2026-11-28.md`).

2. **Fill in Your Data:**
   Follow the format in `2026-11-27.md`:
   - Set the date and weight in the frontmatter.
   - Itemize your meals in the calorie breakdown table.
   - Record your steps and workouts.

3. **Regenerate JSON Data Bridges:**
   After writing or editing your markdown files, run the extraction script locally to update the JSON bridges:
   ```bash
   python3 update_data.py
   ```

4. **Push to GitHub:**
   Commit your changes and push to your repository:
   ```bash
   git add .
   git commit -m "feat: add daily log for Nov 28"
   git push
   ```
   *Note: The GitHub Actions workflow will automatically run `update_data.py` on push, ensuring your deployed site is always up-to-date.*
