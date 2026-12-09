#!/usr/bin/env bash
# Usage: trusted_commit.sh COMMIT
#
# Exit 0 when COMMIT may run with the signing mnemonic: it is on main (an ancestor of the tip of origin/main, or the tip)
# and CI passed on its push to main. The run records on the testnet-state branch name the commit a signing job falls back
# to, and that branch is not protected, so its word alone is not enough. Needs GH_TOKEN with actions: read.
set -euo pipefail
c=${1:-}
if ! [[ $c =~ ^[0-9a-f]{40}$ ]]; then
  echo "untrusted commit: '$c' is not a full commit sha" >&2
  exit 1
fi
if [ "$(git rev-parse --is-shallow-repository)" = true ]; then
  git fetch -q --no-tags --unshallow origin main
else
  git fetch -q --no-tags origin main
fi
main=$(git rev-parse FETCH_HEAD)
if ! git merge-base --is-ancestor "$c" "$main" 2>/dev/null; then
  echo "untrusted commit: $c is not on main ($main)" >&2
  exit 1
fi
run=$(gh run list -R "${GITHUB_REPOSITORY:-lexobe/nesp}" --workflow ci.yml --branch main --event push --commit "$c" \
      --status success --limit 1 --json databaseId --jq '.[0].databaseId // empty')
if [ -z "$run" ]; then
  echo "untrusted commit: CI never passed on the push of $c to main" >&2
  exit 1
fi
echo "trusted commit $c: on main $main, CI run $run"
