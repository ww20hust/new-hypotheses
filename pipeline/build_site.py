#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the static site into ./site from hypotheses/**/*.json + data/plan + pipeline/assets.
Usage: python3 pipeline/build_site.py [--allow-missing]
"""
import json, os, re, sys, shutil, html, pickle, glob, collections, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chapters import all_chapters, FIELDS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'site')
ASSETS = os.path.join(ROOT, 'pipeline', 'assets')
FONTS = os.path.join(ROOT, 'pipeline', 'fonts')
DATA = os.path.join(ROOT, 'data')
ALLOW_MISSING = '--allow-missing' in sys.argv
SITE_NAME = 'New Hypotheses from Everyday Unpadded Research'
SITE_SHORT = 'Everyday Unpadded Research'
SITE_URL = os.environ.get('SITE_URL', 'https://ww20hust.github.io/new-hypotheses/')
if not SITE_URL.endswith('/'): SITE_URL += '/'
BUILD_DATE = '2026-12-19'

FIELD_META = {
 'biomed':   dict(slug='biomedicine',  short='Biomedicine & Health',    roman='01', blurb='Cancer, immunity, infection, metabolism, ageing and the evidence base of clinical medicine — where mechanism meets patients and populations.'),
 'molecular':dict(slug='molecular',    short='Molecular & Cellular Life',roman='02', blurb='Genes, RNAs, proteins, organelles and cells — how living systems are built, regulated, inherited and engineered.'),
 'brain':    dict(slug='brain-mind',   short='Brain, Mind & Behaviour',  roman='03', blurb='Circuits, cognition, mental health and the technologies that read and write the nervous system.'),
 'planet':   dict(slug='planet',       short='Evolution, Ecology & Planet', roman='04', blurb='How life evolves, how ecosystems work, how plants feed the world, and how the biosphere meets climate and chemistry.'),
 'matter':   dict(slug='matter',       short='Matter, Computation & Engineering', roman='05', blurb='AI for science, materials and energy, quantum and photonics, soft matter, robotics and the engineering of health and planet.'),
}

def esc(s): return html.escape(str(s) if s is not None else '', quote=True)
FCLS = {'biomed': 'bio', 'molecular': 'mol', 'brain': 'brn', 'planet': 'pln', 'matter': 'mat'}
def fc(f): return 'f-' + FCLS.get(f, f)

def inline_md(s):
    """Escape then apply minimal inline markdown: **strong**, *em*, `code`."""
    s = esc(s or '')
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'\*([A-Za-z][A-Za-z0-9-]+)\*(?=s\b)', r'<em>\1</em>', s)
    s = re.sub(r'(?<![A-Za-z0-9*])\*(?!\s)([^*]+?)(?<!\s)\*(?![A-Za-z0-9*])', r'<em>\1</em>', s)
    return s

def md_plain(s):
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s or '')
    s = re.sub(r'[*_`#>]', '', s)
    return re.sub(r'\s+', ' ', s).strip()

CITE_RE = re.compile(r'\[(\d+(?:\s*[,–\-]\s*\d+)*)\](?!\()')
def render_prose(text, coffee=''):
    """Editorial prose -> HTML paragraphs with citation links. Supports **bold**, *em*, `code`, [n] citations, 'CO' paragraph breaks."""
    text = (text or '').strip()
    parts = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
    out = []
    for p in parts:
        p = esc(p).replace('\n', ' ')
        p = re.sub(r'`([^`]+)`', r'<code>\1</code>', p)
        p = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', p)
        p = re.sub(r'\*([A-Za-z][A-Za-z0-9-]+)\*(?=s\b)', r'<em>\1</em>', p)
        p = re.sub(r'(?<![A-Za-z0-9*])\*(?!\s)([^*]+?)(?<!\s)\*(?![A-Za-z0-9*])', r'<em>\1</em>', p)
        def _cite(m):
            inner = m.group(1)
            first = re.split(r'[,–\-]', inner)[0].strip()
            return f'<a class="cite" href="#ref-{first}" data-ref="ref-{first}">{inner}</a>'
        p = CITE_RE.sub(_cite, p)
        out.append('<p>' + p + '</p>')
    return '\n'.join(out)

# ----------------------------------------------------------------------------- data
CHS = all_chapters()
CH_BY_SLUG = {c['slug']: c for c in CHS}
FIELD_ORDER = [f[0] for f in FIELDS]
FIELD_TITLE = {f[0]: f[1] for f in FIELDS}
FIELD_PREFIX = {f[0]: f[2] for f in FIELDS}
FIELD_CODES = {f[0]: f[4] for f in FIELDS}
CH_IDX = {c['slug']: i for i, c in enumerate(CHS, 1)}

def _load_refs():
    lm = os.path.join(DATA, 'light_meta.pkl')
    if os.path.exists(lm):
        return pickle.load(open(lm, 'rb'))['meta']
    import gzip   # CI fallback: compact bibliographic-only copy (no abstracts)
    with gzip.open(os.path.join(DATA, 'corpus_refs.jsonl.gz'), 'rt', encoding='utf-8') as f:
        return [json.loads(l) for l in f]
REFS = _load_refs()
REF_BY_ID = {r['ref']: r for r in REFS}

def load_hyps():
    hs = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'hypotheses', '*', '*.json'))):
        try: d = json.load(open(path, encoding='utf-8'))
        except Exception as e:
            print('WARN bad json', path, e); continue
        items = d.get('hypotheses') if isinstance(d, dict) else d
        if not isinstance(items, list): continue
        for h in items:
            h['_file'] = os.path.relpath(path, ROOT)
            hs.append(h)
    return hs

H = load_hyps()
# map id -> chapter: ids are PREFIX-CHAPTERIDX-BATCHNO; chapter from the file name/batch metadata safer: use file slug
FILE_CH = {}
for h in H:
    fn = os.path.basename(h['_file'])[:-5]
    slug = re.sub(r'-\d+$', '', fn)
    if slug in CH_BY_SLUG: h['_chapter'] = slug
    else:
        m = re.match(r'^([A-Z]{3})-(\d{2})-', h.get('id', ''))
        if m: h['_chapter'] = CHS[int(m.group(2)) - 1]['slug']
    h['_field'] = CH_BY_SLUG[h['_chapter']]['field'] if h.get('_chapter') in CH_BY_SLUG else None
# order: by chapter idx then id
H = [h for h in H if h.get('_chapter')]
H.sort(key=lambda h: (CH_IDX[h['_chapter']], h.get('id', '')))
for i, h in enumerate(H, 1):
    h['_seq'] = i
H_BY_ID = {h['id']: h for h in H}
BY_CH = collections.defaultdict(list)
for h in H: BY_CH[h['_chapter']].append(h)
BY_FIELD = collections.defaultdict(list)
for h in H: BY_FIELD[h['_field']].append(h)
if not H and not ALLOW_MISSING:
    raise SystemExit('no hypotheses found')

CORPUS_STATS = json.load(open(os.path.join(DATA, 'corpus_stats.json')))

def ref_authors(r):
    a = r.get('authors') or []
    if not a: return ''
    a = [x.rstrip('.') for x in a[:3]]
    s = ', '.join(a)
    if len(r.get('authors') or []) > 3: s += ' et al.'
    return s

def ref_html(rid, n):
    r = REF_BY_ID.get(rid)
    if not r:
        return f'<li id="ref-{n}"><span class="rt">[missing {esc(rid)}]</span></li>'
    au = ref_authors(r)
    doi = (r.get('doi') or '').strip()
    journal = re.sub(r'\s*\(.*?\)\s*', '', r.get('journal_full') or r.get('journal') or '')
    journal = journal.replace('The New England journal of medicine', 'N Engl J Med').replace('New England Journal of Medicine', 'N Engl J Med')
    link = f'<a href="https://doi.org/{esc(doi)}" rel="noopener">doi:{esc(doi)}</a>' if doi else ''
    pmid = f' · <a href="https://pubmed.ncbi.nlm.nih.gov/{esc(r["pmid"])}/" rel="noopener">PMID {esc(r["pmid"])}</a>' if r.get('pmid') else ''
    cls = ' class="classic"' if rid[0] in 'KL' else ''
    return f'<li id="ref-{n}"{cls}><span class="rt">{esc(r.get("title",""))}</span> <span class="rm">{esc(au)} · <em>{esc(journal)}</em> · {esc(r.get("year",""))}.</span> {link}{pmid}</li>'

# ----------------------------------------------------------------------------- shell
def logo_svg(cls='mark'):
    return (f'<svg class="{cls}" viewBox="0 0 28 28" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.9">'
            '<rect x="2.2" y="2.2" width="23.6" height="23.6"/><path d="M2.2 9.4h23.6M2.2 18.6h23.6"/>'
            '<path d="M9.4 2.2v23.6" opacity=".35"/></g><rect x="12.2" y="12.2" width="9.4" height="3.8" fill="currentColor" opacity=".9"/></svg>')

FAVICON = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%23121317'/%3E%3Cg fill='none' stroke='%23F3F4F6' stroke-width='2'%3E%3Crect x='6' y='6' width='20' height='20'/%3E%3Cpath d='M6 12h20M6 20h20'/%3E%3C/g%3E%3Crect x='13' y='14' width='7' height='4' fill='%238CA2FF'/%3E%3C/svg%3E"

def header(root, active):
    nav = [(f'{root}index.html', 'Home', 'home'), (f'{root}catalog/index.html', 'Catalog', 'catalog'), (f'{root}methods/index.html', 'Methods', 'methods'), (f'{root}about/index.html', 'About', 'about')]
    links = ''.join(f'<a href="{href}"{" aria-current=\"page\"" if key == active else ""}>{lab}</a>' for href, lab, key in nav)
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="site-head">
  <div class="inner">
    <a class="brand" href="{root}index.html" aria-label="{esc(SITE_NAME)} — home">
      {logo_svg()}
      <span class="name">New Hypotheses<small>Everyday unpadded research</small></span>
    </a>
    <nav class="nav" aria-label="Primary">{links}</nav>
    <span class="spacer"></span>
    <a class="search-mini" href="{root}catalog/index.html#cat-q"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>Search hypotheses<kbd>/</kbd></a>
  </div>
</header>'''

def footer(root):
    n_fields = len(FIELD_ORDER); n_ch = len(CHS); n_h = len(H)
    return f'''<footer class="site-foot">
  <div class="inner">
    <div>
      <div class="brandline">{logo_svg()}<span>New Hypotheses from Everyday Unpadded Research</span></div>
      <p>{n_h:,} grounded conjectures across {n_fields} fields and {n_ch} chapters, distilled from five years of Nature, Science, Cell and the major medical journals — and from the older literature they stand on.</p>
    </div>
    <div>
      <h4>Read</h4>
      <ul>
        <li><a href="{root}catalog/index.html">All hypotheses</a></li>
        <li><a href="{root}catalog/index.html?bridge=yes">Cross-field bridges</a></li>
        <li><a href="{root}methods/index.html">How the catalog was built</a></li>
        <li><a href="{root}about/index.html">About &amp; disclosure</a></li>
      </ul>
    </div>
    <div>
      <h4>Sources</h4>
      <p>2021–2026 research articles from Nature and the Nature journals, Science and the Science journals, Cell and the Cell journals, NEJM, The Lancet and JAMA and their specialty titles — together with highly cited pre-2021 classics.</p>
      <p style="font-size:.8rem;opacity:.85">Text and data mining via NCBI PubMed and Europe PMC. Hypothesis text © 2026, licensed CC BY 4.0.</p>
    </div>
  </div>
  <div class="legal"><div class="inner"><span>© 2026 {esc(SITE_NAME)}</span><span>Built {BUILD_DATE}</span></div></div>
</footer>'''

def page(root, active, title, body, desc='', og_path='', cls=''):
    full_title = f'{title} · {SITE_NAME}' if title else SITE_NAME
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{esc(SITE_URL + og_path)}">
<meta name="twitter:card" content="summary">
<link rel="stylesheet" href="{root}assets/site.css">
<link rel="icon" href="{FAVICON}">
</head>
<body class="{cls}">
{header(root, active)}
<main id="main">
{body}
</main>
{footer(root)}
<script src="{root}assets/site.js"></script>
</body>
</html>'''

def write(path, content):
    p = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f: f.write(content)

def pill_field(h):
    f = h['_field']; return f'<span class="pill field {fc(f)}"><i class="d"></i>{esc(FIELD_META[f]["short"])}</span>'
def pill_approach(h):
    a = h.get('approach', 'both'); lab = {'wet': 'Wet lab', 'dry': 'Data / computation', 'both': 'Wet + computational'}[a if a in ('wet', 'dry', 'both') else 'both']
    return f'<span class="pill {a}"><i class="d"></i>{lab}</span>'
def pill_diff(h):
    d = h.get('difficulty', 'medium'); lab = {'low': 'Easy to test', 'medium': 'Moderate test', 'high': 'Hard to test'}[d if d in ('low', 'medium', 'high') else 'medium']
    return f'<span class="pill diff"><i class="d"></i>{lab}</span>'
def pill_bridge(h):
    if h.get('bridge'): return f'<span class="pill bridge"><i class="d"></i>Bridge</span>'
    return ''

def copy_assets():
    a = os.path.join(OUT, 'assets')
    if os.path.exists(a): shutil.rmtree(a)
    os.makedirs(os.path.join(a, 'fonts'), exist_ok=True)
    for f in os.listdir(FONTS):
        if f.endswith('.woff2') or f.startswith('OFL-'): shutil.copy2(os.path.join(FONTS, f), os.path.join(a, 'fonts', f))
    shutil.copy2(os.path.join(ASSETS, 'site.css'), os.path.join(a, 'site.css'))
    shutil.copy2(os.path.join(ASSETS, 'site.js'), os.path.join(a, 'site.js'))

# ----------------------------------------------------------------------------- home
def build_plate(root):
    rows = []
    for f in FIELD_ORDER:
        fm = FIELD_META[f]
        chrows = []
        for c in CHS:
            if c['field'] != f: continue
            items = BY_CH.get(c['slug'], [])
            bands = []
            for h in items:
                t = md_plain(h.get('title', ''))
                cshort = c['title']
                lab = f'{h["id"]} · {t} ({cshort})'
                bands.append(f'<a class="band" href="{root}h/{h["id"]}/index.html" data-title="{esc(t)}" data-sub="{esc(h["id"])} · {esc(cshort)}" aria-label="{esc(lab)}"></a>')
            chrows.append(f'<div class="chorow"><a class="cl" href="{root}ch/{f}/{c["slug"]}/index.html">{esc(c["title"])} <span style="opacity:.6">({len(items)})</span></a><div class="track" role="list">{"" .join(bands)}</div></div>')
        rows.append(f'''<div class="frow {fc(f)}">
  <a class="flbl" href="{root}f/{fm['slug']}/index.html"><span class="fno">{fm['roman']} · {len(BY_FIELD[f]):,} hypotheses</span><span class="fn">{esc(fm['short'])}</span></a>
  <div class="chrows">{''.join(chrows)}</div>
</div>''')
    return f'''<section class="plate-lg" aria-label="All hypotheses at a glance">
  <div class="top"><div><span class="plate-k">The whole catalog</span><h2>{len(H):,} hypotheses · {len(CHS)} chapters · {len(FIELD_ORDER)} fields</h2></div><span class="hint">Hover or focus a band to read its title; click to open</span></div>
  {''.join(rows)}
  <div class="legend"><span><i class="swatch a"></i>one band = one hypothesis, in catalog order</span><span><i class="swatch b"></i>rows are chapters; colour marks the field</span><span class="legend-note">Built {BUILD_DATE}</span></div>
</section>'''

def hcard(root, h, big=False):
    c = CH_BY_SLUG[h['_chapter']]
    cls = f'hcard {fc(h["_field"])}' + (' big' if big else '')
    return f'''<a class="{cls}" href="{root}h/{h['id']}/index.html">
  <div class="meta"><span class="hno">{esc(h['id'])}</span>{pill_approach(h)}</div>
  <h3>{inline_md(h.get('title', ''))}</h3>
  <p>{inline_md(h.get('card_text', ''))}</p>
  <span class="go">{esc(c['title'])} · {esc(h['_field'].capitalize())}</span>
</a>'''

def pick_featured():
    # deterministic spread: prefer bridge-tagged and medium/low difficulty, one per field, evenly across chapters
    out = []
    for f in FIELD_ORDER:
        cands = [h for h in BY_FIELD[f] if h.get('bridge') and h.get('difficulty') in ('low', 'medium')]
        if not cands: cands = BY_FIELD[f]
        if not cands: continue
        for k in range(3):
            if cands: out.append(cands[(k * max(1, len(cands) // 3) + 7) % len(cands)])
    seen = set(); res = []
    for h in out:
        if h['id'] in seen: continue
        seen.add(h['id']); res.append(h)
    return res

def build_home():
    root = ''
    n_h = len(H); n_fields = len(FIELD_ORDER); n_ch = len(CHS)
    n_journals = len(CORPUS_STATS.get('journals', {}))
    n_papers = CORPUS_STATS.get('total', 0)
    n_bridge = sum(1 for h in H if h.get('bridge'))
    n_refs_used = len({r for h in H for r in h.get('refs', [])})
    feat = pick_featured()
    fields_html = []
    for f in FIELD_ORDER:
        fm = FIELD_META[f]
        chs = [c for c in CHS if c['field'] == f]
        chips = ''.join(f'<span>{esc(c["title"])}</span>' for c in chs)
        fields_html.append(f'''<a class="fcard {fc(f)}" href="f/{fm['slug']}/index.html">
  <div><span class="fk">Field {fm['roman']}</span><h3>{esc(fm['short'])}</h3><p>{esc(fm['blurb'])}</p></div>
  <div class="fmeta"><b>{len(BY_FIELD[f]):,}</b>hypotheses · {len(chs)} chapters</div>
  <div class="chs">{chips}</div>
</a>''')
    feat_html = ''
    if feat:
        big = feat[0]; rest = feat[1:]
        feat_html = '<div class="hcards">' + hcard(root, big, big=True) + ''.join(hcard(root, h) for h in rest) + '</div>'
    body = f'''<section class="hero"><div class="wrap">
  <div class="kicker">An open catalog of testable conjectures · {n_fields} fields · {n_ch} chapters</div>
  <h1>New hypotheses from <span class="thin">everyday unpadded research</span></h1>
  <div class="deck">
    <p class="lead"><strong>{n_h:,} new scientific hypotheses</strong>, each grounded in the 2021–2026 literature of <em>Nature</em>, <em>Science</em>, <em>Cell</em> and the major medical journals — and in the older classics they stand on. They were written to be important, specific and falsifiable: a claim a specialist can test, and a clear statement of what changes if it is true.</p>
    <div class="side">Every entry has the same anatomy: a one-line <strong>conjecture</strong>, <strong>Significance if true</strong>, the <strong>evidence</strong> behind it with numbered citations to real papers, the <strong>limitations</strong> and alternative explanations, the <strong>follow-up questions</strong> it opens, and the <strong>public data</strong> that could test it. <a href="methods/index.html">How the catalog was built →</a></div>
  </div>
  <div class="actions"><a class="btn" href="catalog/index.html">Browse all {n_h:,} hypotheses</a><a class="btn ghost" href="catalog/index.html?bridge=yes">Cross-field bridges ({n_bridge})</a><a class="btn ghost" href="methods/index.html">Method</a></div>
  {build_plate(root)}
  <div class="stats">
    <div class="st"><div class="num">{n_h:,}</div><div class="cap">hypotheses, each with evidence, limitations and data sources</div></div>
    <div class="st"><div class="num">{n_papers:,}<small>papers</small></div><div class="cap">harvested from {n_journals} journals, 2021–2026, plus pre-2021 classics</div></div>
    <div class="st"><div class="num">{n_refs_used:,}</div><div class="cap">distinct source papers cited across the catalog</div></div>
    <div class="st"><div class="num">{n_bridge:,}</div><div class="cap">hypotheses that explicitly transfer a concept, method or dataset across fields</div></div>
    <div class="st"><div class="num">{n_fields} × {n_ch // n_fields}</div><div class="cap">fields × chapters: a taxonomy built for the catalog, not the journals'</div></div>
  </div>
</div></section>

<section class="sec"><div class="wrap">
  <div class="sec-head"><h2>Five fields, fifty chapters</h2><p class="sub">The catalog cuts across the journals' own boundaries. Each field holds ten chapters, and each chapter gathers the hypotheses that share a problem, a mechanism or a method.</p></div>
  <div class="fields">{''.join(fields_html)}</div>
</div></section>

<section class="sec"><div class="wrap">
  <div class="sec-head"><h2>A few conjectures to start with</h2><p class="sub">One selection from each field — bridge hypotheses, moderately easy to test. The full catalog is searchable and filterable.</p><a class="more" href="catalog/index.html">All {n_h:,} hypotheses →</a></div>
  {feat_html}
</div></section>

<section class="sec"><div class="wrap">
  <div class="sec-head"><h2>How an entry reads</h2><p class="sub">The organisation follows a simple editorial standard: state the claim, say why it matters, show the evidence, name the pitfalls, and point to the test.</p></div>
  <div class="steps">
    <div class="step"><div class="k">01</div><h3>The claim</h3><p>A title you can argue with, a short card, and a precise <em>conjecture</em> that says in which system, by what mechanism, and in which direction an effect should appear.</p></div>
    <div class="step"><div class="k">02</div><h3>Significance if true</h3><p>What would change — conceptually, clinically, technologically or for policy — if the conjecture turns out to be right. No hedging, no hype.</p></div>
    <div class="step"><div class="k">03</div><h3>Evidence &amp; pitfalls</h3><p>Two to four strands of evidence, each citing real papers by number. Then the specific confounds, artefacts and alternative explanations that could make the claim wrong.</p></div>
    <div class="step"><div class="k">04</div><h3>What follows</h3><p>The follow-up questions worth answering next, and the public datasets, cohorts and repositories that could be re-analysed to test it.</p></div>
    <div class="step"><div class="k">05</div><h3>Real references</h3><p>Every citation resolves to a paper in the harvested corpus — title, authors, journal, year and DOI — gathered from the 2021–2026 target journals and older classics.</p></div>
    <div class="step"><div class="k">06</div><h3>Curation</h3><p>Every entry passed an automated schema and citation check. <a href="methods/index.html">Read the full method →</a></p></div>
  </div>
</div></section>
'''
    write('index.html', page(root, 'home', '', body, desc=f'{n_h} new scientific hypotheses across five fields, grounded in five years of Nature, Science, Cell and the major medical journals.'))

# ----------------------------------------------------------------------------- catalog
def row_html(root, h):
    f = h['_field']; c = CH_BY_SLUG[h['_chapter']]
    text = ' '.join([h.get('title', ''), h.get('card_text', ''), h.get('card_short', ''), c['title'], ' '.join(h.get('topics', []) or []), h.get('bridge', ''), ' '.join(h.get('refs', [])), h['id']])
    # add topics of refs
    rtop = ' '.join((REF_BY_ID.get(r, {}).get('title', '') or '') for r in h.get('refs', []))
    text = text + ' ' + rtop
    return f'''<a class="hrow {fc(f)}" href="{root}h/{h['id']}/index.html" data-seq="{h['_seq']}" data-field="{esc(f)}" data-chapter="{esc(h['_chapter'])}" data-approach="{esc(h.get('approach', 'both'))}" data-diff="{esc(h.get('difficulty', 'medium'))}" data-bridge="{1 if h.get('bridge') else 0}" data-title="{esc(h.get('title', ''))}" data-text="{esc(text)}">
  <div class="c-no">{esc(h['id'])}</div>
  <div class="c-body">
    <h3>{inline_md(h.get('title', ''))}</h3>
    <p>{inline_md(h.get('card_text', ''))}</p>
    <div class="c-chap"><i class="sw"></i>{esc(c['title'])}<span>· {esc(CH_IDX[h['_chapter']])}/{len(CHS)}</span>{' · <em>' + esc(h['bridge']) + '</em>' if h.get('bridge') else ''}</div>
  </div>
  <div class="tags"><div class="tagline">{pill_approach(h)}{pill_diff(h)}{pill_bridge(h)}</div><div class="tagline">{pill_field(h)}</div></div>
</a>'''

def build_catalog():
    root = '../'
    ch_chips = ''.join(f'<option value="{c["slug"]}">{esc(c["title"])}</option>' for c in CHS)
    f_chips = ''.join(f'<button class="chip {fc(f)}" type="button" data-filter="field" data-val="{f}" aria-pressed="false"><i class="sw"></i>{esc(FIELD_META[f]["short"])}</button>' for f in FIELD_ORDER)
    ch_opts = ''
    for f in FIELD_ORDER:
        ch_opts += f'<optgroup label="{esc(FIELD_META[f]["short"])}">' + ''.join(f'<option value="{c["slug"]}">{esc(c["title"])}</option>' for c in CHS if c['field'] == f) + '</optgroup>'
    rows = ''.join(row_html(root, h) for h in H)
    body = f'''<section class="page-head"><div class="wrap">
  <div class="crumbs"><a href="../index.html">Home</a><span class="sep">/</span><span>Catalog</span></div>
  <h1>All {len(H):,} hypotheses</h1>
  <p class="sub">Filter by field, chapter, approach, difficulty or whether the conjecture is a cross-field bridge; sort; or type any word — gene, drug, species, method, dataset. Text search covers titles, cards, topics, bridge notes and cited paper titles. Shown 48 at a time. Press <kbd>/</kbd> to jump to the search box.</p>
</div></section>
<div class="filters" id="filters"><div class="wrap">
  <button class="filter-toggle" type="button" id="filter-toggle" aria-expanded="false" aria-controls="filters">Filter &amp; search ▾</button>
  <div class="row first"><label class="lab" for="cat-q">Search</label><div class="search-box"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="cat-q" type="search" placeholder="Search {len(H):,} hypotheses…" autocomplete="off" spellcheck="false"></div><span class="cat-count" id="cat-count" aria-live="polite"></span></div>
  <div class="row opt"><span class="lab">Field</span><div class="chips-scroll"><button class="chip" type="button" data-filter="field" data-val="all" aria-pressed="true">All</button>{f_chips}</div></div>
  <div class="row opt"><span class="lab">Chapter</span><div class="chips-scroll"><select id="cat-chapter" class="cat-select" aria-label="Chapter"><option value="all">All 50 chapters</option>{ch_opts}</select></div></div>
  <div class="row opt"><span class="lab">Method</span><div class="chips-scroll"><button class="chip" type="button" data-filter="approach" data-val="all" aria-pressed="true">All</button><button class="chip" type="button" data-filter="approach" data-val="wet" aria-pressed="false">Wet lab</button><button class="chip" type="button" data-filter="approach" data-val="dry" aria-pressed="false">Data / computation</button><button class="chip" type="button" data-filter="approach" data-val="both" aria-pressed="false">Wet + computational</button></div></div>
  <div class="row opt"><span class="lab">Test</span><div class="chips-scroll"><button class="chip" type="button" data-filter="difficulty" data-val="all" aria-pressed="true">Any</button><button class="chip" type="button" data-filter="difficulty" data-val="low" aria-pressed="false">Easy</button><button class="chip" type="button" data-filter="difficulty" data-val="medium" aria-pressed="false">Moderate</button><button class="chip" type="button" data-filter="difficulty" data-val="high" aria-pressed="false">Hard</button><button class="chip" type="button" data-filter="bridge" data-val="all" aria-pressed="true">All</button><button class="chip" type="button" data-filter="bridge" data-val="yes" aria-pressed="false">Cross-field bridge</button></div></div>
  <div class="row opt sort-row"><span class="lab">Sort</span><div class="sort-line"><div class="sort-box"><select id="cat-sort" aria-label="Sort hypotheses"><option value="default">Catalog order</option><option value="title">Title A–Z</option><option value="diff">Easiest to test first</option><option value="diffdesc">Hardest to test first</option><option value="approach">By approach</option></select></div></div></div>
</div></div>
<section><div class="wrap">
  <div class="cat-list" id="cat-grid">{rows}</div>
  <div class="empty" id="cat-empty" hidden><strong>No hypothesis matches these filters</strong>Clear a filter or try a broader word.</div>
  <div class="pager" id="cat-pager"></div>
</div></section>'''
    write('catalog/index.html', page(root, 'catalog', 'Catalog', body, desc=f'Browse all {len(H)} hypotheses: filter by field, chapter, approach and difficulty; search; sort.'))

# ----------------------------------------------------------------------------- field & chapter pages
def build_field(f):
    fm = FIELD_META[f]; root = '../../'
    items = BY_FIELD[f]
    chs = [c for c in CHS if c['field'] == f]
    chs_html = ''.join(f'''<a class="chap {fc(f)}" href="../../ch/{f}/{c['slug']}/index.html">
  <span class="num">{CH_IDX[c['slug']]:02d}</span><h3>{esc(c['title'])}</h3><span class="c-meta">{len(BY_CH.get(c['slug'], []))} hypotheses</span>
  <p>{esc(c['query'].replace(', ', ' · '))}</p></a>''' for c in chs)
    rows = ''.join(row_html(root, h) for h in items)
    body = f'''<section class="page-head {fc(f)}"><div class="wrap">
  <div class="crumbs"><a href="{root}index.html">Home</a><span class="sep">/</span><a href="{root}catalog/index.html">Catalog</a><span class="sep">/</span><span>Field {fm['roman']}</span></div>
  <h1>{esc(fm['short'])}</h1>
  <p class="sub">{esc(fm['blurb'])}</p>
  <div class="pills"><span class="pill field {fc(f)}"><i class="d"></i>Field {fm['roman']} of 05</span><span class="pill">{len(items):,} hypotheses</span><span class="pill">{len(chs)} chapters</span><span class="pill">{sum(1 for h in items if h.get('bridge'))} cross-field bridges</span></div>
</div></section>
<section><div class="wrap"><div class="chapters">{chs_html}</div></div></section>
<section class="sec"><div class="wrap">
  <div class="sec-head"><h2>All hypotheses in this field</h2><a class="more" href="{root}catalog/index.html?field={f}">Filter &amp; search this field →</a></div>
  <div class="cat-list">{rows}</div>
</div></section>'''
    write(f'f/{fm["slug"]}/index.html', page(root, 'catalog', fm['short'], body, desc=fm['blurb'], og_path=f'f/{fm["slug"]}/'))

def build_chapter(c):
    f = c['field']; fm = FIELD_META[f]; root = '../../../'
    items = BY_CH.get(c['slug'], [])
    idx = CH_IDX[c['slug']]
    prev_ = CHS[idx - 2] if idx > 1 else None; next_ = CHS[idx] if idx < len(CHS) else None
    cards = ''.join(hcard(root, h) for h in items)
    n_cited = len({r for h in items for r in h.get('refs', [])})
    sub = [s.strip() for s in c['query'].split(',')]
    body = f'''<section class="page-head {fc(f)}"><div class="wrap">
  <div class="crumbs"><a href="{root}index.html">Home</a><span class="sep">/</span><a href="{root}f/{fm['slug']}/index.html">{esc(fm['short'])}</a><span class="sep">/</span><span>Chapter {idx:02d}</span></div>
  <h1>{esc(c['title'])}</h1>
  <p class="sub">Chapter {idx:02d} of {len(CHS)} · {esc(fm['short'])}. Sub-topics: {esc(', '.join(sub))}.</p>
  <div class="pills"><span class="pill field {fc(f)}"><i class="d"></i>{esc(fm['short'])}</span><span class="pill">{len(items)} hypotheses</span><span class="pill">{n_cited} source papers cited</span></div>
</div></section>
<section><div class="wrap"><div class="hcards" style="margin-top:8px">{cards}</div>
  <div class="pn">{(f'<a href="{root}ch/{prev_["field"]}/{prev_["slug"]}/index.html"><span class="dir">← Previous chapter</span><span class="ttl">{esc(prev_["title"])}</span></a>' if prev_ else '<span></span>')}{(f'<a class="next" href="{root}ch/{next_["field"]}/{next_["slug"]}/index.html"><span class="dir">Next chapter →</span><span class="ttl">{esc(next_["title"])}</span></a>' if next_ else '')}</div>
</div></section>'''
    write(f'ch/{f}/{c["slug"]}/index.html', page(root, 'catalog', c['title'], body, desc=f'{len(items)} hypotheses on {c["title"].lower()} — chapter {idx} of {SITE_NAME}.', og_path=f'ch/{f}/{c["slug"]}/'))

# ----------------------------------------------------------------------------- hypothesis detail
def build_detail(h):
    root = '../../'
    f = h['_field']; fm = FIELD_META[f]; c = CH_BY_SLUG[h['_chapter']]
    idx = h['_seq']
    prev_ = H[idx - 2] if idx > 1 else None; next_ = H[idx] if idx < len(H) else None
    refs = h.get('refs', [])
    ev = h.get('evidence', []) or []
    ev_html = ''.join(f'''<details class="ev" {'open' if i == 0 else ''}><summary><span class="chev">+</span><span class="ev-n">{i + 1:02d}</span><span>{esc(e.get('heading', ''))}</span></summary><div class="ev-body"><div class="prose">{render_prose(e.get('text', ''))}</div></div></details>''' for i, e in enumerate(ev))
    lim_html = ''.join(f'<li>{inline_md(s)}</li>' for s in (h.get('limitations') or []))
    fu_html = ''.join(f'<li>{inline_md(s)}</li>' for s in (h.get('followups') or []))
    ds_html = ''.join(f'<li><span>{inline_md(s)}</span></li>' for s in (h.get('data_sources') or []))
    refs_html = ''.join(ref_html(r, i + 1) for i, r in enumerate(refs))
    topics = list(h.get('topics') or [])
    if h.get('bridge'): topics = ['Cross-field bridge'] + topics
    top_html = ''.join(f'<span>{esc(t)}</span>' for t in topics)
    # related: explicit ids + same chapter neighbours
    rel = []
    for rid in (h.get('related') or []):
        if rid in H_BY_ID and rid != h['id'] and rid not in rel: rel.append(rid)
    chap_items = BY_CH[h['_chapter']]
    pos = chap_items.index(h)
    for d in (1, -1, 2, -2):
        j = pos + d
        if 0 <= j < len(chap_items) and chap_items[j]['id'] not in rel: rel.append(chap_items[j]['id'])
        if len(rel) >= 4: break
    rel_html = ''.join(f'<a class="{fc(H_BY_ID[r]["_field"])}" href="../{r}/index.html"><span class="no">{esc(r)}</span><span class="rt">{inline_md(H_BY_ID[r]["title"])}</span></a>' for r in rel[:4])
    def relpath(o):
        return f'../{o["id"]}/index.html' if o else None
    body = f'''<div class="detail-grid {fc(f)}">
  <aside class="rail" aria-label="On this page"><div class="sticky">
    <span class="rlab">On this page</span>
    <a href="#significance"><span class="rn">01</span>Significance if true</a>
    <a href="#conjecture"><span class="rn">02</span>The conjecture</a>
    <a href="#summary"><span class="rn">03</span>Summary</a>
    <a href="#evidence"><span class="rn">04</span>Evidence</a>
    <a href="#limitations"><span class="rn">05</span>Limitations</a>
    <a href="#followups"><span class="rn">06</span>Follow-up questions</a>
    <a href="#data"><span class="rn">07</span>Data sources</a>
    <a href="#references"><span class="rn">08</span>References</a>
    <div class="rail-foot"><a class="btn ghost sm" href="../../ch/{f}/{c['slug']}/index.html">Chapter: {esc(c['title'])}</a><a class="btn ghost sm" href="../../catalog/index.html">↑ All hypotheses</a></div>
  </div></aside>
  <article>
    <header class="d-head">
      <div class="dmeta"><span class="id">{esc(h['id'])}</span><span class="pill field {fc(f)}"><i class="d"></i>{esc(fm['short'])}</span><span class="pill chapter {fc(f)}"><i class="d"></i>{esc(c['title'])}</span>{pill_approach(h)}{pill_diff(h)}{pill_bridge(h)}</div>
      <h1>{inline_md(h.get('title', ''))}</h1>
      <p class="lede">{inline_md(h.get('card_text', ''))}</p>
    </header>
    <section class="sig" id="significance"><span class="k">Significance if true</span>{render_prose(h.get('significance_if_true', ''))}</section>
    <section class="dsec" id="conjecture">
      <div class="dsec-head"><span class="num">02</span><h2>The conjecture</h2></div>
      <div class="stmt"><span class="k">Conjecture · {esc(h['id'])}</span>{inline_md(h.get('conjecture', ''))}</div>
    </section>
    <section class="dsec" id="summary">
      <div class="dsec-head"><span class="num">03</span><h2>Summary</h2></div>
      <div class="prose">{render_prose(h.get('summary', ''))}</div>
    </section>
    <section class="dsec" id="evidence">
      <div class="dsec-head"><span class="num">04</span><h2>Evidence</h2></div>
      {ev_html}
    </section>
    <section class="dsec" id="limitations">
      <div class="dsec-head"><span class="num">05</span><h2>Limitations and pitfalls</h2></div>
      <ul class="list-pit">{lim_html}</ul>
    </section>
    <section class="dsec" id="followups">
      <div class="dsec-head"><span class="num">06</span><h2>Follow-up questions</h2></div>
      <ol class="list-fu">{fu_html}</ol>
    </section>
    <section class="dsec" id="data">
      <div class="dsec-head"><span class="num">07</span><h2>Data sources</h2></div>
      <ul class="datas">{ds_html}</ul>
    </section>
    <section class="dsec" id="references">
      <div class="dsec-head"><span class="num">08</span><h2>References</h2></div>
      <ol class="refs">{refs_html}</ol>
    </section>
    <section class="dsec" id="topics">
      <div class="dsec-head"><span class="num">09</span><h2>Topics</h2></div>
      <div class="topics-list">{top_html}</div>
    </section>
    <div class="related"><h3>Related hypotheses</h3><div class="rlist">{rel_html}</div></div>
    <div class="pn">
      {(f'<a href="../{prev_["id"]}/index.html"><span class="dir">← Previous</span><span class="ttl">{inline_md(prev_["title"])}</span></a>' if prev_ else '<span></span>')}
      {(f'<a class="next" href="../{next_["id"]}/index.html"><span class="dir">Next →</span><span class="ttl">{inline_md(next_["title"])}</span></a>' if next_ else '<span></span>')}
    </div>
    <div class="to-top"><a href="#main">↑ Back to top</a></div>
  </article>
</div>'''
    desc = md_plain(h.get('card_text', ''))[:300]
    write(f'h/{h["id"]}/index.html', page(root, 'catalog', md_plain(h.get('title', '')), body, desc=desc, og_path=f'h/{h["id"]}/'))

# ----------------------------------------------------------------------------- methods
def bar_rows():
    byf = collections.defaultdict(int)
    for k, v in CORPUS_STATS.get('journals', {}).items():
        byf[v.get('field', 'other')] += v['n']
    return byf

def build_methods():
    root = '../'
    js = CORPUS_STATS.get('journals', {})
    n_papers = CORPUS_STATS.get('total', 0)
    years = collections.Counter()
    for k, v in js.items():
        for y, c in (v.get('years') or {}).items():
            if y <= '2026': years[y] += c  # drop a handful of mislabelled 2027 records
    year_bars = ''.join(f'<div class="bar-row"><div class="nm"><span>{y}</span></div><div class="bar-track"><i style="width:{c / max(years.values()) * 100:.1f}%"></i></div><div class="val">{c:,}</div></div>' for y, c in sorted(years.items()))
    field_bars_map = collections.defaultdict(list)
    for k, v in js.items(): field_bars_map[v.get('field', 'other')].append((k, v['n']))
    fnames = {'clinical': 'Clinical & translational', 'molecular-cell': 'Molecular & cell biology', 'multidisciplinary': 'Flagship multidisciplinary', 'genomics': 'Genomics', 'micro': 'Microbiology', 'metabolism': 'Metabolism', 'methods': 'Methods', 'evolution-ecology': 'Ecology & evolution', 'immuno': 'Immunology', 'biotech': 'Biotechnology', 'chem': 'Chemistry', 'materials': 'Materials', 'cognition-behaviour': 'Cognition & behaviour', 'ai-methods': 'AI methods', 'neuro': 'Neuroscience', 'physics': 'Physics', 'plant': 'Plant biology', 'review': 'Reviews', 'robotics': 'Robotics', 'signalling': 'Signalling'}
    fbars = ''.join(f'<div class="bar-row"><div class="nm"><span>{esc(fnames.get(k, k))}</span></div><div class="bar-track"><i style="width:{sum(x[1] for x in v) / n_papers * 100:.1f}%"></i></div><div class="val">{sum(x[1] for x in v):,}</div></div>' for k, v in sorted(field_bars_map.items(), key=lambda x: -sum(i[1] for i in x[1])))
    jrows = ''.join(f'<tr><td>{esc(k)}</td><td style="text-align:right">{v["n"]:,}</td><td>{esc(v.get("field", ""))}</td></tr>' for k, v in sorted(js.items(), key=lambda x: -x[1]['n']))
    n_refs = sum(len(h.get('refs', [])) for h in H)
    recent = 0; classic = 0
    for h in H:
        for r in h.get('refs', []):
            rr = REF_BY_ID.get(r)
            if not rr: continue
            if r[0] in 'KL': classic += 1
            else: recent += 1
    n_bridge = sum(1 for h in H if h.get('bridge'))
    appr = collections.Counter(h.get('approach', 'both') for h in H)
    body = f'''<section class="page-head"><div class="wrap">
  <div class="crumbs"><a href="{root}index.html">Home</a><span class="sep">/</span><span>Methods</span></div>
  <h1>How the catalog was built</h1>
  <p class="sub">A literature harvest, an unapologetically computational reading aid, and a disciplined writing protocol: every hypothesis is grounded in papers that exist, and every citation resolves to one.</p>
</div></section>
<div class="article">
  <h2>1. The literature</h2>
  <p class="lead">The raw material is the research literature of 2021–2026 from five journal families: <em>Nature</em> and its research journals, <em>Science</em> and its sister journals, <em>Cell</em> and the Cell Press titles, and the three major general medical journals — <em>NEJM</em>, <em>The Lancet</em> and <em>JAMA</em> — with their specialty titles. To let ideas travel across time, a set of highly cited pre-2021 classics was added.</p>
  <div class="stat-blocks">
    <div class="sblock"><h3>Harvested records</h3><div class="big">{n_papers:,}<small>papers · {len(js)} journals</small></div><p>Unique records with title, authors, journal, year, DOI, PMID and abstract, retrieved from NCBI PubMed (E-utilities) and Europe PMC. For the two flagship weeklies and other very large journals, records were sampled across six-month windows so that every year is represented.</p></div>
    <div class="sblock"><h3>Classics</h3><div class="big">{sum(1 for r in REFS if r['ref'][0] in 'KL')}<small>pre-2021 papers</small></div><p>Highly cited research articles and reviews from 2008–2020, ranked by citation count in Europe PMC, kept only when an abstract was available. They anchor each chapter's older lineage.</p></div>
    <div class="sblock"><h3>Citations in the catalog</h3><div class="big">{n_refs:,}<small>citations · {len({r for h in H for r in h.get('refs', [])}):,} distinct papers</small></div><p>{recent:,} citations point to 2021–2026 papers and {classic:,} to pre-2021 classics. Every reference identifier is checked against the harvested corpus at build time; a hypothesis that cites a non-existent paper fails validation.</p></div>
    <div class="sblock"><h3>Cross-field bridges</h3><div class="big">{n_bridge:,}<small>hypotheses</small></div><p>Entries whose writer explicitly names a concept, method, molecule or dataset transferred from another field. Bridges were seeded by a separate retrieval pass that looked, for each chapter, for papers outside its own discipline that sit closest to the chapter's topic centroid.</p></div>
  </div>
  <h3>Papers by publication year</h3>
  <div class="bars">{year_bars}</div>
  <h3>Papers by journal family (harvest field code)</h3>
  <div class="bars">{fbars}</div>

  <h2>2. Reading the corpus</h2>
  <p>Abstracts were indexed with a TF-IDF model (unigrams and bigrams, sublinear term frequency, 400,000 features). For each of the {len(CHS)} chapters, the chapter's sub-topics were used as queries to retrieve up to 95 core papers with a per-journal cap so that no single journal dominates; a centroid of the top-ranked papers was then used to retrieve 26 papers from <em>other</em> fields (the bridge seeds), and the chapter query was run against the classics collection for older anchors. Writers also had a live semantic search tool over the whole corpus and were expected to read at least 30 full abstracts per batch, including searches designed to surface contradictions, null results and controversies.</p>
  <blockquote><p>The search tool ranks by cosine similarity of TF-IDF vectors and down-weights news, editorials and letters. It is a reading aid, not a substitute for judgement: the writer reads the abstract and the claim it supports.</p></blockquote>

  <h2>3. Writing protocol</h2>
  <p>Each chapter was written in six independent batches of 8–9 hypotheses (52 per chapter, 520 per field), each batch with its own primary sub-topic and its own set of identifiers. Writers followed a single fixed schema:</p>
  <ul>
    <li><strong>Title and card.</strong> A declarative conjecture in at most 110 characters and a two-sentence card.</li>
    <li><strong>Significance if true.</strong> What changes — conceptually, clinically, technologically or politically — if the claim holds.</li>
    <li><strong>Conjecture.</strong> A precise, falsifiable statement: system, mechanism, direction, expected magnitude.</li>
    <li><strong>Summary.</strong> What is known, what is new, and the logic from evidence to claim, with numbered citations.</li>
    <li><strong>Evidence.</strong> Two to four strands, each citing concrete findings of real papers — genes, drugs, cohorts, datasets, effect sizes as reported.</li>
    <li><strong>Limitations.</strong> Three to five specific pitfalls or alternative explanations for this hypothesis.</li>
    <li><strong>Follow-up questions.</strong> What to ask or do next if it holds, or what would decide between explanations.</li>
    <li><strong>Data sources.</strong> Public datasets, cohorts and repositories that could be used to test the claim.</li>
    <li><strong>Approach and difficulty.</strong> Wet-lab, data/computational or both; and a subjective estimate of how hard the conjecture is to test.</li>
  </ul>
  <p>Writers were instructed to produce claims that go <em>beyond</em> the cited papers' own conclusions, and to favour five productive families: mechanistic synthesis across sub-fields, resolution of tensions by a hidden variable, generalisation or boundary conditions, transfer of a method or concept across fields, and reinterpretation of existing public data. Vague calls for "more research" and generic invocations of AI were excluded by construction of the brief.</p>

  <h2>4. Automated checks</h2>
  <p>Every output file passed a validator before the site was built. It checks the schema and field lengths, that every identifier is unique and properly formed, that titles are unique across the whole catalog, that every cited reference exists in the corpus, that inline citation numbers fall within the numbered reference list and that no reference is left uncited. The validator warns — without failing — when a reference is a news item, editorial or letter rather than a research article, or when a hypothesis cites no pre-2021 classic.</p>
  <p style="font-family:var(--font-ui);font-size:.9rem;color:var(--ink-3)">Approach mix: wet lab {appr.get('wet', 0):,} · data / computation {appr.get('dry', 0):,} · both {appr.get('both', 0):,}. Built {BUILD_DATE}.</p>

  <h2>5. What this catalog is and is not</h2>
  <p>This is a catalog of <strong>conjectures</strong>, not of findings. Nothing here has been experimentally verified by us; each entry is a reasoned proposal, and the figure of merit for a hypothesis is not whether it sounds plausible but whether it is specific enough to be wrong. The evidence sections faithfully summarise what the cited abstracts report, but abstracts omit detail and the primary papers should be consulted before any experimental programme rests on an entry. Strength of evidence varies: a conjecture that reinterprets large public datasets and one that joins two distant findings by analogy are both included, and the reader is told which is which through the evidence, limitations and data-source sections.</p>
  <p>The catalog is organised for reading and for testing. The <a href="{root}about/index.html">About page</a> describes the editorial stance, licensing and disclosure.</p>
  <h2>Appendix: journals harvested</h2>
  <table><thead><tr><th>Journal</th><th style="text-align:right">Records</th><th>Field code</th></tr></thead><tbody>{jrows}</tbody></table>
</div>'''
    write('methods/index.html', page(root, 'methods', 'Methods', body, desc='How the catalog was built: literature harvest, TF-IDF reading aid, writing protocol, citation checks and limits.'))

def build_about():
    root = '../'
    body = f'''<section class="page-head"><div class="wrap">
  <div class="crumbs"><a href="{root}index.html">Home</a><span class="sep">/</span><span>About</span></div>
  <h1>About this catalog</h1>
  <p class="sub">What the project is, where its ideas come from, and how it should be read.</p>
</div></section>
<div class="article">
  <h2>Why "everyday unpadded research"?</h2>
  <p class="lead">Unpadded: no hype, no layered summary of a summary, no press release. Everyday: grounded in the papers that appear in the journals week after week, rather than in a handful of headline findings. Research: the ordinary, cumulative work from which new questions can be built.</p>
  <p>The catalog asks a simple question of five years of the best research literature: <em>what does this make newly possible to conjecture?</em> A hypothesis is included only if it is important (it answers a big question or unlocks an area), grounded (it rests on real cited findings), consequential (one can say what changes if it is true) and falsifiable (some observation would kill it).</p>
  <h2>Organisation</h2>
  <p>The catalog has {len(FIELD_ORDER)} fields and {len(CHS)} chapters. The fields are not the journals' taxonomy; they follow the problems the hypotheses address: <a href="{root}f/biomedicine/index.html">Biomedicine &amp; Health</a>, <a href="{root}f/molecular/index.html">Molecular &amp; Cellular Life</a>, <a href="{root}f/brain-mind/index.html">Brain, Mind &amp; Behaviour</a>, <a href="{root}f/planet/index.html">Evolution, Ecology &amp; the Planet</a>, and <a href="{root}f/matter/index.html">Matter, Computation &amp; Engineering</a>. Each field has ten chapters, each chapter 52 hypotheses: a number chosen so that no field is a token sample — every field is large enough to be searched, compared and argued with.</p>
  <p>Each hypothesis is one page with the same structure: <em>Significance if true</em>, the precise <em>conjecture</em>, a <em>summary</em>, numbered strands of <em>evidence</em>, <em>limitations and pitfalls</em>, <em>follow-up questions</em>, <em>data sources</em> that could test it, and numbered <em>references</em> linking to the DOI and PubMed record.</p>
  <h2>Sources and acknowledgement</h2>
  <ul>
    <li>Titles, authors, journals, years, DOIs, PMIDs and abstracts come from NCBI PubMed and Europe PMC. The catalog runs no paywall circumvention and stores only bibliographic records and abstracts.</li>
    <li>Journals harvested include <em>Nature</em>, <em>Science</em>, <em>Cell</em>, <em>Nature Communications</em>, <em>Science Advances</em>, <em>Cell Reports</em>, <em>Current Biology</em>, <em>Nature Medicine</em>, <em>Nature Genetics</em>, <em>Nature Biotechnology</em>, <em>Nature Methods</em>, <em>Nature Cell Biology</em>, <em>Molecular Cell</em>, <em>Immunity</em>, <em>Neuron</em>, <em>Cancer Cell</em>, <em>Cell Metabolism</em>, <em>Cell Stem Cell</em>, <em>Science Translational Medicine</em>, <em>Science Immunology</em>, <em>Nature Immunology</em>, <em>Nature Microbiology</em>, <em>Cell Host &amp; Microbe</em>, <em>Nature Neuroscience</em>, <em>Nature Ecology &amp; Evolution</em>, <em>Nature Plants</em>, <em>Nature Chemistry</em>, <em>Nature Materials</em>, <em>Nature Nanotechnology</em>, <em>Nature Physics</em>, <em>Nature Human Behaviour</em>, <em>Nature Cancer</em>, <em>Nature Aging</em>, <em>Nature Metabolism</em>, <em>Nature Biomedical Engineering</em>, <em>Nature Machine Intelligence</em>, <em>Science Robotics</em>, <em>Science Signaling</em>, <em>New England Journal of Medicine</em>, <em>The Lancet</em>, <em>JAMA</em>, <em>Lancet Oncology</em>, <em>JAMA Oncology</em>, <em>Lancet Infectious Diseases</em>, <em>JAMA Internal Medicine</em>, <em>Med</em> and the <em>Nature Reviews</em> titles.</li>
    <li>Pre-2021 classics were ranked by citation count in Europe PMC; their counts are given by that service.</li>
  </ul>
  <h2>Typesetting &amp; layout</h2>
  <p>The site is set in DM Sans for display and interface and Source Serif 4 for long-form reading, both under the SIL Open Font License. It is a static site with no trackers, no cookies and no third-party requests.</p>
  <h2>Licence and how to cite</h2>
  <p>Hypothesis texts and the site's own copy are released under <a href="https://creativecommons.org/licenses/by/4.0/" rel="noopener">CC BY 4.0</a>. Cited papers remain under their publishers' terms; each reference links to its DOI and PubMed record. If you use an entry, cite it by its identifier (for example, <code>BIO-01-01</code>), title, and this catalog: <em>{esc(SITE_NAME)}</em>, {SITE_URL}</p>
  <h2>Disclosure</h2>
  <p>The hypotheses were written by AI research agents (Anthropic's Claude) working from harvested abstracts, following a fixed protocol, and assembled and checked by an automated pipeline. They are proposals for human scientists to evaluate and test — not established science, and not peer-reviewed. Errors of emphasis or of fact are possible; the citation trail is provided so that any claim can be checked against the primary source.</p>
</div>'''
    write('about/index.html', page(root, 'about', 'About', body, desc='What the catalog is, how it is organised, sources, licence and disclosure.'))

def build_404():
    root = ''
    body = f'<div class="nf"><h1>404</h1><p>This page is not in the catalog.</p><a class="btn" href="{root}index.html">Return home</a></div>'
    write('404.html', page(root, '', 'Not found', body))

def main():
    copy_assets()
    build_home()
    build_catalog()
    for f in FIELD_ORDER: build_field(f)
    for c in CHS: build_chapter(c)
    for h in H: build_detail(h)
    build_methods(); build_about(); build_404()
    # summary
    n_pages = 1 + 1 + len(FIELD_ORDER) + len(CHS) + len(H) + 3
    print(f'built {n_pages} pages for {len(H)} hypotheses; fields ' + ', '.join(f'{f}:{len(BY_FIELD[f])}' for f in FIELD_ORDER))

if __name__ == '__main__':
    main()
