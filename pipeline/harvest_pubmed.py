#!/usr/bin/env python3
"""Harvest abstracts from PubMed (NCBI E-utilities) for Nature/Science/Cell families + NEJM/Lancet/JAMA, 2021-2026.
Writes one JSONL per journal under data/corpus/.
"""
import json, os, sys, time, random, re, urllib.parse, urllib.request, xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'corpus')
os.makedirs(OUT, exist_ok=True)

API_KEY = os.environ.get('NCBI_API_KEY', '')
BASE = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
UA = {'User-Agent': 'hypotheses-harvester/1.0 (academic literature mining)'}

# (file slug, PubMed journal title [ta], cap, field hint)
JOURNALS = [
    # --- multidisciplinary / flagship ---
    ('nature', 'Nature', 7500, 'multidisciplinary'),
    ('science', 'Science', 9100, 'multidisciplinary'),
    ('nat-commun', 'Nat Commun', 5000, 'multidisciplinary'),
    ('sci-adv', 'Sci Adv', 4500, 'multidisciplinary'),
    ('cell-reports', 'Cell Rep', 3500, 'multidisciplinary'),
    ('current-biology', 'Curr Biol', 2500, 'evolution-ecology'),
    ('nat-hum-behav', 'Nat Hum Behav', 1600, 'cognition-behaviour'),
    # --- molecular & cell biology ---
    ('cell', 'Cell', 2900, 'molecular-cell'),
    ('nat-cell-biol', 'Nat Cell Biol', 1600, 'molecular-cell'),
    ('mol-cell', 'Mol Cell', 2500, 'molecular-cell'),
    ('nat-struct-mol-biol', 'Nat Struct Mol Biol', 1500, 'molecular-cell'),
    ('nat-chem-biol', 'Nat Chem Biol', 1800, 'molecular-cell'),
    ('dev-cell', 'Dev Cell', 1500, 'molecular-cell'),
    ('cell-chem-biol', 'Cell Chem Biol', 1000, 'molecular-cell'),
    ('structure', 'Structure', 1100, 'molecular-cell'),
    ('nat-methods', 'Nat Methods', 2400, 'methods'),
    ('cell-systems', 'Cell Syst', 700, 'methods'),
    ('cell-stem-cell', 'Cell Stem Cell', 1100, 'molecular-cell'),
    ('cell-metab', 'Cell Metab', 1300, 'metabolism'),
    ('nat-metab', 'Nat Metab', 1400, 'metabolism'),
    ('nat-biotechnol', 'Nat Biotechnol', 2500, 'biotech'),
    ('nat-biomed-eng', 'Nat Biomed Eng', 1200, 'biotech'),
    # --- genetics, genomics, evolution, plant ---
    ('nat-genetics', 'Nat Genet', 2200, 'genomics'),
    ('cell-genomics', 'Cell Genom', 800, 'genomics'),
    ('nat-ecol-evol', 'Nat Ecol Evol', 1900, 'evolution-ecology'),
    ('nat-plants', 'Nat Plants', 1700, 'plant'),
    # --- neuroscience & cognition ---
    ('nat-neurosci', 'Nat Neurosci', 1800, 'neuro'),
    ('neuron', 'Neuron', 2300, 'neuro'),
    ('nat-mach-intell', 'Nat Mach Intell', 180, 'ai-methods'),
    # --- immunology & microbiology ---
    ('nat-immunol', 'Nat Immunol', 1900, 'immuno'),
    ('immunity', 'Immunity', 1300, 'immuno'),
    ('sci-immunol', 'Sci Immunol', 1000, 'immuno'),
    ('nat-microbiol', 'Nat Microbiol', 1800, 'micro'),
    ('cell-host-microbe', 'Cell Host Microbe', 1300, 'micro'),
    ('sci-signal', 'Sci Signal', 900, 'signalling'),
    # --- cancer & clinical ---
    ('nat-medicine', 'Nat Med', 1900, 'clinical'),
    ('nat-cancer', 'Nat Cancer', 1200, 'clinical'),
    ('cancer-cell', 'Cancer Cell', 1200, 'clinical'),
    ('sci-transl-med', 'Sci Transl Med', 2000, 'clinical'),
    ('med', 'Med', 900, 'clinical'),
    ('nat-aging', 'Nat Aging', 1300, 'clinical'),
    ('nejm', 'N Engl J Med', 1400, 'clinical'),
    ('lancet', 'Lancet', 1650, 'clinical'),
    ('jama', 'JAMA', 3700, 'clinical'),
    ('lancet-oncol', 'Lancet Oncol', 950, 'clinical'),
    ('jama-oncol', 'JAMA Oncol', 1200, 'clinical'),
    ('lancet-infect', 'Lancet Infect Dis', 950, 'clinical'),
    ('jama-intern-med', 'JAMA Intern Med', 1350, 'clinical'),
    # --- chemistry / materials / physics / reviews (for cross-domain bridges) ---
    ('nat-chem', 'Nat Chem', 1700, 'chem'),
    ('nat-materials', 'Nat Mater', 2000, 'materials'),
    ('nat-nanotech', 'Nat Nanotechnol', 1500, 'materials'),
    ('nat-physics', 'Nat Phys', 200, 'physics'),
    ('nat-rev-genet', 'Nat Rev Genet', 400, 'review'),
    ('nat-rev-mol-cell-biol', 'Nat Rev Mol Cell Biol', 400, 'review'),
    ('nat-rev-immunol', 'Nat Rev Immunol', 400, 'review'),
    ('nat-rev-cancer', 'Nat Rev Cancer', 400, 'review'),
    ('nat-rev-microbiol', 'Nat Rev Microbiol', 400, 'review'),
    ('nat-rev-neurosci', 'Nat Rev Neurosci', 400, 'review'),
    ('nat-rev-dis-primers', 'Nat Rev Dis Primers', 400, 'review'),
    ('nat-rev-drug-discov', 'Nat Rev Drug Discov', 400, 'review'),
    ('nat-rev-chem', 'Nat Rev Chem', 300, 'review'),
    ('sci-robot', 'Sci Robot', 400, 'robotics'),
]

def http_get(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:
            time.sleep(1.5 * (k + 1))
    raise RuntimeError('failed ' + url[:120])

def esearch(term, retmax=0, retstart=0):
    q = urllib.parse.urlencode({'db': 'pubmed', 'term': term, 'retmax': retmax, 'retstart': retstart, 'retmode': 'json'})
    if API_KEY: q += '&api_key=' + API_KEY
    d = json.loads(http_get(BASE + 'esearch.fcgi?' + q))
    return d['esearchresult']

def efetch(pmids):
    q = urllib.parse.urlencode({'db': 'pubmed', 'id': ','.join(pmids), 'rettype': 'abstract', 'retmode': 'xml'})
    if API_KEY: q += '&api_key=' + API_KEY
    return http_get(BASE + 'efetch.fcgi?' + q)

def clean_text(el):
    parts = []
    for node in el.iter():
        tag = node.tag.split('}')[-1]
        if tag == 'AbstractText':
            lab = node.attrib.get('Label')
            txt = ''.join(node.itertext())
            if lab: txt = f'{lab}: {txt}'
            parts.append(' ' + txt if parts else txt)
        elif tag in ('sup', 'italic', 'bold', 'sub') and node.text and parts:
            pass
    return re.sub(r'\s+', ' ', ' '.join(parts)).strip()

def parse_xml(xml_bytes):
    root = ET.fromstring(xml_bytes)
    recs = []
    for art in root.findall('.//PubmedArticle'):
        med = art.find('MedlineCitation')
        if med is None: continue
        pmid = med.findtext('PMID', '')
        a = med.find('Article')
        if a is None: continue
        title = ''.join(a.find('ArticleTitle').itertext()).strip() if a.find('ArticleTitle') is not None else ''
        title = re.sub(r'\s+', ' ', title).rstrip('.')
        jr = a.find('Journal')
        journal = jr.findtext('Title', '') if jr is not None else ''
        jt = jr.findtext('ISOAbbreviation', '') if jr is not None else ''
        pd = jr.find('JournalIssue').find('PubDate') if jr is not None and jr.find('JournalIssue') is not None else None
        year = ''
        if pd is not None:
            year = pd.findtext('Year', '') or ''
            if not year and pd.findtext('MedlineDate'):
                m = re.search(r'(19|20)\d{2}', pd.findtext('MedlineDate'))
                if m: year = m.group(0)
        abstract = ''
        ab = a.find('Abstract')
        if ab is not None:
            abstract = clean_text(ab)
        doi = ''
        for el in a.findall('ELocationID'):
            if el.attrib.get('EIdType') == 'doi': doi = (el.text or '').strip()
        if not doi:
            for aid in art.findall('.//ArticleId'):
                if aid.attrib.get('IdType') == 'doi': doi = (aid.text or '').strip(); break
        authors = []
        for au in a.findall('.//AuthorList/Author')[:4]:
            ln = au.findtext('LastName', ''); ini = au.findtext('Initials', '')
            if ln: authors.append(f'{ln} {ini}'.strip())
        ptypes = [pt.text for pt in a.findall('.//PublicationType') if pt.text]
        recs.append({'pmid': pmid, 'doi': doi, 'title': title, 'journal': journal, 'journal_abbr': jt, 'year': year,
                     'authors': authors, 'abstract': abstract, 'ptypes': ptypes})
    return recs

def harvest(slug, tag, cap, field, years=(2021, 2026)):
    out_path = os.path.join(OUT, slug + '.jsonl')
    if os.path.exists(out_path):
        n = sum(1 for _ in open(out_path))
        if n > 0:
            print(f'{slug}: exists ({n}) skip', flush=True); return
    term = f'"{tag}"[ta] AND {years[0]}/01/01:{years[1]}/12/31[dp] AND hasabstract[text]'
    res = esearch(term, 1)
    total = int(res.get('count', 0))
    if total == 0:
        term2 = f'"{tag}"[journal] AND {years[0]}/01/01:{years[1]}/12/31[dp] AND hasabstract[text]'
        res = esearch(term2, 1); total = int(res.get('count', 0)); term = term2
    print(f'{slug}: total={total} cap={cap}', flush=True)
    if total == 0:
        return
    # collect pmids (sample evenly if total > cap: split year ranges)
    pmids = []
    if total <= cap:
        for start in range(0, total, 5000):
            pmids += esearch(term, min(5000, total - start), start)['idlist']
            time.sleep(0.35)
            if len(pmids) >= cap: break
    else:
        # stratified by 24 six-month windows
        wins = []
        y0, y1 = years
        for y in range(y0, y1 + 1):
            wins.append((y, 1, 6)); wins.append((y, 7, 12))
        per = max(20, cap // len(wins) + 1)
        for (y, m0, m1) in wins:
            end_d = 30 if m0 == 1 else 31
            t = f'"{tag}"[ta] AND {y}/{m0:02d}/01:{y}/{m1:02d}/{end_d}[dp] AND hasabstract[text]'
            if '"journal"' in term: t = t.replace('[ta]', '[journal]')
            r = esearch(t, 1); c = int(r.get('count', 0))
            if c == 0: continue
            take = min(per, c)
            # evenly spaced offsets
            if take < c:
                offs = sorted(set(int(i * (c - 1) / (take - 1)) if take > 1 else 0 for i in range(take)))
            else:
                offs = list(range(0, c))
            got = []
            chunk_start = 0
            # fetch ids in blocks: request windows around offsets via retstart=off, retmax=1 groups -> too many requests.
            # simpler: pull first `take` with random start within window
            if take >= c:
                r2 = esearch(t, min(c, 9999), 0)
                pmids += r2.get('idlist', [])[:take]
            else:
                # pull `take` ids spread across the window in blocks of ~take/8
                nb = 8; per_b = max(1, take // nb)
                for bi in range(nb):
                    start = int(bi * (c - per_b) / max(1, nb - 1))
                    r2 = esearch(t, per_b, start)
                    pmids += r2.get('idlist', [])
                    time.sleep(0.35)
            time.sleep(0.35)
    pmids = [p for p in dict.fromkeys(pmids)]
    print(f'{slug}: fetching {len(pmids)} abstracts', flush=True)
    tmp = out_path + '.part'
    with open(tmp, 'w', encoding='utf-8') as f:
        for k in range(0, len(pmids), 180):
            batch = pmids[k:k+180]
            try:
                xml = efetch(batch)
                recs = parse_xml(xml)
            except Exception as e:
                print('  batch error', k, str(e)[:80], flush=True); time.sleep(2); continue
            for r in recs:
                r['field_hint'] = field
                if r['abstract']:
                    f.write(json.dumps(r, ensure_ascii=False) + '\n')
            if (k // 180) % 10 == 0:
                print(f'  {slug} {k}/{len(pmids)}', flush=True)
            time.sleep(0.08)
    os.replace(tmp, out_path)
    n = sum(1 for _ in open(out_path))
    print(f'{slug}: wrote {n}', flush=True)

if __name__ == '__main__':
    sel = sys.argv[1:]
    part = None; nparts = 1
    if sel and sel[0].startswith('part='):
        a, _, b = sel[0][5:].partition('/')
        part, nparts = int(a), int(b); sel = sel[1:]
    for idx, (slug, tag, cap, field) in enumerate(JOURNALS):
        if part is not None and idx % nparts != part: continue
        if sel and slug not in sel: continue
        try:
            harvest(slug, tag, cap, field)
        except Exception as e:
            print(f'{slug}: FAILED {e}', flush=True)
