#!/usr/bin/env bash
# Prints a Prosody config snippet for one domain: the chat host, group chat rooms
# and file upload. It writes nothing; redirect the output to a file yourself.
# Usage: bash render-config.sh DOMAIN [HTTPS_PORT]
set -eu

domain="${1:-}"
port="${2:-5281}"

if ! [[ "$domain" =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*$ ]]; then
  echo "usage: render-config.sh DOMAIN [HTTPS_PORT]  (DOMAIN in lower case, e.g. chat.home.lan)" >&2
  exit 2
fi
if ! [[ "$port" =~ ^[0-9]{2,5}$ ]]; then
  echo "HTTPS_PORT must be a number" >&2
  exit 2
fi

cat <<CONFIG
-- Written for OpenClaw by the xmpp-server skill.
-- Chat host. Accounts are created with prosodyctl; open registration stays off.
VirtualHost "$domain"
  allow_registration = false

-- Group chat rooms (XEP-0045), e.g. team@conference.$domain
Component "conference.$domain" "muc"
  restrict_room_creation = "local"

-- File upload (XEP-0363): voice messages, images and documents.
Component "upload.$domain" "http_file_share"
  http_host = "$domain"
  http_external_url = "https://$domain:$port/"
  http_file_share_size_limit = 20*1024*1024
  http_file_share_daily_quota = 200*1024*1024
  http_file_share_expires_after = 60*60*24*30
CONFIG
