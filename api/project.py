#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.client import run_query
from config import REPO_OWNER, REPO_NAME, PROJECT_NUMBER, PROJECT_ID, STATUS_FIELD_ID, PENDING_OPTION_ID, UPDATED_OPTION_ID

def fetch_updated_tickets():
    """
    Loops through every item on the project board and collects issue numbers
    whose Status option ID matches UPDATED_OPTION_ID. Comparison is by ID,
    not name, so renaming the option on the board has no effect.

    Returns a list of issue numbers: [42, 43, ...]
    """
    results = []
    cursor  = None

    while True:
        kwargs = {"cursor": cursor} if cursor else {}
        # For GitHub org accounts, use the organization query below.
        query  = f"""
        query($cursor: String) {{
          organization(login: "{REPO_OWNER}") {{
            projectV2(number: {PROJECT_NUMBER}) {{
              items(first: 100, after: $cursor) {{
                pageInfo {{ hasNextPage endCursor }}
                nodes {{
                  content {{
                    ... on Issue {{ number __typename }}
                    ... on PullRequest {{ number __typename }}
                  }}
                  fieldValues(first: 20) {{
                    nodes {{
                      ... on ProjectV2ItemFieldSingleSelectValue {{
                        field {{ ... on ProjectV2SingleSelectField {{ id }} }}
                        optionId
                      }}
                    }}
                  }}
                }}
              }}
            }}
          }}
        }}
        """
        data  = run_query(query, **kwargs)
        items = data['data']['organization']['projectV2']['items']

        # For personal GitHub accounts, comment out the organization query above and
        # uncomment the user query below.
        # query  = f"""
        # query($cursor: String) {{
        #   user(login: "{REPO_OWNER}") {{
        #     projectV2(number: {PROJECT_NUMBER}) {{
        #       items(first: 100, after: $cursor) {{
        #         pageInfo {{ hasNextPage endCursor }}
        #         nodes {{
        #           content {{
        #             ... on Issue {{ number __typename }}
        #             ... on PullRequest {{ number __typename }}
        #           }}
        #           fieldValues(first: 20) {{
        #             nodes {{
        #               ... on ProjectV2ItemFieldSingleSelectValue {{
        #                 field {{ ... on ProjectV2SingleSelectField {{ id }} }}
        #                 optionId
        #               }}
        #             }}
        #           }}
        #         }}
        #       }}
        #     }}
        #   }}
        # }}
        # """
        # data  = run_query(query, **kwargs)
        # items = data['data']['user']['projectV2']['items']

        for node in items['nodes']:
            content = node.get('content', {})
            if content.get('__typename') == 'PullRequest':
                continue
            number = content.get('number')
            if not number:
                continue
            # Match by field ID and option ID — unaffected by display name changes
            for fv in node.get('fieldValues', {}).get('nodes', []):
                if (fv.get('field', {}).get('id') == STATUS_FIELD_ID and
                        fv.get('optionId') == UPDATED_OPTION_ID):
                    results.append(number)
                    break

        if not items['pageInfo']['hasNextPage']:
            break
        cursor = items['pageInfo']['endCursor']

    return results

def get_project_item_id(issue_number):
    # Query the issue directly for its project board memberships instead of scanning
    # the entire board.
    query = f"""
    query {{
      repository(owner: "{REPO_OWNER}", name: "{REPO_NAME}") {{
        issue(number: {issue_number}) {{
          projectItems(first: 100) {{
            nodes {{
              id
              project {{ number }}
            }}
          }}
        }}
      }}
    }}
    """
    data  = run_query(query)
    nodes = data['data']['repository']['issue']['projectItems']['nodes']

    for node in nodes:
        if node['project']['number'] == PROJECT_NUMBER:
            return node['id']

    return None

def get_issue_node_id(issue_number):
    query = f"""
    query {{
      repository(owner: "{REPO_OWNER}", name: "{REPO_NAME}") {{
        issue(number: {issue_number}) {{
          id
        }}
      }}
    }}
    """
    data = run_query(query)
    return data['data']['repository']['issue']['id']

def add_to_project(issue_node_id):
    query = f"""
    mutation {{
      addProjectV2ItemById(input: {{
        projectId: "{PROJECT_ID}"
        contentId: "{issue_node_id}"
      }}) {{
        item {{ id }}
      }}
    }}
    """
    data = run_query(query)
    return data['data']['addProjectV2ItemById']['item']['id']

def set_pending(item_id):
    query = f"""
    mutation {{
      updateProjectV2ItemFieldValue(input: {{
        projectId: "{PROJECT_ID}"
        itemId: "{item_id}"
        fieldId: "{STATUS_FIELD_ID}"
        value: {{ singleSelectOptionId: "{PENDING_OPTION_ID}" }}
      }}) {{
        projectV2Item {{ id }}
      }}
    }}
    """
    run_query(query)

def remove_from_project(item_id):
    # Removes a ticket from the project board — does not delete the issue itself.
    query = f"""
    mutation {{
      deleteProjectV2Item(input: {{
        projectId: "{PROJECT_ID}"
        itemId: "{item_id}"
      }}) {{
        deletedItemId
      }}
    }}
    """
    run_query(query)
