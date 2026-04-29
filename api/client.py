#!/usr/bin/env python3
# api/client.py — shared GraphQL executor used by all files that talk to the GitHub API.
# Every GraphQL call across the project goes through run_query() so that if we ever
# need to change how we authenticate or handle errors, there is one place to do it.

import os
import subprocess
import requests


# Raised on any GitHub API failure — HTTP errors, GraphQL-level errors, or missing auth.
# Using a dedicated exception means callers can catch, retry, or re-raise with context.
class GitHubAPIError(Exception):
    pass


# Module-level session singleton. None until the first run_query() call, then reused
# for every subsequent call in the same process. Holds the Authorization header so
# the token is looked up exactly once.
_session = None


def _get_token():
    # GitHub Actions sets GH_TOKEN automatically — this is the primary auth path in CI.
    token = os.environ.get("GH_TOKEN")
    if not token:
        # For local development: if GH_TOKEN isn't set, ask the gh CLI for its stored
        # token. gh auth token just prints the token string — no API calls, so it's fast.
        result = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
        if result.returncode == 0:
            token = result.stdout.strip()
    if not token:
        raise GitHubAPIError("No GitHub token found. Set GH_TOKEN or run 'gh auth login'")
    return token


def _get_session():
    # Lazy singleton: create the session on first use, return it on every subsequent call.
    # requests.Session maintains a connection pool to api.github.com — the TCP connection
    # and TLS handshake happen once and are reused across all run_query() calls in this process.
    global _session
    if _session is None:
        _session = requests.Session()
        # Set auth and content-type once on the session so every request inherits them
        # automatically — no need to pass headers on individual calls.
        _session.headers.update({
            "Authorization": f"Bearer {_get_token()}",
            "Content-Type": "application/json",
        })
    return _session


def run_query(query, **variables):
    # Send the GraphQL query to GitHub's API endpoint.
    # variables are passed as keyword arguments (e.g. cursor="abc123") and packed into
    # the JSON body as {"query": ..., "variables": {"cursor": "abc123"}}, which is how
    # GitHub's GraphQL API resolves $cursor and other parameters in the query string.
    resp = _get_session().post(
        "https://api.github.com/graphql",
        json={"query": query, "variables": variables},
    )

    # Raises requests.HTTPError on 4xx/5xx responses (e.g. 401 Unauthorized, 403 Forbidden).
    resp.raise_for_status()

    data = resp.json()

    # GitHub's GraphQL API can return HTTP 200 with an "errors" array when a query
    # partially fails or references a node that doesn't exist. We raise here so callers
    # always get either clean data or an exception — never a silent bad response.
    if "errors" in data:
        raise GitHubAPIError(data["errors"])

    return data
