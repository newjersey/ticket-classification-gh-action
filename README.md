# Routine Ticket Classifier

Automated GitHub issue classifier that labels incoming tickets as **Routine** or **Non-Routine** the moment they are opened. Built on a Sentence Transformer + KNN pipeline with a self-contained feedback loop for continuous retraining.

## How it works

```
New issue opened (your-org/your-issues-repo)
    → trigger workflow fires → dispatches to classifier repo
        → rtc-on-open.yml fires → pipeline/on_open_pipeline.py → KNN Model → Routine/Non-Routine label on issue
                                                                      ↓
                                                  Team resolves ticket → Status set to Reviewed on project board
                                                                      ↓
                                              retraining/ → collect → fetch → build → train → new model
```

1. **Trigger workflow** (your issues repo): fires when an issue is opened or reopened, sends a `repository_dispatch` event to the classifier repo with the issue number
2. **rtc-on-open.yml** (classifier repo): receives the dispatch and runs `on_open_pipeline.py` on that issue immediately
3. **pipeline/on_open_pipeline.py**: classifies the ticket, applies the label, adds to the project board, sets Status to Pending. Skips if already classified (idempotent)
4. **Team feedback**: a team member resolves the ticket and sets its Status to Reviewed on the project board
5. **retraining/**: collects all Reviewed tickets, fetches their content, derives ground-truth labels from the Routine/Non-Routine label on the issue, rebuilds the dataset, and retrains the model


## Getting Started

> No pre-trained model is shipped with this repo. You will train one from your own labeled tickets in [step 9](#step-9--bootstrap-your-initial-model). Follow all steps in order the first time.


### Step 1: Create classification labels on your issues repo

The pipeline reads the `Routine` and `Non-Routine` labels directly from issues to derive ground truth during retraining. These labels must exist before anything can run.

1. Go to **your-org/your-issues-repo** on GitHub
2. Click **Issues → Labels → New label**
3. Create a label named exactly **`Routine`**
4. Create a label named exactly **`Non-Routine`**

> You can use different names. Just update `ROUTINE_LABEL` and `NON_ROUTINE_LABEL` in `config.py` to match.


### Step 2: Create a GitHub Project Board

The pipeline adds classified tickets to a project board and tracks their status. The board needs exactly two status options: **Pending** (set when a ticket is first classified) and **Reviewed** (set by your team when a ticket is resolved, which triggers retraining).

**Create the project:**

1. Go to **github.com/orgs/your-org/projects** (or **github.com/users/your-username/projects** for a personal account)
2. Click **New project** → choose **Table** layout → give it a name
3. Note the project number from the URL: `github.com/orgs/your-org/projects/`**`NUMBER`**

**Set up the Status field:**

GitHub Projects creates default status options (`Todo`, `In Progress`, `Done`). Rename and clean these up:

4. Click the **Status** column header → **Edit values**
5. Rename **`Todo`** → **`Pending`**
6. Rename **`Done`** → **`Reviewed`**
7. Delete **`In Progress`** (and any other default options)

> Only `Pending` and `Reviewed` should exist. Extra options will not break the pipeline but will clutter the board.

**Link the project to your issues repo:**

8. Inside the project, click the **`...`** menu (top right) → **Settings** → **Manage access** → add your issues repo

**Disable all project workflows:**

GitHub Projects has built-in automation (e.g. "Item closed", "Auto-archive items") that can silently override statuses the pipeline sets. Disable all of them:

9. Inside the project, click the **`...`** menu → **Workflows**
10. Disable every workflow listed


### Step 3: Clone the repo

```bash
git clone https://github.com/newjersey/ticket-classification-gh-action.git
cd ticket-classification-gh-action
```


### Step 4: Set up Python (macOS)

**Check if Homebrew is installed:**

```bash
brew --version
```

If the command is not found, install Homebrew first:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

**Check if Python 3 is already installed:**

```bash
python3 --version
```

If the command is not found or the version is below 3.9, install via Homebrew:

```bash
brew install python3
```

**Create and activate a virtual environment:**

```bash
python3 -m venv venv
source venv/bin/activate
which python3   # should show venv/bin/python3
```

> The virtual environment keeps this project's dependencies isolated from the rest of your machine. Always activate it before running any scripts.


### Step 5: Install dependencies

```bash
pip install -r requirements.txt
```

> This will take a minute. `sentence-transformers` and `torch` are the heavy ones.


### Step 6: Install and authenticate the GitHub CLI

```bash
# Install the GitHub CLI via Homebrew
brew install gh

# Log in (choose HTTPS when prompted, then authenticate via browser)
gh auth login

# Grant all required scopes in one step
gh auth refresh -s project
```

> `gh auth login` alone is not enough. The `project` scope (which includes read and write access to project boards) must be explicitly granted. Running `gh auth refresh -s project` after login handles this in one step.

> The pipeline uses `gh` to fetch issue content locally. In GitHub Actions, the `GH_TOKEN` environment variable is used instead. The CLI is only needed for local runs.


### Step 7: Fill in `config.py` (partial)

Before running `discover.py`, open `config.py` and fill in your repo details:

```python
REPO_OWNER = "your-org"          # your GitHub org or username
REPO_NAME  = "your-issues-repo"  # repo where issues are filed
```

Leave the IDs blank for now. `discover.py` will give you those values in the next step.


### Step 8: Run `discover.py` and finish filling in `config.py`

`discover.py` queries your project board and returns the exact field IDs and option IDs you need to paste into `config.py`. IDs are stable and don't change when you rename a field or option, which is why the pipeline uses them instead of display names.

```bash
# Run from the repo root (venv must be active)
python api/discover.py <project_number>   # use the number from step 2
```

The output looks like this:

```
Project : Your Project Name
Number  : 5
PROJECT_ID = "PVT_xxxxxxxxxxxx"

──────────────────────────────────────────────────
Field : Status
  ID  : PVTSSF_xxxxxxxxxxxx
  Options:
    Pending              xxxxxxxx
    Reviewed             yyyyyyyy

──────────────────────────────────────────────────
Labels (your-org/your-issues-repo):
  Routine                        LA_kwxxxxxxxxxx
  Non-Routine                    LA_kwxxxxxxxxxx
```

Open `config.py` and fill in each value from the output above:

```python
PROJECT_NUMBER = 5                             # from the URL / discover.py output
PROJECT_ID     = "PVT_xxxxxxxxxxxx"            # PROJECT_ID line above

STATUS_FIELD_ID   = "PVTSSF_xxxxxxxxxxxx"      # Field ID for Status
PENDING_OPTION_ID = "xxxxxxxx"                 # option ID for Pending
UPDATED_OPTION_ID = "yyyyyyyy"                 # option ID for Reviewed
```

`ROUTINE_LABEL` and `NON_ROUTINE_LABEL` default to `"Routine"` and `"Non-Routine"`. Only change these if you named your labels differently in step 1.

> **Personal vs org accounts:** `discover.py` and `api/project.py` ship with the `organization` query active. If you are on a personal GitHub account rather than an org, open both files and swap to the commented `user` query.

> Re-run `discover.py` any time you rename a field, rename a status option, or change your project number. Everything that breaks when names change is an ID in `config.py`. Nothing is hardcoded elsewhere.


### Step 9: Bootstrap your initial model

No model is shipped with this repo because it must be trained on your own tickets. You need at least ~30 labeled tickets to get started (more is better, aiming for a roughly even split of Routine and Non-Routine).

**Label some existing tickets:**

1. Go to your issues repo and open some closed or existing issues
2. Apply either the **`Routine`** or **`Non-Routine`** label to each one
3. Add each labeled issue to your project board and set its Status to **`Reviewed`**

**Train the model locally:**

All retraining scripts use relative paths and must be run from inside the `retraining/` directory:

```bash
cd retraining

python collect_feedback.py   # scans the board for Reviewed tickets → feedback_store.json
python fetch_tickets.py      # fetches full ticket content from GitHub → tickets/
python build_dataset.py      # builds training_data.csv from tickets/
python train.py              # trains ST + KNN → testing/model/knn_model.pkl
```

The trained model is saved to `retraining/testing/model/knn_model.pkl`. Commit this file. It is what the on-open workflow loads at classification time.

> **Troubleshooting:** If you see `ModuleNotFoundError: No module named 'numpy._core'` when running the pipeline, your numpy version doesn't match the one used to train the model. Re-run `python train.py` in your active virtual environment to fix it.

```bash
cd ..
git add retraining/testing/model/knn_model.pkl
git commit -m "chore: add initial trained model"
git push
```


### Step 10: Create and install a GitHub App

The workflows use a GitHub App to generate short-lived tokens that can act across both your issues repo and this classifier repo. A personal access token (PAT) would also work but is tied to a specific user account and has a fixed expiry. The App approach has no user dependency and tokens expire after 1 hour.

**Create the App:**

1. Go to **GitHub → Settings → Developer settings → GitHub Apps → New GitHub App**
2. Set **GitHub App name** to something like `rtc-classifier`
3. Set **Homepage URL** to your classifier repo URL
4. Under **Webhook**, uncheck **Active** (no webhooks needed)
5. Set the following **permissions**:
   - Repository permissions → **Issues**: Read & write
   - Repository permissions → **Contents**: Read & write
   - Repository permissions → **Metadata**: Read-only
   - Organization permissions → **Projects**: Read & write
6. Click **Create GitHub App**
7. On the App page, click **Generate a private key** and download the `.pem` file. Keep it safe.
8. Note the **App ID** shown at the top of the App page

**Install the App:**

1. On the App page, click **Install App**
2. Install it on **both** your issues repo and this classifier repo


### Step 11: Configure repository variables and secrets

**In your classifier repo** (Settings → Secrets and variables → Actions):

| Type | Name | Value |
|---|---|---|
| Variable | `ORG` | your GitHub org or username |
| Variable | `ISSUES_REPO` | the repo where issues are filed |
| Variable | `CLASSIFIER_REPO` | this repo's name |
| Secret | `RTC_APP_ID` | the App ID from step 10 |
| Secret | `RTC_APP_PRIVATE_KEY` | the full contents of the `.pem` file from step 10 |

**In your issues repo** (Settings → Secrets and variables → Actions):

| Type | Name | Value |
|---|---|---|
| Variable | `ORG` | your GitHub org or username |
| Variable | `CLASSIFIER_REPO` | this classifier repo's name |
| Secret | `RTC_TRIGGER_APP_ID` | the same App ID from step 10 |
| Secret | `RTC_TRIGGER_APP_PRIVATE_KEY` | the same `.pem` contents |

> The same GitHub App is used in both repos. You only create one App but register its credentials as secrets in both places.


### Step 12: Add the trigger workflow to your issues repo

Create `.github/workflows/rtc-trigger.yml` in your issues repo with the following content. This is what fires the classifier the moment a new issue is opened:

```yaml
name: RTC Trigger

on:
  issues:
    types: [opened, reopened]

jobs:
  dispatch:
    runs-on: ubuntu-latest
    steps:
      - name: Generate GitHub App token
        id: app-token
        uses: actions/create-github-app-token@v1
        with:
          app-id: ${{ secrets.RTC_TRIGGER_APP_ID }}
          private-key: ${{ secrets.RTC_TRIGGER_APP_PRIVATE_KEY }}
          owner: ${{ vars.ORG }}
          repositories: ${{ vars.CLASSIFIER_REPO }}

      - name: Dispatch to classifier repo
        uses: actions/github-script@v7
        with:
          github-token: ${{ steps.app-token.outputs.token }}
          script: |
            await github.rest.repos.createDispatchEvent({
              owner: '${{ vars.ORG }}',
              repo: '${{ vars.CLASSIFIER_REPO }}',
              event_type: 'issue_opened',
              client_payload: { issue_number: context.issue.number }
            });
```

Commit and push this file to your issues repo. From this point on, any new issue opened on that repo will be automatically classified.


## Classification Labels

| Label | Description |
|---|---|
| **Routine** | Quick, well-understood tickets that require minimal novel thought |
| **Non-Routine** | Tickets that require additional headspace, collaboration, or investigation |


## Directory Structure

```
ticket-classification-gh-action/
├── config.py                    # All project-wide constants (IDs, field IDs, option IDs)
├── requirements.txt             # Pinned Python dependencies
├── LICENSE
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── api/
│   ├── client.py                # Shared GraphQL executor (requests.Session, all GitHub API calls go through here)
│   ├── issues.py                # Fetches individual GitHub issues and applies labels via REST API
│   ├── project.py               # Project board queries (fetch Reviewed tickets, remove items)
│   ├── model.py                 # KNN model loading and prediction (Sentence Transformer encoder)
│   ├── features.py              # Ticket text building, label extraction, and dataset loading
│   └── discover.py              # Fetches all field IDs and option IDs for a given project number
├── pipeline/
│   ├── on_open_pipeline.py      # Classifies a single ticket by issue number (called by rtc-on-open.yml)
│   └── remove_ticket.py         # Removes a single ticket from the project board by issue number
└── retraining/
    ├── collect_feedback.py      # Scans project board for Reviewed tickets → feedback_store.json
    ├── fetch_tickets.py         # Fetches ticket content, derives status from issue label → tickets/
    ├── build_dataset.py         # Builds training_data.csv (all data, no split)
    ├── build_dataset_test.py    # Builds training_data.csv + testing_data.csv (80/20 split)
    ├── train.py                 # Trains ST + KNN and saves model to testing/model/
    └── evaluate.py              # Evaluates model on testing_data.csv, prints precision/recall
```


## `pipeline/on_open_pipeline.py`: Single Ticket Classification

Called by `rtc-on-open.yml` the moment a new issue is opened. Classifies the ticket, applies the label, adds to the project board, and sets Status to Pending. Skips if already classified (idempotent).

```bash
python pipeline/on_open_pipeline.py <issue_number>
```


## `pipeline/remove_ticket.py`: Remove a Single Ticket

Removes a single ticket from the project board by issue number.

```bash
python pipeline/remove_ticket.py <issue_number>
```


## GitHub Actions

| Workflow | File | Trigger |
|---|---|---|
| RTC Trigger | your-issues-repo `.github/workflows/rtc-trigger.yml` | Issue opened or reopened |
| RTC On-Open | `.github/workflows/rtc-on-open.yml` | `repository_dispatch: issue_opened` |
| RTC Retraining Pipeline | `.github/workflows/rtc-retraining-pipeline.yml` | Every Monday 9am UTC |
| Rerun | `.github/workflows/rerun.yml` | `workflow_dispatch` (triggered automatically by RTC On-Open on failure) |

See the [Getting Started](#getting-started) guide for full setup instructions including the trigger workflow, App credentials, and repository variables.

To trigger a manual run: go to the repo on GitHub → **Actions** tab → select the workflow → **Run workflow**.


## `api/`: Shared API Layer

All modules in `pipeline/` and `retraining/` import from here. Nothing outside `api/` talks to GitHub directly.

### `api/client.py`

Single entry point for all GitHub GraphQL calls. Uses a `requests.Session` singleton so the TCP connection and TLS handshake to `api.github.com` happen once and are reused across all calls in the same process. Raises `GitHubAPIError` on HTTP errors and on GraphQL-level errors (HTTP 200 with an `errors` array). Falls back to `gh auth token` if `GH_TOKEN` is not set in the environment.

### `api/issues.py`

Fetches a GitHub issue by number using the `gh` CLI and applies labels via the REST API.

```python
from api.issues import fetch_issue, add_label

ticket = fetch_issue(42)
# {
#   "title": "Issue title here",
#   "labels": ["Routine", "access-request"],
#   "description": {
#     "Summary": "What the user described...",
#     "Steps to Reproduce": "..."
#   }
# }

add_label(42, "Routine")
```

`parse_body()` splits the issue body on `### Section Header` markers and drops empty fields and GitHub placeholders (`_No response_`, `None`).

### `api/project.py`

Project board queries.

| Function | What it does |
|---|---|
| `fetch_updated_tickets()` | Returns `[issue_number, ...]` for all items on the board whose Status option ID matches `UPDATED_OPTION_ID` |
| `get_project_item_id(issue_number)` | Queries the issue directly for its project board memberships |
| `add_to_project(issue_node_id)` | Adds an issue to the project board, returns the project item ID |
| `set_pending(item_id)` | Sets a project item's Status to Pending |
| `remove_from_project(item_id)` | Removes a ticket from the board (does not delete the issue) |

`fetch_updated_tickets()` matches by field ID and option ID rather than display name, so renaming the Status field or its options on the board has no effect on the pipeline.

### `api/model.py`

Loads the saved KNN model and runs predictions using the Sentence Transformer encoder (`nomic-ai/nomic-embed-text-v1.5`). The `SentenceTransformer` instance is a module-level singleton, loaded once on first call and reused for every subsequent prediction in the same process.

```python
from api.model import load_model, predict

knn = load_model("knn_model.pkl")
label = predict("provision account for new hire", knn)
# "Routine" or "Non-Routine"
```

### `api/discover.py`

Run this whenever the project board changes or labels are renamed/added to retrieve all field IDs, option IDs, and label IDs. Use the output to update `config.py`.

```bash
python api/discover.py <project_number>
```

### `api/features.py`

Converts ticket dicts into the flat text strings the model expects, extracts classification labels, and loads the full `tickets/` directory into a DataFrame.

```python
from api.features import build_text, get_classification_label, load_tickets

text  = build_text(ticket)               # "title labels description all in one string"
label = get_classification_label(ticket) # "Routine", "Non-Routine", or None
df    = load_tickets()                   # DataFrame with columns: text, status (1=Routine, 0=Non-Routine)
```


## `retraining/`: Model Retraining

All retraining scripts use relative paths and must be run from inside the `retraining/` directory.

### Standard retraining workflow (production)

```bash
cd retraining

# 1. Collect Reviewed tickets from the project board → feedback_store.json
python collect_feedback.py

# 2. Fetch full ticket content, derive status from issue label → tickets/
python fetch_tickets.py

# 3. Build training CSV (all data, no held-out split)
python build_dataset.py

# 4. Train the model → testing/model/knn_model.pkl
python train.py
```

### Evaluation workflow (before deploying a new model)

```bash
cd retraining

# Steps 1–2 same as above, then:

# 3. Build training + test CSVs with an 80/20 stratified split
python build_dataset_test.py

# 4. Train on the training split
python train.py

# 5. Evaluate on the held-out test set
python evaluate.py
```

### Script reference

| Script | Input | Output |
|---|---|---|
| `collect_feedback.py` | Project board | `feedback_store.json` |
| `fetch_tickets.py` | `feedback_store.json` + GitHub issue labels | `tickets/ticket_<n>.json` |
| `build_dataset.py` | `tickets/` | `training_data.csv` |
| `build_dataset_test.py` | `tickets/` | `training_data.csv` + `testing_data.csv` |
| `train.py` | `training_data.csv` | `testing/model/knn_model.pkl` |
| `evaluate.py` | `testing_data.csv` + model | precision/recall report |

### Ticket JSON format

```json
{
  "title": "Provision account for new hire",
  "labels": ["Routine", "access-request"],
  "description": {
    "Summary": "New employee starting Monday needs...",
    "Steps to Reproduce": "..."
  },
  "status": "Routine"
}
```

The `status` field is derived from the Routine or Non-Routine label on the issue, with no separate feedback field. If neither label is present, the ticket is skipped.


## `config.py`

Single source of truth for all project constants. Fill in `REPO_OWNER` and `REPO_NAME` first, then run `python api/discover.py <project_number>` to retrieve field and option IDs, then copy the remaining values here.

| Constant | Description |
|---|---|
| `REPO_OWNER` | GitHub org or username |
| `REPO_NAME` | Repo where issues are filed |
| `PROJECT_NUMBER` | Project board number |
| `PROJECT_ID` | Project node ID |
| `STATUS_FIELD_ID` | Status field ID |
| `PENDING_OPTION_ID` | Option ID for Pending status |
| `UPDATED_OPTION_ID` | Option ID for Reviewed/Updated status |
| `ROUTINE_LABEL` | GitHub label name for routine tickets |
| `NON_ROUTINE_LABEL` | GitHub label name for non-routine tickets |

All Status field comparisons use IDs, so renaming fields or options on the board only requires updating this file. Nothing else breaks.


## Model: Sentence Transformer + KNN

The classifier uses `nomic-ai/nomic-embed-text-v1.5` (Sentence Transformer) to encode ticket text into dense embeddings, fed into a KNN classifier (k=3, cosine distance). Input is capped at 512 tokens.

### Why not TF-IDF

The original model used TF-IDF + KNN. TF-IDF scores words by frequency with no understanding of meaning. Two tickets saying "provision access for new employee" and "set up account for incoming hire" look almost completely different to TF-IDF because the words don't overlap, even though they describe the same Routine task. On ~100 training tickets the vectors are too sparse and noisy, which is why TF-IDF + KNN landed at 50% accuracy, essentially a coin flip.

Sentence Transformer encodes text into dense embeddings that capture semantic meaning. Tickets with similar intent cluster together regardless of exact word choice, which is what KNN needs to work well.

### Results (100 train, 20 test)

|  | TF-IDF + KNN | MiniLM + KNN | Nomic + KNN |
|---|---|---|---|
| Routine precision | 0.44 | 0.54 | 0.60 |
| Routine recall | 0.44 | 0.78 | 0.89 |
| Non-Routine precision | 0.55 | 0.71 | 0.80 |
| Model size | 0.33 MB | 0.24 MB | 0.24 MB |
| Latency | 0.5 ms | 9.6 ms | 38.6 ms |

Nomic improves Routine recall (0.78 → 0.89) and Non-Routine precision (0.71 → 0.80) over MiniLM. The 38.6ms latency is acceptable for a batch retraining job.

### Why not DistilBERT

DistilBERT fine-tuning was also tested. It achieved 60% accuracy but with a Non-Routine recall of 0.27, correctly identifying only 3 of 11 Non-Routine tickets and defaulted to predicting Routine for everything else. This is a data problem: DistilBERT needs significantly more labeled examples to fine-tune effectively (several hundred resolved tickets). It also weighs 256MB on disk vs 0.24MB for ST + KNN.

Fine-tuning DistilBERT becomes viable once the feedback loop has accumulated several hundred resolved tickets.


## Requirements

- `gh` CLI installed and authenticated (`gh auth login` + `gh auth refresh -s project`)
- Read/write access to your issues repo and project board

**Python dependencies:**
```bash
pip install -r requirements.txt
```

Includes `pandas`, `scikit-learn`, `sentence-transformers`, `einops`, and `requests`.
