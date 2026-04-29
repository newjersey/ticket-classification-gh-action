# config.py — single source of truth for all project constants.
# Run api/discover.py <project_number> to retrieve field/option/label IDs for your board,
# then copy the values into this file.

REPO_OWNER = ""    # your GitHub org or username
REPO_NAME  = ""    # repo where issues are filed

PROJECT_NUMBER = 0    # your GitHub project board number
PROJECT_ID     = ""   # project node ID — run api/discover.py to get this

# Status field IDs — all comparisons use IDs so renaming options on the board
# has no effect on the pipeline. Run api/discover.py to refresh these if the board changes.
STATUS_FIELD_ID   = ""   # run api/discover.py
PENDING_OPTION_ID = ""   # option ID for the "Pending" status
UPDATED_OPTION_ID = ""   # option ID for the "Reviewed/Updated" status

# Labels applied directly to issues by the pipeline.
# These must exist as labels on your GitHub repository.
ROUTINE_LABEL         = "Routine"
NON_ROUTINE_LABEL     = "Non-Routine"
CLASSIFICATION_LABELS = {ROUTINE_LABEL, NON_ROUTINE_LABEL}
