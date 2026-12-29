#!/bin/sh
# Downloads something for the image and stops the build if it is not exactly the expected version.
#   fetch URL SHA256 FILE                      one file
#   fetch --git OWNER/NAME TAG COMMIT FOLDER   one tag of a GitHub repository, without its history
set -eu
if [ "$1" = --git ]; then
  git clone -q -c advice.detachedHead=false --depth 1 --branch "$3" "https://github.com/$2.git" "$5"
  [ "$(git -C "$5" rev-parse HEAD)" = "$4" ] || { echo "$2 $3 is not the expected commit" >&2; exit 1; }
  rm -rf "$5/.git" "$5/.github"
else
  curl -fsSL --proto '=https' --retry 3 -o "$3" "$1"
  echo "$2  $3" | sha256sum -c -
fi
