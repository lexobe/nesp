#!/usr/bin/env python3
"""One public repository pin for every new-deployment entry point.

TESTNET_CANDIDATE_COMMIT is non-secret release metadata, registered only after
the reviewed candidate is on main and its push CI succeeds. An empty pin never
permits a new public deployment; active-run recovery remains independent.
"""
import os
import re
import sys


def full_sha(value):
    return bool(re.fullmatch(r"[0-9a-f]{40}", value or ""))


def resolve_candidate(main_sha, release_pin, requested=""):
    # Preserve the explicit request for gate to reject a mismatch, rather than
    # silently turn an operator's B request into a deployment of A.
    return requested or (release_pin if full_sha(release_pin) else main_sha)


def new_deployment_blocker(candidate, release_pin):
    if not full_sha(release_pin):
        return "new deployment skipped: canonical TESTNET_CANDIDATE_COMMIT pin is absent or invalid"
    if candidate != release_pin:
        return "new deployment skipped: candidate %s does not match canonical pin %s" % (candidate, release_pin)
    return ""


if __name__ == "__main__":
    print(resolve_candidate(sys.argv[1], os.environ.get("TESTNET_CANDIDATE_COMMIT", ""),
                            os.environ.get("REQUESTED_CANDIDATE", "")))
