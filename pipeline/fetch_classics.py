#!/usr/bin/env python3
"""Fetch highly cited pre-2021 papers/reviews (classic literature) from Europe PMC, sorted by citation count.
Covers Nature Reviews*, Annual Reviews, Chemical Reviews, and flagship Nature/Science/Cell papers 2010-2020.
Writes data/classics.jsonl
"""
import json, os, sys, time, urllib.parse, urllib.request, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'classics.jsonl')
B = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search'
UA = {'User-Agent': 'hypotheses-classics/1.0 (academic literature mining)'}

REVIEW_JOURNALS = ['Nature Reviews Genetics','Nature Reviews Molecular Cell Biology','Nature Reviews Immunology','Nature Reviews Cancer',
 'Nature Reviews Microbiology','Nature Reviews Neuroscience','Nature Reviews Drug Discovery','Nature Reviews Disease Primers',
 'Nature Reviews Chemistry','Nature Reviews Physics','Nature Reviews Materials','Nature Reviews Earth & Environment',
 'Nature Reviews Bioengineering','Nature Reviews Methods Primers','Annual Review of Biochemistry','Annual Review of Cell and Developmental Biology',
 'Annual Review of Genetics','Annual Review of Immunology','Annual Review of Neuroscience','Annual Review of Physiology',
 'Annual Review of Plant Biology','Annual Review of Ecology, Evolution, and Systematics','Annual Review of Pathology','Chemical Reviews']
FLAGSHIP = ['Nature','Science','Cell','Nature Medicine','Nature Biotechnology','Nature Methods','Cell Metabolism','Immunity','Nature Genetics','Cancer Cell','Molecular Cell','Neuron','Developmental Cell','Current Biology','Cell Reports','Science Translational Medicine','Science Immunology','Nature Cell Biology','Nature Structural & Molecular Biology','Nature Chemical Biology','Nature Microbiology','Nature Ecology & Evolution','Nature Neuroscience','Nature Immunology','Nature Cancer','Nature Metabolism','Nature Aging','Nature Plants','Nature Chemistry','Nature Materials','Nature Nanotechnology','Nature Physics','Nature Human Behaviour','Nature Genetics']

PROBES = ['aging hallmarks','telomere','CRISPR','microbiome','cancer immunotherapy','single-cell RNA','Alzheimer','senescence','autophagy','circadian rhythm',
 'transposable elements','synthetic biology','plant immunity','mRNA vaccine','antibiotic resistance','epigenetics','evolution','machine learning',
 'quantum','climate change','neuroscience','immunology','metabolism','metagenomics','proteomics','stem cells','organoids','spatial transcriptomics',
 'vaccines','diabetes','obesity','cancer metastasis','genome','protein structure','RNA modification','DNA repair','cell death','inflammation','symbiosis',
 'photosynthesis','phase separation','chromatin','gene editing','immunotherapy','checkpoint inhibitor','CAR T','antibody','virus','bacteria','fungi',
 'antibiotic','microbiome-brain','gut-brain','sleep','memory','addiction','depression','schizophrenia','autism','pain','exercise','fasting','caloric restriction',
 'cholesterol','lipid','glucose','insulin','mitochondria','reactive oxygen','iron','ferroptosis','pyroptosis','innate immunity','interferon','inflammasome',
 'cell cycle','DNA replication','transcription','translation','ribosome','chaperone','proteasome','ubiquitin','signalling','kinase','GPCR','ion channel',
 'membrane','organelle','vesicle','exosome','extracellular matrix','mechanobiology','biophysics','optogenetics','biosensor','nanomedicine','drug delivery',
 'artificial intelligence','deep learning','foundation model','protein design','drug discovery','clinical trial','precision medicine','biomarker','liquid biopsy',
 'gene therapy','cell therapy','tissue engineering','regenerative medicine','reproductive biology','development','embryo','placenta','meiosis','sex chromosome',
 'plant biology','crop','nitrogen','carbon cycle','biodiversity','extinction','ocean','soil','biogeochemistry','ecosystem','food web','evolutionary biology',
 'comparative genomics','ancient DNA','human evolution','population genetics','molecular evolution','RNA splicing','non-coding RNA','lncRNA','microRNA','circular RNA',
 'epitranscriptome','histone','chromatin remodeling','3D genome','enhancer','promoter','gene regulation','cell atlas','single-cell multiomics','spatial biology',
 'cryo-EM','structural biology','computational biology','systems biology','network biology','mathematical biology','synthetic gene circuit','biocontainment',
 'biomaterials','catalysis','electrochemistry','battery','superconductor','topological material','2D material','perovskite','nanophotonics','optics','metamaterial'] 

def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:
            time.sleep(1.5 * (k + 1))
    return None

def main():
    seen = set()
    if os.path.exists(OUT):
        for l in open(OUT, encoding='utf-8'):
            try: seen.add(json.loads(l).get('key'))
            except Exception: pass
    f = open(OUT, 'a', encoding='utf-8')
    n = 0
    jr = ' OR '.join(f'JOURNAL:"{j}"' for j in FLAGSHIP)
    for probe in PROBES:
        # 1) reviews from review journals 2015-2020 sorted by citations, top 4
        q = f'({probe}) AND (FIRST_PDATE:[2015-01-01 TO 2020-12-31]) AND ({jr})'
        url = B + '?' + urllib.parse.urlencode({'query': q, 'format': 'json', 'pageSize': 4, 'resultType': 'core', 'sort': 'CITED desc'})
        d = get(url)
        if d:
            for r in d.get('resultList', {}).get('result', []):
                key = r.get('doi') or r.get('id') or r.get('pmid')
                if not key or key in seen: continue
                seen.add(key)
                yr = r.get('pubYear') or ''
                title = (r.get('title') or '').strip()
                j = r.get('journalInfo', {}).get('journal', {}).get('title') or r.get('journalTitle') or ''
                ab = re.sub(r'<[^>]+>', ' ', r.get('abstractText') or '')
                ab = re.sub(r'\s+', ' ', ab).strip()
                # keep only if pre-2021 and has abstract & cite count
                if not ab or not yr or yr > '2020': continue
                f.write(json.dumps({'key': key, 'doi': r.get('doi', ''), 'pmid': r.get('pmid', ''), 'title': title,
                                    'year': yr, 'venue': j, 'citations': r.get('citedByCount', 0), 'type': 'classic',
                                    'authors': (r.get('authorString') or '').split(', ')[:4], 'probe': probe, 'abstract': ab[:2600]}, ensure_ascii=False) + '\n')
                n += 1
        f.flush()
        time.sleep(0.25)
    f.close()
    print('classics added', n, 'unique', len(seen))

if __name__ == '__main__':
    main()
