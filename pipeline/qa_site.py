#!/usr/bin/env python3
"""Static QA of the built site: broken internal links, missing ids for citation anchors, duplicate ids, missing alt, page counts."""
import os, re, sys, json, collections, html as H
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')

def main():
    pages = {}
    for dp, dn, fn in os.walk(SITE):
        for f in fn:
            if f.endswith('.html'):
                p = os.path.join(dp, f); pages[os.path.relpath(p, SITE)] = open(p, encoding='utf-8').read()
    # collect ids per page
    ids = {}
    for p, t in pages.items():
        ids[p] = set(re.findall(r'\bid="([^"]+)"', t))
    errs = []; warns = []
    # duplicate ids
    for p, t in pages.items():
        c = collections.Counter(re.findall(r'\bid="([^"]+)"', t))
        d = [k for k, v in c.items() if v > 1]
        if d: errs.append(f'{p}: duplicate ids {d[:5]}')
    href_re = re.compile(r'href="([^"#][^"]*?)(#[^"]*)?"')
    n_links = 0
    for p, t in pages.items():
        base = os.path.dirname(p)
        for m in re.finditer(r'<a\b[^>]*href="([^"]+)"', t):
            href = H.unescape(m.group(1))
            if href.startswith(('http://', 'https://', 'mailto:', 'data:', 'javascript:')): continue
            n_links += 1
            path, _, frag = href.partition('#')
            path = path.partition('?')[0]
            if path == '' and frag == '': continue
            if path == '':
                target = p
            else:
                if path.startswith('/'): target = path.lstrip('/')
                else: target = os.path.normpath(os.path.join(base, path)).replace('\\', '/')
                if target.endswith('/'): target += 'index.html'
                elif not os.path.splitext(target)[1]: target += '/index.html'
            if target not in pages and not os.path.exists(os.path.join(SITE, target)):
                errs.append(f'{p}: broken link {href[:90]}'); continue
            if frag and target in ids and frag not in ids[target] and frag not in ('main', 'cat-q', 'cat-grid'):
                errs.append(f'{p}: missing anchor #{frag} in {target}')
        # cite anchors exist on same page
        for m in re.finditer(r'data-ref="(ref-\d+)"', t):
            if m.group(1) not in ids[p]: errs.append(f'{p}: citation anchor {m.group(1)} missing'); break
        for m in re.finditer(r'<img\b([^>]*)>', t):
            if 'alt=' not in m.group(1): warns.append(f'{p}: img without alt')
        if '<title>' not in t: errs.append(f'{p}: no title')
        if 'name="description"' not in t: warns.append(f'{p}: no description')
        if t.count('<main') != 1: errs.append(f'{p}: main count {t.count("<main")}')
        if t.count('<h1') != 1: warns.append(f'{p}: h1 count {t.count("<h1")}')
    # required pages
    # script<->stylesheet contract: every class the JS adds/removes toggles must be backed by a CSS rule
    jsp = os.path.join(SITE, 'assets', 'site.js'); cssp = os.path.join(SITE, 'assets', 'site.css')
    if os.path.exists(jsp) and os.path.exists(cssp):
        js = open(jsp, encoding='utf-8').read(); css = open(cssp, encoding='utf-8').read()
        toggled = set(re.findall(r"classList\.(?:add|remove|toggle)\('([\w-]+)'", js))
        for c in sorted(toggled):
            if not re.search(r'\.' + re.escape(c) + r'(?![\w-])', css):
                errs.append(f'assets/site.js toggles class "{c}" that has no CSS rule in site.css')
        # every element id the script looks up must exist on at least one page that loads the script
        for i in sorted(set(re.findall(r"getElementById\('([\w-]+)'\)", js))):
            if not any(re.search(r'id="' + re.escape(i) + r'"', t) for t in pages.values()):
                errs.append(f'assets/site.js looks up #{i} which exists on no page')
        for g in sorted(set(re.findall(r"querySelectorAll\('\.([\w-]+)'\)", js))):
            if not re.search(r'\.' + re.escape(g) + r'(?![\w-])', css):
                errs.append(f'assets/site.js queries .{g} that has no CSS rule')
    for req in ['index.html', 'catalog/index.html', 'methods/index.html', 'about/index.html', '404.html', 'assets/site.css', 'assets/site.js']:
        if not os.path.exists(os.path.join(SITE, req)): errs.append(f'missing {req}')
    for e in errs[:60]: print('ERROR', e)
    if len(errs) > 60: print(f'... {len(errs)-60} more errors')
    for w in warns[:30]: print('WARN', w)
    print(f'QA: {len(pages)} html pages, {n_links} internal links, {len(errs)} errors, {len(warns)} warnings')
    sys.exit(1 if errs else 0)

if __name__ == '__main__':
    main()
