"""docs/USER-GUIDE.md -> one self-contained HTML page (task 0050): a contents list, the pictures inside (data: URIs), no
network – so it opens offline, inside the app and in the web version.

    python3 tools/build_guide.py [out.html]      (default dist/guide.html)

Markdown used by the guide (a small part only): `## Heading {#anchor}`, paragraphs, `-` and `1.` lists, tables, `![alt](img/x.jpg)`,
`**bold**`, `*italic*`, `` `code` ``, `[text](url)`, and `<!-- covers: #id, … -->` comments (kept out of the page; the test
reads them to see which actions of tests/features.json a section names).
"""
import base64, html, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DOCS = os.path.join(ROOT, 'docs')
SRC = os.path.join(DOCS, 'USER-GUIDE.md')

CSS = """:root{--bg:#fff;--ink:#1a2326;--mut:#5b6b70;--line:#d7dfe0;--acc:#0b6b78;--soft:#eef2f1}
@media(prefers-color-scheme:dark){:root{--bg:#141a1c;--ink:#e6eded;--mut:#9fb0b4;--line:#2b3a3e;--acc:#5fc3d1;--soft:#1d2629}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:760px;margin:0 auto;padding:16px 16px 64px}h1{font-size:1.6em;margin:.4em 0}h2{font-size:1.25em;margin:1.8em 0 .5em;padding-top:.4em;border-top:1px solid var(--line)}
img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:8px;display:block;margin:.8em 0}
nav.toc{background:var(--soft);border-radius:10px;padding:8px 16px;margin:12px 0}nav.toc ol{margin:.3em 0;padding-left:1.3em}a{color:var(--acc)}
table{border-collapse:collapse;width:100%;margin:.8em 0}td,th{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
code{background:var(--soft);padding:0 .25em;border-radius:4px}li{margin:.25em 0}h2:target{background:var(--soft)}"""


def covers(md: str):
    """the ids / names the guide's `covers` comments list, per section anchor: {anchor: [..]}"""
    out, cur = {}, None
    for line in md.splitlines():
        m = re.match(r'##\s+.*\{#([\w-]+)\}', line)
        if m:
            cur = m.group(1)
            out.setdefault(cur, [])
        m = re.match(r'<!--\s*covers:(.*?)-->', line.strip())
        if m and cur:
            out[cur] += [x.strip() for x in m.group(1).split(',') if x.strip()]
    return out


def sections(md: str):
    return re.findall(r'^##\s+(.*?)\s*\{#([\w-]+)\}\s*$', md, re.M)


def images(md: str):
    return re.findall(r'!\[[^\]]*\]\(([^)]+)\)', md)


def links(md: str):
    return re.findall(r'(?<!!)\[[^\]]*\]\(([^)]+)\)', md)


def _inline(s: str, embed: bool) -> str:
    s = html.escape(s, quote=False)
    def img(m):
        src = m.group(2)
        if embed and not src.startswith('data:'):
            with open(os.path.join(DOCS, src), 'rb') as f:
                src = 'data:image/jpeg;base64,' + base64.b64encode(f.read()).decode()
        return f'<img src="{src}" alt="{html.escape(m.group(1))}" loading="lazy">'
    s = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', img, s)
    s = re.sub(r'(?<!!)\[([^\]]+)\]\(([^)]+)\)', lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    return s


def build(embed_images: bool = True) -> str:
    md = open(SRC, encoding='utf-8').read()
    lines, out, i = md.splitlines(), [], 0
    title = 'User guide'
    toc = ''.join(f'<li><a href="#{a}">{_inline(t, False)}</a></li>' for t, a in sections(md))
    body, para = [], []
    def flush():
        if para:
            body.append('<p>' + _inline(' '.join(para), embed_images) + '</p>')
            para.clear()
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if s.startswith('<!--'):
            flush(); i += 1; continue
        if not s:
            flush(); i += 1; continue
        m = re.match(r'(#{1,2})\s+(.*?)(?:\s*\{#([\w-]+)\})?$', s)
        if m:
            flush()
            n = len(m.group(1))
            if n == 1:
                title = m.group(2)
                body.append(f'<h1>{_inline(title, False)}</h1>')
                body.append('@@TOC@@')
            else:
                body.append(f'<h2 id="{m.group(3)}">{_inline(m.group(2), False)}</h2>')
            i += 1; continue
        if re.match(r'(\d+\.|-)\s', s):
            flush()
            tag = 'ol' if s[0].isdigit() else 'ul'
            items = []
            while i < len(lines) and re.match(r'(\d+\.|-)\s', lines[i].strip()):
                items.append(re.sub(r'^(\d+\.|-)\s+', '', lines[i].strip())); i += 1
            body.append(f'<{tag}>' + ''.join(f'<li>{_inline(x, embed_images)}</li>' for x in items) + f'</{tag}>')
            continue
        if s.startswith('|'):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')]); i += 1
            head, rest = rows[0], [r for r in rows[1:] if not set(''.join(r)) <= set('- :')]
            body.append('<table><tr>' + ''.join(f'<th>{_inline(c, embed_images)}</th>' for c in head) + '</tr>'
                        + ''.join('<tr>' + ''.join(f'<td>{_inline(c, embed_images)}</td>' for c in r) + '</tr>' for r in rest) + '</table>')
            continue
        if s.startswith('!['):
            flush(); body.append(_inline(s, embed_images)); i += 1; continue
        para.append(s); i += 1
    flush()
    page = '\n'.join(body).replace('@@TOC@@', f'<nav class="toc"><ol>{toc}</ol></nav>')
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(title)}</title><style>{CSS}</style></head><body><main>{page}</main></body></html>')


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'dist', 'guide.html')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(build())
    print('guide:', out, f'{os.path.getsize(out)/1024:.0f} KB')
