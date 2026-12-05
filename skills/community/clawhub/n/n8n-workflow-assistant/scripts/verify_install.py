"""Compare a trusted release ZIP to a selected local installation, without repairing it."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile


def compare(package, installed):
    installed = Path(installed).resolve()
    if not installed.is_dir():
        raise ValueError('Missing installation directory')
    result = {'artifact_role': 'install-comparison-report', 'importable_workflow': False,
              'same': [], 'different': [], 'missing': [], 'metadata': [],
              'scope': 'selected directory only; extra runtime files ignored; no changes or active-runtime detection'}
    with zipfile.ZipFile(package) as archive:
        seen = set()
        for info in archive.infolist():
            if info.is_dir():
                continue
            name = info.filename
            parts = PurePosixPath(name).parts
            if name in seen or name.startswith('/') or '\\' in name or ':' in name or '..' in parts:
                raise ValueError('Unsafe or duplicate archive path')
            seen.add(name)
            if len(seen) > 10000 or info.file_size > 100_000_000:
                raise ValueError('Archive too large')
            target = installed.joinpath(*parts)
            if target.is_symlink() or not target.resolve().is_relative_to(installed):
                raise ValueError('Installation path escapes directory')
            data = archive.read(info)
            if not target.is_file():
                result['missing'].append(name)
                continue
            actual = target.read_bytes()
            sha = lambda b: hashlib.sha256(b).hexdigest()
            key = 'same' if actual == data else 'different'
            result[key].append({'file': name, 'expected_sha256': sha(data), 'installed_sha256': sha(actual)})
            if name.endswith(('assets/skill-version.json', '.codebuddy-plugin/plugin.json')):
                fields = ('version', 'build_id')
                expected_meta = json.loads(data.decode('utf-8-sig'))
                actual_meta = json.loads(actual.decode('utf-8-sig'))
                result['metadata'].append({'file': name, 'expected': {k: expected_meta.get(k) for k in fields},
                                           'installed': {k: actual_meta.get(k) for k in fields}})
    result['matched'] = not result['different'] and not result['missing']
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('installed', type=Path)
    args = parser.parse_args()
    try:
        result = compare(args.package, args.installed)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result['matched'] else 1
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        print(json.dumps({'matched': False, 'tool_error': type(exc).__name__}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
