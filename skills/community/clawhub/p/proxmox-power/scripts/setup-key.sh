#!/usr/bin/env bash
# Create the dedicated shutdown key (if missing) and print the authorized_keys
# line to add on the server. The line restricts the key to running shutdown only.
. "$(dirname "$0")/lib.sh"
if [ ! -f "$SSH_KEY" ]; then
  mkdir -p "$(dirname "$SSH_KEY")"
  ssh-keygen -t ed25519 -N "" -C "openclaw-proxmox-power-shutdown" -f "$SSH_KEY" >/dev/null
  echo "Created key $SSH_KEY"
fi
echo "On the server, append this line to ~$SSH_USER/.ssh/authorized_keys:"
echo
echo "command=\"/sbin/shutdown -h now\",no-port-forwarding,no-X11-forwarding,no-agent-forwarding,no-pty $(cat "$SSH_KEY.pub")"
