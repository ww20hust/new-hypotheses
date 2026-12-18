#!/usr/bin/env python3
"""Fetch highly cited review-paper classics (2008-2020) from Europe PMC, sorted by citation count.
Writes data/classics_reviews.jsonl"""
import json, os, time, urllib.parse, urllib.request, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'classics_reviews.jsonl')
B = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search'
UA = {'User-Agent': 'hypotheses-classics/1.0 (academic literature mining)'}
JOURNALS = ['Nature reviews. Genetics','Nature reviews. Molecular cell biology','Nature reviews. Immunology','Nature reviews. Cancer',
 'Nature reviews. Microbiology','Nature reviews. Neuroscience','Nature reviews. Drug discovery','Nature reviews. Disease primers',
 'Nature reviews. Chemistry','Nature reviews. Materials','Nature reviews. Physics','Nature reviews. Earth & environment',
 'Nature reviews. Endocrinology','Nature reviews. Nephrology','Nature reviews. Cardiology','Nature reviews. Rheumatology',
 'Nature reviews. Gastroenterology & hepatology','Nature reviews. Clinical oncology','Nature reviews. Neurology','Nature reviews. Urology',
 'Nature reviews. Bioengineering','Nature Reviews Methods Primers','Annual Review of Biochemistry','Annual Review of Cell and Developmental Biology',
 'Annual Review of Genetics','Annual Review of Immunology','Annual Review of Neuroscience','Annual Review of Physiology','Annual Review of Pharmacology and Toxicology',
 'Annual Review of Plant Biology','Annual Review of Ecology, Evolution, and Systematics','Annual Review of Pathology','Annual Review of Microbiology',
 'Annual Review of Biophysics','Annual Review of Physical Chemistry','Annual Review of Materials Research','Annual Review of Condensed Matter Physics',
 'Annual Review of Psychology','Annual Review of Clinical Psychology','Annual Review of Public Health','Annual Review of Nutrition','Annual Review of Medicine',
 'Annual Review of Animal Biosciences','Annual Review of Chemical and Biomolecular Engineering','Annual Review of Statistics and Its Application',
 'Chemical Reviews','Chemical Society Reviews','Accounts of Chemical Research','Reviews of Modern Physics','Reports on Progress in Physics',
 'Living Reviews in Relativity','SIAM Review','ACM Computing Surveys','Foundations and Trends in Machine Learning','Cell Research',
 'Trends in Cell Biology','Trends in Biochemical Sciences','Trends in Neurosciences','Trends in Immunology','Trends in Microbiology','Trends in Genetics',
 'Trends in Plant Science','Trends in Ecology & Evolution','Trends in Molecular Medicine','Trends in Cognitive Sciences','Trends in Pharmacological Sciences',
 'Trends in Cancer','Trends in Endocrinology and Metabolism','Trends in Biotechnology','Trends in Chemistry',
 'Cancer Discovery','Clinical Microbiology Reviews','Microbiology and Molecular Biology Reviews','Physiological Reviews','Pharmacological Reviews','Endocrine Reviews',
 'The Lancet','The New England journal of medicine','JAMA','BMJ','Nature medicine','Cell','Science','Nature']
PROBES = ['cancer','immunology','immunometabolism','microbiome','neuroscience','memory','synaptic','glia','aging','senescence','longevity','metabolism','diabetes','obesity','cardiovascular',
 'lipid','mitochondria','autophagy','proteostasis','protein folding','phase separation','chromatin','epigenetics','transcription','RNA','splicing','translation','ribosome','DNA repair','replication',
 'cell cycle','mitosis','cell death','ferroptosis','inflammation','inflammasome','interferon','T cell','B cell','innate immunity','antibody','vaccine','viral','bacteriophage','bacteria','antibiotic resistance',
 'malaria','tuberculosis','HIV','hepatitis','coronavirus','pathogen','host-microbe','symbiosis','plant','photosynthesis','crop','plant immunity','development','stem cell','organoid','regeneration',
 'evolution','speciation','adaptation','phylogenetics','biodiversity','ecosystem','climate','carbon','biogeochemistry','ocean','soil','microbial ecology','animal behaviour','social behaviour','cognition',
 'decision making','language','consciousness','psychiatry','depression','schizophrenia','autism','addiction','pain','sleep','circadian','neuroimaging','connectome','optogenetics','brain-computer interface',
 'artificial intelligence','machine learning','deep learning','neural network','language model','generative','reinforcement learning','causal inference','statistics','optimization','quantum computing',
 'quantum materials','superconductivity','topological','photonics','metamaterials','2D materials','battery','electrocatalysis','catalysis','solar cell','perovskite','hydrogen','CO2','materials discovery',
 'soft matter','active matter','mechanobiology','biomaterials','nanomedicine','drug delivery','biosensor','cryo-EM','structural biology','drug discovery','GPCR','kinase','ion channel','signalling',
 'genomics','GWAS','single-cell','spatial transcriptomics','CRISPR','gene editing','gene therapy','synthetic biology','protein design','metabolic engineering','systems biology','network','precision medicine',
 'clinical trial','randomized','epidemiology','public health','health disparities','global health','screening','prevention','Alzheimer','Parkinson','stroke','multiple sclerosis','epilepsy',
 'heart failure','sepsis','kidney','liver','lung','gut','oncology','immunotherapy','checkpoint','CAR T','biomarker','liquid biopsy','pathology','probiotics','faecal transplant',
 'planetary health','food security','sustainability','green chemistry','circular economy','critical materials','energy transition','air pollution','urban','Anthropocene','extinction','conservation',
 'robotics','soft robot','autonomous','bioelectronics','wearable','implant','organ-on-chip','microfluidics','nanotechnology','origin of life','prebiotic','synthetic cell','evolution of cancer',
 'evolutionary medicine','zoonosis','antimicrobial','virulence','phylodynamics','comparative genomics','ancient DNA','population genetics','human evolution','pangenome','3D genome','enhancer','non-coding RNA','epitranscriptome','m6A']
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
            try:
                o = json.loads(l); seen.add((o.get('doi') or o.get('key') or '').lower())
            except Exception: pass
    f = open(OUT, 'a', encoding='utf-8'); n = 0
    jr = ' OR '.join(f'JOURNAL:"{j}"' for j in JOURNALS)
    for probe in PROBES:
        q = f'({probe}) AND ({jr}) AND (FIRST_PDATE:[2008-01-01 TO 2020-12-31])'
        url = B + '?' + urllib.parse.urlencode({'query': q, 'format': 'json', 'pageSize': 4, 'resultType': 'core', 'sort': 'CITED desc'})
        d = get(url)
        if not d: continue
        for r in d.get('resultList', {}).get('result', []):
            key = (r.get('doi') or r.get('id') or r.get('pmid') or '').lower()
            if not key or key in seen: continue
            yr = r.get('pubYear') or ''
            if not yr or yr > '2020' or yr < '2008': continue
            ab = re.sub(r'<[^>]+>', ' ', r.get('abstractText') or ''); ab = re.sub(r'\s+', ' ', ab).strip()
            if len(ab) < 150: continue
            seen.add(key)
            j = r.get('journalInfo', {}).get('journal', {}).get('title') or r.get('journalTitle') or ''
            f.write(json.dumps({'key': key, 'doi': r.get('doi', ''), 'pmid': r.get('pmid', ''), 'title': (r.get('title') or '').strip(), 'year': yr, 'venue': j,
                                'citations': r.get('citedByCount', 0), 'type': 'classic-review', 'authors': (r.get('authorString') or '').split(', ')[:4], 'probe': probe, 'abstract': ab[:2600]}, ensure_ascii=False) + '\n')
            n += 1
        f.flush(); time.sleep(0.2)
    f.close(); print('reviews added', n, 'total', len(seen))
if __name__ == '__main__':
    main()
