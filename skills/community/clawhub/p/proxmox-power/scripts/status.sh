#!/usr/bin/env bash
# Report whether the server answers ping.
. "$(dirname "$0")/lib.sh"
if is_up 2; then
  echo "Server '$SERVER_NAME' is UP ($SERVER_HOST responds)."
else
  echo "Server '$SERVER_NAME' is DOWN or unreachable (no reply from $SERVER_HOST)."
fi
