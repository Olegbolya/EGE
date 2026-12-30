#!/usr/bin/env python3
"""Restore original font assets from the user's own source ZIP, not the internet.

This delivery contains no font binaries. Original CSS font declarations are
restored without overwriting the updated application styles. Only allowlisted
paths and SHA-256 digests are accepted. Run before rebuilding the beta site.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CSS = ('site/app/app.css', 'site/landing.css', 'site/app/vendor/katex/katex.min.css')
BEGIN = '/* RESTORED ORIGINAL FONT DECLARATIONS */'
END = '/* END RESTORED ORIGINAL FONT DECLARATIONS */'


def restore(archive: Path, destination: Path, *, dry_run=False):
    entries = json.loads((ROOT / 'scripts/source-font-manifest.json').read_text())
    pending = []
    with zipfile.ZipFile(archive) as source:
        names = source.namelist()
        def read_original(relative):
            matches = [n for n in names if n == relative or n.endswith('/' + relative)]
            if len(matches) != 1:
                raise ValueError(f'Expected exactly one source file: {relative}')
            data = source.read(matches[0])
            if len(data) > 10 * 1024 * 1024:
                raise ValueError('Unexpected source size')
            return data
        for entry in entries:
            relative = entry['path']
            target = (destination / relative).resolve()
            if destination.resolve() not in target.parents:
                raise ValueError('Destination escapes the project')
            data = read_original(relative)
            if hashlib.sha256(data).hexdigest() != entry['sha256']:
                raise ValueError(f'Unexpected SHA-256: {relative}')
            pending.append((target, data))
        for relative in CSS:
            target = destination / relative
            current = target.read_text(encoding='utf-8')
            current = re.sub(re.escape(BEGIN) + r'.*?' + re.escape(END) + r'\s*', '', current, flags=re.S)
            blocks = re.findall(r'@font-face\s*\{[^}]*\}', read_original(relative).decode('utf-8'))
            # Idempotent and safe when the script is rerun against original styles.
            current = re.sub(r'@font-face\s*\{[^}]*\}\s*', '', current)
            pending.append((target, (BEGIN + '\n' + '\n'.join(blocks) + '\n' + END + '\n' + current).encode('utf-8')))
    if not dry_run:
        for target, data in pending:
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(target.name + '.restore.tmp')
            tmp.write_bytes(data)
            tmp.replace(target)
    return {'verified_fonts': len(entries), 'css_files': len(CSS), 'written': not dry_run}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_zip', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    print(json.dumps(restore(args.source_zip, ROOT, dry_run=args.dry_run)))


if __name__ == '__main__':
    main()
