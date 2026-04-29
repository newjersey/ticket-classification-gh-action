#!/usr/bin/env python3
# retraining/collect_feedback.py — scans the project board and collects all tickets whose
# Status is "Updated" (meaning the ticket has been resolved and reviewed).
# Tickets with Status "Pending" or no status are ignored.
# Results are saved to feedback_store.json, read next by fetch_tickets.py.

import json
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.project import fetch_updated_tickets
from config import PROJECT_NUMBER

print(f"Scanning Project {PROJECT_NUMBER} for Updated tickets...")
updated = fetch_updated_tickets()
print(f"Found {len(updated)} Updated tickets.")

with open("feedback_store.json", "w") as f:
    json.dump({"updated": updated}, f, indent=2)

print("[SUCCESS] Saved to feedback_store.json")
