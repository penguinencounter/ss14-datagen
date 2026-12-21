#!/usr/bin/env bash

uv run main.py generators/starlight.json
mkdir -p formatted
jq <export_raw.json >formatted/raw.json
jq <export_partials.json >formatted/partials.json
jq <export_locales.json >formatted/locales.json
