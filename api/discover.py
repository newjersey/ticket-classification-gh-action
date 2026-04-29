#!/usr/bin/env python3
# discover.py — fetches all field/option IDs for a given project number, and all
# label IDs for your issues repo. Run this whenever the project board changes or labels
# are renamed/added, then update config.py with the new values.
#
# Usage:
#   cd api/
#   python discover.py <project_number>

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.client import run_query
from config import REPO_OWNER, REPO_NAME

if len(sys.argv) != 2:
    print("Usage: python discover.py <project_number>")
    sys.exit(1)

project_number = int(sys.argv[1])

# For GitHub org accounts, use the organization query below.
query = f"""
query {{
  organization(login: "{REPO_OWNER}") {{
    projectV2(number: {project_number}) {{
      id
      title
      fields(first: 50) {{
        nodes {{
          ... on ProjectV2Field {{
            id
            name
          }}
          ... on ProjectV2SingleSelectField {{
            id
            name
            options {{
              id
              name
            }}
          }}
          ... on ProjectV2IterationField {{
            id
            name
          }}
        }}
      }}
    }}
  }}
}}
"""
data = run_query(query)
project = data['data']['organization']['projectV2']

# For personal GitHub accounts, comment out the organization query above and use the user query below.
# query = f"""
# query {{
#   user(login: "{REPO_OWNER}") {{
#     projectV2(number: {project_number}) {{
#       id
#       title
#       fields(first: 50) {{
#         nodes {{
#           ... on ProjectV2Field {{
#             id
#             name
#           }}
#           ... on ProjectV2SingleSelectField {{
#             id
#             name
#             options {{
#               id
#               name
#             }}
#           }}
#           ... on ProjectV2IterationField {{
#             id
#             name
#           }}
#         }}
#       }}
#     }}
#   }}
# }}
# """
# data = run_query(query)
# project = data['data']['user']['projectV2']

print(f"\nProject : {project['title']}")
print(f"Number  : {project_number}")
print(f"PROJECT_ID = \"{project['id']}\"")
print()
print("─" * 50)

for field in project['fields']['nodes']:
    # Nodes for unsupported field types come back as empty dicts
    if not field or not field.get('name'):
        continue

    print(f"\nField : {field['name']}")
    print(f"  ID  : {field['id']}")

    options = field.get('options')
    if options:
        print(f"  Options:")
        for opt in options:
            print(f"    {opt['name']:<20} {opt['id']}")

# --- Labels ---
# Fetches all labels from your issues repo so you can confirm label names match
# ROUTINE_LABEL and NON_ROUTINE_LABEL in config.py.
label_query = f"""
query {{
  repository(owner: "{REPO_OWNER}", name: "{REPO_NAME}") {{
    labels(first: 50) {{
      nodes {{
        id
        name
      }}
    }}
  }}
}}
"""

label_data = run_query(label_query)
labels = label_data['data']['repository']['labels']['nodes']

print()
print("─" * 50)
print(f"\nLabels ({REPO_OWNER}/{REPO_NAME}):\n")
for label in labels:
    print(f"  {label['name']:<30} {label['id']}")
