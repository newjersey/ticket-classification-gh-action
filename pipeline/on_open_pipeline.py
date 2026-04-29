#!/usr/bin/env python3
# on_open_pipeline.py — classifies a single ticket by issue number.
# Called by the GitHub Actions rtc-on-open workflow when a new issue is opened.
# Fetches the ticket, classifies it, applies the Routine/Non-Routine label,
# adds to the project board, and sets Status to Pending.
#
# Usage:
#   python on_open_pipeline.py <issue_number>

import sys
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from api.features import build_text
from api.issues import fetch_issue, add_label
from api.model import load_model, predict
from api.project import get_issue_node_id, get_project_item_id, add_to_project, set_pending
from config import CLASSIFICATION_LABELS

if len(sys.argv) != 2:
    print("Usage: python on_open_pipeline.py <issue_number>")
    sys.exit(1)

MODEL_PATH = os.path.join(REPO_ROOT, "retraining/testing/model/knn_model.pkl")
number     = int(sys.argv[1])

print(f"=== RTC On-Open Pipeline — Ticket #{number} ===\n")

print(f"Fetching #{number}...")
ticket = fetch_issue(number)
if ticket is None:
    print(f"[ERROR] Could not fetch #{number}")
    sys.exit(1)
print(f"  Title:  {ticket['title']}")
print(f"  Labels: {ticket['labels']}")

has_label = bool(set(ticket["labels"]) & CLASSIFICATION_LABELS)
on_board  = get_project_item_id(number) is not None

# Skip only if both the label and board entry are already present.
# Checking label alone would cause auto-reruns (see rerun-on-failure in rtc-on-open.yml)
# to skip tickets where the label was applied but the board step failed on the first attempt.
if has_label and on_board:
    print(f"  [SKIP] #{number} already classified and on board — nothing to do.")
    sys.exit(0)

# On a rerun where the label was already applied but the board step failed,
# this block is skipped and the existing label is read from the ticket instead.
if not has_label:
    print("\nLoading model...")
    knn = load_model(MODEL_PATH)

    print("Classifying...")
    label = predict(build_text(ticket), knn)
    print(f"  Prediction: {label}")

    print("\nApplying label...")
    add_label(number, label)
    print(f"  Label '{label}' added to #{number}")
else:
    label = next(l for l in ticket["labels"] if l in CLASSIFICATION_LABELS)
    print(f"  Label '{label}' already applied — skipping classification.")

# On a rerun where the label was applied but the board step previously failed,
# on_board is False so this block runs and completes the remaining step.
if not on_board:
    try:
        print("\nAdding to project board and setting Status to Pending...")
        item_id = add_to_project(get_issue_node_id(number))
        set_pending(item_id)
        print(f"  Added to project board with Status Pending")
    except Exception as e:
        print(f"  [ERROR] Board step failed: {e}")
        sys.exit(1)

print(f"\n[SUCCESS] #{number} classified as '{label}'.")
