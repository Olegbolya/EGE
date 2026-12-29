#!/usr/bin/env python3
"""Build beta-only static site without public guest sample player or landing pages."""
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]

def build(dest: Path):
    if dest.exists():
        raise FileExistsError(f'{dest} already exists; choose an empty output path')
    shutil.copytree(ROOT/'site/app',dest/'app')
    shutil.copytree(ROOT/'site/vendor/fonts',dest/'vendor/fonts')
    js=dest/'app/app.js'
    text=js.read_text(encoding='utf-8')
    start=text.index('function openGuestPlayer() {')
    end=text.index('function renderBetaAuthView()',start)
    text=text[:start]+'function openGuestPlayer() { /* No public lessons in beta build. */ }\n\n'+text[end:]
    text=text.replace('if (state.idOptions?.beta) return renderBetaAuthView();','if (!state.idOptions.beta) return `<div class="auth-shell"><section class="card"><h2>Ошибка конфигурации закрытой беты</h2></section></div>`;\n  return renderBetaAuthView();')
    # No bypass using an existing legacy token against an accidentally non-beta API.
    text=text.replace('    const ref = extractRefParam();\n    if (ref)', '    if (!state.idOptions.beta) { state.idOptions = null; clearSession(); render(); return; }\n    const ref = extractRefParam();\n    if (ref)',1)
    js.write_text(text,encoding='utf-8')
    version = ROOT / 'site/version.txt'
    if version.exists():
        shutil.copy2(version, dest / 'version.txt')
    else:
        import hashlib
        (dest / 'version.txt').write_text(hashlib.sha256(js.read_bytes()).hexdigest()[:12] + chr(10))
    print(f'Beta-only static bundle: {dest}')

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=ROOT/'build/beta-site')
    build(p.parse_args().output)
