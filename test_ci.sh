#!/usr/bin/env bash

if [ "$DRY_RUN" != "" ]; then
    export REPO_LOCATION=/tmp/repo
    rm -rf /tmp/repo
else
    # shellcheck disable=SC2155
    export REPO_LOCATION=$(mktemp -d --tmpdir repo.XXXXXX)
fi

if [ "$1" = "" ]; then
    GENERATOR=generators/starlight-ci-dev.json
else
    GENERATOR="$1"
fi
echo "Clone target: $REPO_LOCATION"
echo "Generator file: $GENERATOR"

uv run ci_fetch.py "$GENERATOR" || exit 1
uv run main.py "$GENERATOR" || exit 2
mkdir -p formatted
jq <export_raw.json >formatted/raw.json
jq <export_partials.json >formatted/partials.json

if [ "$DRY_RUN" = "" ]; then
    rm -rf "$REPO_LOCATION/.git" || exit 3
    rm -r "$REPO_LOCATION"
fi
