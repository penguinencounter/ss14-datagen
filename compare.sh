#!/usr/bin/env bash

action() {
    tmp1=$(mktemp --tmpdir tmp.XXXXXX.json)
    tmp2=$(mktemp --tmpdir tmp.XXXXXX.json)

    srcf1=$1
    srcf2=$2

    typeName=$3
    identifier=$4

    <"$srcf1" jq -S --arg identifier "$identifier" --arg typeName "$typeName" '.[] | select(.id == $identifier and .type == $typeName)' >"$tmp1"
    <"$srcf2" jq -S --arg identifier "$identifier" --arg typeName "$typeName" '.[] | select(.id == $identifier and .type == $typeName)' >"$tmp2"

    if [ -n "$VSCODE" ]; then
        code --reuse-window --diff "$tmp1" "$tmp2"
    else
        git diff --no-index "$tmp1" "$tmp2"
    fi

    echo "$tmp1 $tmp2"
}

if [[ "${BASH_SOURCE[0]}" != "${0}" ]]; then
    vscdiff() {
        VSCODE=yes action export_sl_client.json export_sl_server.json "$@"
    }
    termdiff() {
        VSCODE='' action export_sl_client.json export_sl_server.json "$@"
    }
    # shellcheck disable=SC2016
    echo 'registered `vscdiff type id` and `termdiff type id`'
else
    action "$@"
fi

