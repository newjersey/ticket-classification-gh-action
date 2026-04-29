#!/usr/bin/env python3
# api/issues.py — shared functions for fetching and labelling GitHub issues.
# fetch_issue() is the single place where ticket content is retrieved, so if the fields
# we pull or how we parse the body ever changes, it only needs to change here.
# add_label() is the single place where labels are applied to issues via the REST API.

import subprocess
import json
import re
import os
import requests
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import REPO_OWNER, REPO_NAME

REPO = f"{REPO_OWNER}/{REPO_NAME}"

# Module-level session singleton for REST API calls. Authenticated once on first use
# and reused across all add_label() calls in the same process — avoids opening a new
# TLS connection for every label application.
_rest_session = None


def _get_rest_session():
    global _rest_session
    if _rest_session is None:
        token = os.environ.get("GH_TOKEN")
        if not token:
            result = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
            if result.returncode == 0:
                token = result.stdout.strip()
        if not token:
            raise RuntimeError("No GitHub token found. Set GH_TOKEN or run 'gh auth login'")
        _rest_session = requests.Session()
        _rest_session.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        })
    return _rest_session


# Dynamically splits the markdown body into a dict based on ### sections.
# Works for any ticket type without hardcoded field mappings.
def parse_body(body):
    if not body:
        return {}
    result = {}
    for section in re.split(r'\n(?=### )', body.strip()):
        if '\n' in section:
            header, _, content = section.partition('\n')
            key = header.replace('### ', '').strip()
            value = content.strip()
            if value and value not in ['_No response_', 'None']:
                result[key] = value
    return result


def fetch_issue(number):
    # Uses the GitHub CLI to fetch the ticket by number and return the fields we need.
    # The gh CLI handles auth transparently so no token management is needed here.
    result = subprocess.run(
        ["gh", "issue", "view", str(number), "--repo", REPO,
         "--json", "number,title,labels,body"],
        capture_output=True, text=True
    )

    if result.returncode != 0 or not result.stdout.strip():
        print(f"[SKIP] #{number} — {result.stderr.strip()}")
        return None

    # Reshape the raw gh JSON into the ticket structure the rest of the pipeline expects.
    data = json.loads(result.stdout)
    return {
        "title":       data['title'],
        "labels":      [l['name'] for l in data.get('labels', [])],
        "description": parse_body(data.get('body', '')),
    }


def add_label(issue_number, label):
    # Apply a single label to an issue via the GitHub REST API.
    # Raises RuntimeError on failure so the caller can decide whether to retry or abort.
    resp = _get_rest_session().post(
        f"https://api.github.com/repos/{REPO}/issues/{issue_number}/labels",
        json={"labels": [label]},
    )
    if not resp.ok:
        raise RuntimeError(
            f"Failed to add label '{label}' to #{issue_number}: "
            f"{resp.status_code} {resp.json()}"
        )
