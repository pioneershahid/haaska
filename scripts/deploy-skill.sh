#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
skill_id="${1:?Usage: bash scripts/deploy-skill.sh SKILL_ID [--account-linking]}"
profile="${ASK_PROFILE:-default}"
case "${2:-}" in
  '') exec ask smapi update-skill-manifest --profile "$profile" --skill-id "$skill_id" --stage development \
        --manifest "file:$root/skill/manifest.json" ;;
  --account-linking)
    account_linking="${ACCOUNT_LINKING_FILE:-$root/skill/account-linking.json}"
    "${PYTHON:-python}" - "$account_linking" <<'PY'
import json
from pathlib import Path
import sys

try:
    request = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))["accountLinkingRequest"]
    for key in ("clientId", "clientSecret"):
        value = request.get(key)
        if not isinstance(value, str) or not value.strip() or value.startswith("REPLACE_WITH_"):
            raise ValueError(f"{key} must be configured")
except (OSError, KeyError, TypeError, ValueError):
    raise SystemExit("Supply a private account-linking JSON file with a client ID and secret.")
PY
    revision=()
    if [[ -n "${ACCOUNT_LINKING_ETAG:-}" ]]; then
      revision=(--if-match "$ACCOUNT_LINKING_ETAG")
    fi
    exec ask smapi update-account-linking-info --profile "$profile" --skill-id "$skill_id" --stage development \
      --account-linking-request "file:$account_linking" "${revision[@]}" ;;
  *) exit 2 ;;
esac
