#!/usr/bin/env bash

uv run to_json.py export_sl_client.json ../ss14-datagen-cs-distrib/dist/starlight-dev-client.yml.gz
uv run to_json.py export_sl_server.json ../ss14-datagen-cs-distrib/dist/starlight-dev-server.yml.gz
