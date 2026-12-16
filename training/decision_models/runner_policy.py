"""Validate the user's free-public-only trial boundary without dispatching work."""
from __future__ import annotations

from copy import deepcopy
from collections.abc import Mapping


FREE_PUBLIC_POLICY = {
    "mode": "free_public_only",
    "maximum_spend_usd": 0,
    "public_runners_only": True,
    "allowed_routes": ["github_standard_public", "huggingface_zerogpu_public_anonymous"],
    "paid_fallback": False,
    "prepaid_credits": False,
    "private_repository_minutes": False,
    "self_hosted_runners": False,
    "quota_identity_rotation": False,
    "quota_or_capacity_exhaustion": "defer",
    "unknown_cost_or_quota": "defer",
    "new_paid_storage": False,
}


def validate_policy(value: object) -> dict:
    """Reject a missing, broadened or ambiguously typed execution policy."""
    if not isinstance(value, dict) or set(value) != set(FREE_PUBLIC_POLICY):
        raise ValueError("missing or unsupported free-public runner policy")
    for key, expected in FREE_PUBLIC_POLICY.items():
        actual = value[key]
        if type(actual) is not type(expected) or actual != expected:
            raise ValueError("free-public runner policy violation: " + key)
    return deepcopy(value)


def verify_github_context(event: object, environment: Mapping[str, str]) -> dict:
    """Check the fixed public CI route; this does not authorize GPU inference.

    The workflow also gates the job on public visibility before allocation.
    This records platform context and detects configuration drift; it is not
    an independent provider billing attestation.
    """
    if not isinstance(event, dict):
        raise ValueError("GitHub event is missing")
    repository = event.get("repository")
    if not isinstance(repository, dict):
        raise ValueError("GitHub repository context is missing")
    if repository.get("private") is not False or repository.get("visibility") != "public":
        raise ValueError("only public repository runners are permitted")
    name = repository.get("full_name")
    if not isinstance(name, str) or not name or name != environment.get("GITHUB_REPOSITORY"):
        raise ValueError("GitHub repository identity does not match")
    required = {
        "GITHUB_ACTIONS": "true",
        "RUNNER_ENVIRONMENT": "github-hosted",
        "DECISION_RUNNER_LABEL": "ubuntu-24.04",
    }
    if any(environment.get(key) != expected for key, expected in required.items()):
        raise ValueError("only the fixed standard GitHub-hosted public runner is permitted")
    run_id = environment.get("GITHUB_RUN_ID", "")
    if not run_id.isascii() or not run_id.isdecimal():
        raise ValueError("GitHub run identity is missing")
    return {
        "route": "github_standard_public",
        "repository": name,
        "repository_visibility": "public",
        "runner_label": "ubuntu-24.04",
        "runner_environment": "github-hosted",
        "run_url": f"https://github.com/{name}/actions/runs/{run_id}",
        "maximum_spend_usd": 0,
        "inference_executed": False,
        "scope": "offline_contract_preflight_and_replay_only",
    }
