#!/bin/sh
# BadDNS requests the start page of every host that a DNS record names, and it follows redirects to any host. After this
# change, it requests only the website of the name in KUDO_NAME, and it follows no redirect.
#   limit-baddns.sh .../baddns/lib/httpmanager.py
set -eu
sed -i -E -e 's/^import logging$/import logging\nimport os/' \
  -e 's/^(    async def (dispatchHttp|probe_tls_error)\(.*\):)$/\1\n        if self.target != os.environ.get("KUDO_NAME"):\n            return None/' \
  -e 's/\[True, False\] if not self\.skip_redirects else \[False\]/[False]/' "$1"
[ "$(grep -c 'KUDO_NAME' "$1")" = 2 ] && [ "$(grep -c '^import os$' "$1")" = 1 ] && grep -q 'follow_redirects_options = \[False\]$' "$1"
