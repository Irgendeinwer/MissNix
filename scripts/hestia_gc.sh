#!/usr/bin/env bash
# Hestia v3.1.0 GC can delete protected manifests across refs (upstream #162).
# A preflight listing cannot exclude a concurrent writer, so this is dry-run only.
set -euo pipefail

: "${GITHUB_REF:?}" "${GITHUB_DEFAULT_BRANCH:?}" "${HESTIA_BIN:?}"

if [[ "$GITHUB_REF" != "refs/heads/$GITHUB_DEFAULT_BRANCH" ]]; then
  echo "::error::Hestia cache audits must run on the default branch"
  exit 1
fi

exec "$HESTIA_BIN" gc --dry-run
