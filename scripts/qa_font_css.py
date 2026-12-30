"""Optional QA-only font CSS from the user's original archive; never exports fonts."""
from pathlib import Path
import base64, hashlib, json, os, posixpath, re, zipfile
ROOT=Path(__file__).resolve().parents[1]


def original_font_css():
    source=os.environ.get('BETA_QA_ORIGINAL_SOURCE_ZIP')
    if not source:return ''
    expected={r['path']:r['sha256'] for r in json.loads((ROOT/'scripts/source-font-manifest.json').read_text())}
    blocks=[]
    with zipfile.ZipFile(source) as z:
        names=z.namelist()
        def read(rel):
            hits=[n for n in names if n==rel or n.endswith('/'+rel)]
            if len(hits)!=1:raise ValueError('Ambiguous original asset: '+rel)
            if z.getinfo(hits[0]).file_size>10*1024*1024:raise ValueError('Oversized original asset')
            return z.read(hits[0])
        for path in ('site/app/app.css','site/app/vendor/katex/katex.min.css'):
            for block in re.findall(r'@font-face\s*\{[^}]*\}',read(path).decode()):
                chosen=None
                for url in re.findall(r'url\(([^)]+)\)',block):
                    url=url.strip("\"'");rel=posixpath.normpath(posixpath.join(posixpath.dirname(path),url.split('?')[0]))
                    if rel in expected:
                        raw=read(rel)
                        if hashlib.sha256(raw).hexdigest()!=expected[rel]:raise ValueError('Original font digest mismatch')
                        extension=Path(rel).suffix[1:]
                        chosen='src:url(data:font/'+extension+';base64,'+base64.b64encode(raw).decode()+') format("'+extension+'");'
                        break
                if not chosen:raise ValueError('No allowlisted original font source in CSS block')
                blocks.append(re.sub(r'src\s*:[^;}]+;?',lambda _:chosen,block))
    return '\n'.join(blocks)
