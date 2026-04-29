#!/usr/bin/env python3
# retraining/fetch_tickets.py — reads feedback_store.json (produced by collect_feedback.py) and fetches
# the full content of each Updated ticket from GitHub. The ground-truth status is derived from the
# Routine or Non-Routine label on the issue (set by the daily pipeline). Each ticket is saved as a
# JSON file in tickets/, ready to be consumed by build_dataset.py for retraining.

import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.issues import fetch_issue
from api.features import get_classification_label

with open("feedback_store.json") as f:
    store = json.load(f)

numbers = store.get("updated", [])
print(f"Found {len(numbers)} tickets in feedback store — fetching content...")

os.makedirs("tickets", exist_ok=True)

saved = 0
for number in numbers:
    print(f"Fetching #{number}...")
    ticket = fetch_issue(number)

    if ticket is None:
        continue

    # Derive ground-truth status from the Routine/Non-Routine label on the issue
    status = get_classification_label(ticket)
    if status is None:
        print(f"  [SKIP] #{number} — no classification label found")
        continue

    ticket["status"] = status

    with open(f"tickets/ticket_{number}.json", "w", encoding="utf-8") as f:
        json.dump(ticket, f, indent=2, ensure_ascii=False)
    saved += 1

print(f"[SUCCESS] Saved {saved} tickets to tickets/")
