"""Build and send a pinned distribution. All installation and checks run via SSH."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from single_lab.build import HERE, build, write_sums
from single_lab.memory import OVERLAY, choose_budget, parse_budget, render, warn_budget


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('compose', 'helm'))
    cli.add_argument('--dedicated-host', required=True, metavar='SSH_TARGET')
    cli.add_argument('-F', '--ssh-config')
    cli.add_argument('-p', '--port', type=int)
    cli.add_argument('--transport', choices=('https', 'skopeo'), default='https')
    cli.add_argument('--memory', type=parse_budget, metavar='GiB',
                     help='Total for all Compose containers, e.g. 20G (minimum 6G, auto 23G if available, otherwise 6G)')
    args = cli.parse_args()
    if args.mode == 'helm' and args.memory is not None:
        cli.error('--memory is for Compose only')
    if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.@-]*', args.dedicated_host):
        cli.error('Use a host alias or user@hostname')
    ssh = ['ssh', '-T', '-oBatchMode=yes', '-oStrictHostKeyChecking=yes',
           '-oForwardAgent=no', '-oConnectTimeout=20', '-oServerAliveInterval=20']
    if args.ssh_config:
        ssh += ['-F', args.ssh_config]
    if args.port:
        ssh += ['-p', str(args.port)]
    ssh.append(args.dedicated_host)
    for tool in ['ssh', 'curl', 'tar'] + (['skopeo'] if args.transport == 'skopeo' else []):
        if not shutil.which(tool):
            cli.error('Missing local tool: ' + tool)
    for path in (Path(tempfile.gettempdir()), Path.cwd(), Path.home()):
        if os.access(path, os.W_OK) and shutil.disk_usage(path).free >= 16 * 1024**3:
            os.environ['TMPDIR'] = str(path)
            break
    else:
        cli.error('Set TMPDIR to a disk with 16 GiB free')

    # Exercise the actual option parser without contacting any registry or host.
    checks = [
        ['--tmpdir', str(path), '--override-os', 'linux', '--override-arch', 'amd64',
         'copy', '--src-no-creds', '--retry-times', '3', '--preserve-digests'],
    ]
    if args.mode == 'helm':
        checks.append(['inspect', '--no-creds', '--retry-times', '3', '--raw'])
    for flags in (checks if args.transport == 'skopeo' else []):
        try:
            subprocess.run(['skopeo', *flags, '--help'], stdout=subprocess.DEVNULL,
                           check=True, timeout=15)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            cli.error('Unsupported Skopeo options. See references/single-lab.md '
                      '(tested with Skopeo 1.14.6).')

    def remote_script(name):
        cmd = 'bash -se -- ' + args.mode
        probe = args.mode == 'compose' and name == 'prepare.sh'
        with (HERE / name).open('rb') as script:
            result = subprocess.run(ssh + [cmd], stdin=script, check=True,
                                    stdout=subprocess.PIPE if probe else None)
        if probe:
            output = result.stdout.decode()
            print(output, end='', flush=True)
            values = re.findall(r'^COMPOSE_AVAILABLE_GIB=([0-9]+)$', output, re.M)
            if len(values) != 1:
                raise ValueError('Cannot determine available memory on the target')
            return choose_budget(int(values[0]), args.memory)

    print('Dedicated target:', args.dedicated_host, 'mode:', args.mode, flush=True)
    budget = remote_script('prepare.sh')
    with tempfile.TemporaryDirectory(prefix='oceanseek-', dir=path) as tmp:
        build(args.mode, Path(tmp), args.transport, memory_gib=budget)
        # A failed download must leave the target eligible for an immediate retry.
        checked = remote_script('prepare.sh')
        if checked != budget:
            # Downloads may take long enough for target availability to change.
            budget = checked
            (Path(tmp) / OVERLAY).write_text(render(budget))
            write_sums(Path(tmp))
        if budget is not None:
            print('Selected Compose budget: %d GiB' % budget, flush=True)
        remote_script('packages.sh')
        print('Publishing verified artifacts over SSH', flush=True)
        with subprocess.Popen(['tar', '-C', tmp, '-cf', '-', '.'], stdout=subprocess.PIPE) as tar:
            try:
                subprocess.run(ssh + ['cd "$HOME/oceanseek-lab" && tar -xf -'],
                               stdin=tar.stdout, check=True)
            finally:
                tar.stdout.close()
            if tar.wait():
                raise RuntimeError('Incomplete artifact transfer')
    cmd = ('cd "$HOME/oceanseek-lab" && sha256sum --quiet -c SHA256SUMS && '
           'timeout 5400 bash install.sh ' + args.mode)
    subprocess.run(ssh + [cmd], stdin=subprocess.DEVNULL, check=True)
    if budget is not None:
        warn_budget(budget)


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError, ValueError) as exc:
        sys.exit('FAILED: %s. Inspect the target before retrying. No automatic cleanup.' % exc)
