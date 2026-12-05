#!/usr/bin/env bash
# Cleanly shut down the server over SSH using a key that the server pins to a
# forced shutdown command (see setup-key.sh), then wait for it to go quiet.
. "$(dirname "$0")/lib.sh"
if ! is_up 2; then echo "Server '$SERVER_NAME' is already off or unreachable (no reply from $SERVER_HOST)."; exit 0; fi
if [ ! -f "$SSH_KEY" ]; then echo "ERROR: shutdown key $SSH_KEY not found. Run setup-key.sh first."; exit 2; fi

out=$(ssh -i "$SSH_KEY" -o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=10 \
      -o StrictHostKeyChecking=accept-new "$SSH_USER@$SERVER_HOST" shutdown 2>&1)
rc=$?
# rc 255 = ssh itself failed. A server dropping the connection mid-shutdown can
# also give 255, so only treat it as failure if the server is clearly still up.
if [ $rc -eq 255 ]; then
  if echo "$out" | grep -qiE "permission denied|could not resolve|connection refused|timed out|no route|host key verification"; then
    echo "ERROR: shutdown NOT sent; SSH failed: $(echo "$out" | grep -v '^Warning: Permanently added' | tail -n1)"
    echo "If this says 'Permission denied', the shutdown key isn't installed on the server yet (run setup-key.sh for the line to add)."
    exit 2
  fi
fi

polls=$(( SHUTDOWN_TIMEOUT / 5 ))
for i in $(seq 1 "$polls"); do
  sleep 5
  if ! is_up 1; then echo "Server '$SERVER_NAME' is shutting down / off after ~$((i*5))s."; exit 0; fi
done
echo "Shutdown command was accepted, but the server still answers after ${SHUTDOWN_TIMEOUT}s. Guests may still be stopping; check the Proxmox UI."
exit 1
