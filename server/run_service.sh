#!/usr/bin/env bash
#
# run_service.sh -- start or stop the InventorMCP service on the server, beside CEM_API (CEMENGAL/CEM_Workspace#68, #71).
#
# How it starts, what it may stop and its overrides (CEM_INVENTORMCP_PYTHON, _SERVICE_PORT, _CEM_API_CERT) are in the
# script of every software's service, CEM_PythonExtended/software_mcp/run_service.sh: here are only this one's names.
#
#     server/run_service.sh          # start it (in this terminal); Ctrl-C stops it
#     server/run_service.sh --stop   # stop it

set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec bash "$HERE/../../CEM_PythonExtended/software_mcp/run_service.sh" \
  --module cem_inventor_mcp --label InventorMCP --path /inventor --port 7448 --env CEM_INVENTORMCP --server-dir "$HERE" "$@"
