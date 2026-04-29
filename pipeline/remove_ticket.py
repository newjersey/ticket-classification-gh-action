#!/usr/bin/env python3
# remove_ticket.py — removes a single ticket from the project board by issue number.
#
# Usage:
#   python remove_ticket.py <issue_number>

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.project import get_project_item_id, remove_from_project

if len(sys.argv) != 2:
    print("Usage: python remove_ticket.py <issue_number>")
    sys.exit(1)

number = int(sys.argv[1])

item_id = get_project_item_id(number)
if not item_id:
    print(f"[SKIP] #{number} — not found on board")
    sys.exit(1)

remove_from_project(item_id)
print(f"[SUCCESS] #{number} removed from board")
