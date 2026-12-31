set -eo pipefail
# Default ACLs on the data disk can override umask even in a private shell.
root=/data/1/obd-resources/ocpfinal
mkdir -p /data/1/obd-resources
test "$(realpath /data/1/obd-resources)" = /data/1/obd-resources
mkdir -m 700 "$root"
private_root() {
    test -O "$root" && test ! -L "$root" && [[ $(stat -c %a "$root") == *700 ]]
}
private_root
JAVA_HOME=$(dirname "$(dirname "$(rpm -ql java-17-openjdk-headless | grep '/bin/java$' | head -1)")")
export JAVA_HOME PATH="$JAVA_HOME/bin:$PATH"
source /etc/profile.d/obd.sh
# The preflight checked this user's empty lab home. Ignore inherited OBD homes.
export OBD_HOME="$HOME"
unset IO_DEFAULT_CONFIRM
obd mirror list local
# OBD 4.7 stores each repository's enabled flag in mirror/remote/*.repo.
# Restore the exact files, including sections that were disabled to begin with.
remote="$HOME/.obd/mirror/remote"
[[ -d $remote && ! -L $remote ]]
saved=$(mktemp -d "$HOME/.obd/.ocp-mirrors.XXXXXXXX")
shopt -s nullglob
for repo in "$remote"/*.repo; do
    [[ -f $repo && ! -L $repo ]]
    cp -p -- "$repo" "$saved/"
done
shopt -u nullglob
restore_mirrors() {
    local original
    shopt -s nullglob
    for original in "$saved"/*.repo; do
        mv -f -- "$original" "$remote/" || exit 1
    done
    rmdir "$saved" || exit 1
}
trap restore_mirrors EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
obd mirror disable remote
for rpm in rpm/openjdk-jre*.rpm rpm/ocp-server-ce*.rpm rpm/oceanbase-ce-4*.rpm rpm/oceanbase-ce-utils*.rpm rpm/obproxy-ce*.rpm; do
    obd mirror clone "$rpm"
done
IO_DEFAULT_CONFIRM=1 obd cluster deploy ocpfinal -c config.yaml
private_root
base=$(cd "$(dirname "$0")" && pwd -P)
py=/usr/libexec/platform-python
"$py" "$base/hook.py" "$1" 2>&1 | "$py" "$base/redact.py" >start.log
