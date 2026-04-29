# api/features.py — shared ticket loading and text building logic used by the retraining layer.
# build_text() converts a ticket dict into the single string the model expects.
# get_classification_label() extracts the Routine/Non-Routine label from a ticket's labels list.
# load_tickets() reads all ticket JSONs and returns a DataFrame ready for training.

import json
import os
import pandas as pd
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import ROUTINE_LABEL, NON_ROUTINE_LABEL

TICKETS_DIR = "tickets/"

def build_text(ticket):
    # Joins all the key and value pairs and combines them into one string
    description_text = " ".join(
        f"{k} {v}" for k, v in ticket.get("description", {}).items()
    )
    # Joins the labels into one string and combines title, label, description into one final text string
    labels_text = " ".join(ticket.get("labels", []))
    return f"{ticket['title']} {labels_text} {description_text}"

def get_classification_label(ticket):
    """
    Extracts the Routine or Non-Routine label from a ticket's labels list.
    Returns the label string, or None if neither is present.
    Used by fetch_tickets.py to derive ground-truth status from the issue's GitHub labels.
    """
    for label in ticket.get("labels", []):
        if label in (ROUTINE_LABEL, NON_ROUTINE_LABEL):
            return label
    return None

def load_tickets(tickets_dir=TICKETS_DIR):
    rows = []
    for filename in os.listdir(tickets_dir):
        if not filename.endswith(".json"):
            continue

        with open(os.path.join(tickets_dir, filename)) as f:
            ticket = json.load(f)

        # Status is set directly from the issue's Routine/Non-Routine label by fetch_tickets.py
        str_status = ticket.get("status")
        if str_status not in (ROUTINE_LABEL, NON_ROUTINE_LABEL):
            continue

        text   = build_text(ticket)
        status = 1 if str_status == ROUTINE_LABEL else 0
        rows.append({"text": text, "status": status})

    return pd.DataFrame(rows)
