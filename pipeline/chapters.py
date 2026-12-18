"""Canonical plan: five fields, ten chapters each. Codes refer to corpus ref-id prefixes.
X flood, M molecular-cell, G genomics, N neuro, I immuno, U micro, C clinical, B metabolism,
P chem/materials/physics, E eco/evo/plant, T methods/biotech/ai, H cognition, R review, K classics, S signalling
"""
FIELDS = [
 ('biomed', 'Biomedicine, Immunity & Clinical Translation', 'BIO',
  'Cancer, immunity, infection, metabolism, ageing and the evidence base of clinical medicine — where mechanism meets patients and populations.',
  ['C', 'I', 'U', 'B', 'S', 'M']),
 ('molecular', 'Molecular & Cellular Life', 'MOL',
  'Genes, RNAs, proteins, organelles and cells — how living systems are built, regulated, inherited and engineered.',
  ['M', 'G', 'T', 'S', 'P']),
 ('brain', 'Brain, Mind & Behaviour', 'BRN',
  'Circuits, cognition, mental health and the technologies that read and write the nervous system.',
  ['N', 'H', 'T', 'I', 'M']),
 ('planet', 'Evolution, Ecology & the Living Planet', 'PLN',
  'How life evolves, ecosystems work, plants feed the world, and the biosphere meets climate and chemistry.',
  ['E', 'U', 'G', 'P', 'T']),
 ('matter', 'Matter, Energy, Computation & Engineering', 'MAT',
  'AI for science, materials and energy, quantum and photonics, soft matter, robotics and the engineering of health.',
  ['P', 'T', 'X', 'M', 'N']),
]

CHAPTERS = [
 # ---------------- BIOMED ----------------
 ('biomed', 'tumour-ecosystems', 'Tumours as evolving ecosystems', 'tumour heterogeneity, cancer evolution, metastasis, tumour microenvironment, cancer metabolism, circulating tumour DNA', 'C,I,M,B,G'),
 ('biomed', 'immune-checkpoints-autoimmunity', 'Immunity, exhaustion and self-tolerance', 'T cell exhaustion, immune checkpoint therapy, autoimmunity, regulatory T cells, inflammasome, innate immune memory, B cell tolerance', 'I,C,S'),
 ('biomed', 'infection-antimicrobials', 'Infection, pathogens and antimicrobial resistance', 'viral infection, coronavirus, antimicrobial resistance, bacteriophage, malaria, tuberculosis, HIV, host-pathogen interaction, outbreak', 'U,I,C'),
 ('biomed', 'vaccines-antibodies-mRNA', 'Vaccines, antibodies and nucleic-acid therapeutics', 'vaccine immunogenicity, mRNA lipid nanoparticle, broadly neutralizing antibody, mucosal immunity, germinal centre, vaccine hesitancy, antigen design', 'I,U,T'),
 ('biomed', 'cardiometabolic-disease', 'Cardiometabolic disease', 'obesity, type 2 diabetes, insulin resistance, MASLD, cardiovascular disease, lipid metabolism, GLP-1 receptor agonist, hypertension, exercise', 'B,C,S'),
 ('biomed', 'ageing-geroscience', 'Ageing and geroscience', 'cellular senescence, inflammaging, proteostasis, longevity intervention, epigenetic clock, caloric restriction, partial reprogramming, frailty', 'B,M,C,S'),
 ('biomed', 'neuro-psych-clinical', 'Neurology and psychiatry at the bedside', 'Alzheimer disease, Parkinson disease, stroke, multiple sclerosis, depression, schizophrenia, autism, pain, sleep disorder, clinical neuroscience', 'N,C,H,S'),
 ('biomed', 'trials-evidence-policy', 'Trials, evidence and health policy', 'randomized controlled trial, real-world evidence, screening, prevention, health disparities, global health, health economics, clinical guidelines, pragmatic trial', 'C,H,X'),
 ('biomed', 'microbiome-one-health', 'Microbiome, host-microbe and One Health', 'gut microbiome, faecal microbiota transplant, host-microbe metabolism, probiotics, virome, zoonosis, environmental microbiome, microbiome-brain axis', 'U,I,B,E'),
 ('biomed', 'regenerative-stem-cell-therapy', 'Regenerative medicine and cell therapy', 'stem cell, organoid, CAR T cell therapy, gene therapy, tissue engineering, transplantation, induced pluripotent stem cell, regeneration, cell therapy', 'M,T,C,I'),
 # ---------------- MOLECULAR ----------------
 ('molecular', 'genome-architecture-regulation', 'Genome architecture and gene regulation', 'chromatin, 3D genome, enhancer, transcription factor, noncoding genome, epigenetic inheritance, histone modification, gene regulatory network', 'G,M'),
 ('molecular', 'rna-epitranscriptome', 'RNA, splicing and the epitranscriptome', 'RNA splicing, RNA modification, m6A, long noncoding RNA, circular RNA, microRNA, translation control, RNA binding protein, ribosome', 'M,G,T'),
 ('molecular', 'proteostasis-structure', 'Protein folding, structure and proteostasis', 'protein folding, chaperone, ubiquitin proteasome, phase separation, cryo-EM structure, allostery, protein aggregation, intrinsically disordered protein', 'M,S,P'),
 ('molecular', 'organelles-trafficking', 'Organelles, membranes and trafficking', 'mitochondria, lysosome, endoplasmic reticulum, autophagy, vesicle trafficking, membrane contact site, organelle dynamics, exosome, peroxisome', 'M'),
 ('molecular', 'cell-cycle-dna-repair', 'Cell cycle, DNA repair and genome stability', 'DNA replication, DNA repair, replication stress, cell cycle checkpoint, mitosis, chromosome segregation, aneuploidy, cell death, ferroptosis, meiosis', 'M,G'),
 ('molecular', 'development-stem-cells', 'Development, stem cells and regeneration', 'embryonic development, cell fate, stem cell niche, differentiation, organogenesis, regeneration, developmental timing, morphogen, organoid', 'M,G'),
 ('molecular', 'synthetic-biology-bioengineering', 'Synthetic biology and bioengineering', 'gene editing, CRISPR, base editing, prime editing, synthetic gene circuit, protein design, metabolic engineering, biosensor, synthetic genome, directed evolution', 'T,M'),
 ('molecular', 'genomics-evolutionary-genetics', 'Genomics, population genetics and human evolution', 'population genetics, GWAS, polygenic score, pangenome, ancient DNA, comparative genomics, genetic architecture, structural variation, conservation genomics', 'G,E,H'),
 ('molecular', 'single-cell-spatial-multiomics', 'Single-cell, spatial and multi-omic atlases', 'single-cell RNA sequencing, spatial transcriptomics, multi-omics, cell atlas, lineage tracing, cell state, perturbation screen, cell segmentation, foundation model single cell', 'T,M,G'),
 ('molecular', 'signalling-pharmacology', 'Signalling networks and chemical biology', 'kinase signalling, GPCR, ion channel, second messenger, protein interaction, drug discovery, targeted protein degradation, small molecule inhibitor, chemoproteomics, resistance', 'S,M,P,T'),
 # ---------------- BRAIN ----------------
 ('brain', 'circuits-computation', 'Circuits, codes and computation', 'neural circuit, neural code, connectomics, population dynamics, neuromodulation, interneuron, predictive processing, recurrent network, brain computation', 'N,T'),
 ('brain', 'memory-plasticity', 'Learning, memory and plasticity', 'memory consolidation, engram, synaptic plasticity, long-term potentiation, forgetting, replay, hippocampus, learning rule, memory reconsolidation', 'N,H'),
 ('brain', 'sensation-perception-action', 'Sensation, perception and action', 'visual cortex, olfaction, auditory cortex, somatosensory, motor control, active sensing, multisensory integration, sensory coding, proprioception', 'N'),
 ('brain', 'molecules-of-the-brain', 'Molecules, glia and development of the nervous system', 'glia, astrocyte, microglia, neuroinflammation, neurotransmitter, axon guidance, neurogenesis, myelin, synaptic pruning, neurodevelopment', 'N,M,I'),
 ('brain', 'cognition-decision-society', 'Cognition, decisions and society', 'decision making, reinforcement learning, economic behaviour, social behaviour, language, reasoning, collective behaviour, cultural evolution, computational psychiatry', 'H,N'),
 ('brain', 'psychiatry-mental-health', 'Psychiatry and mental health', 'depression, anxiety, psychosis, autism spectrum, addiction, trauma, digital mental health, psychiatric genetics, ketamine, psychological intervention', 'H,C,N'),
 ('brain', 'sleep-circadian-rhythms', 'Sleep and circadian rhythms', 'sleep, circadian clock, chronotype, sleep deprivation, shift work, dreaming, glymphatic, melatonin, time-restricted eating, seasonal rhythm', 'N,B,H'),
 ('brain', 'pain-interoception-body', 'Pain, interoception and the body', 'pain, nociception, itch, interoception, gut-brain axis, autonomic nervous system, placebo, inflammation and mood, vagus nerve, body representation', 'N,H,I'),
 ('brain', 'brain-aging-disease', 'Brain ageing and neurological disease', 'Alzheimer disease, Parkinson disease, amyotrophic lateral sclerosis, stroke recovery, neurovascular unit, blood-brain barrier, dementia, proteinopathy, neurodegeneration', 'N,C,M'),
 ('brain', 'neurotech-ai-mind', 'Neurotechnology, AI and the mind', 'brain-computer interface, deep brain stimulation, neuromodulation, neuroimaging, decoding, large language model brain, consciousness, neuroethics, wearable EEG', 'T,N,H'),
 # ---------------- PLANET ----------------
 ('planet', 'evolutionary-mechanisms', 'Evolutionary mechanisms', 'natural selection, adaptation, speciation, evolutionary developmental biology, molecular evolution, sexual selection, genetic conflict, evolvability, phylogenetics', 'E,G'),
 ('planet', 'biodiversity-ecosystems', 'Biodiversity and ecosystems', 'biodiversity, community ecology, food web, extinction risk, conservation, rewilding, ecosystem restoration, species interaction, macroecology, protected area', 'E'),
 ('planet', 'climate-earth-life', 'Climate, Earth systems and life', 'climate change, carbon cycle, biogeochemistry, ocean acidification, heatwave, drought, phenology, trophic mismatch, Earth system model, extreme weather', 'E,P'),
 ('planet', 'microbial-ecology-evolution', 'Microbial ecology and evolution', 'environmental microbiome, phage, horizontal gene transfer, symbiosis, microbial evolution, soil microbiome, marine microbiology, antibiotic resistance gene, biofilm, microbial community', 'U,E'),
 ('planet', 'plant-science-agriculture', 'Plants, crops and food systems', 'plant immunity, photosynthesis, plant development, crop yield, nitrogen use efficiency, drought tolerance, plant-microbe interaction, gene editing crops, root biology, food security', 'E,T'),
 ('planet', 'animal-behaviour-sociality', 'Animal behaviour and sociality', 'animal behaviour, animal cognition, cooperation, social learning, animal culture, collective movement, migration, neuroecology, eusociality, behavioural ecology', 'H,E,N'),
 ('planet', 'evolution-of-disease-one-health', 'Evolution of disease and One Health', 'zoonotic spillover, evolutionary medicine, antimicrobial resistance evolution, cancer evolution, virulence evolution, pathogen phylodynamics, wildlife disease, vector ecology, pandemic preparedness', 'U,C,E'),
 ('planet', 'sustainability-materials-energy', 'Sustainability, materials and energy transitions', 'green chemistry, carbon capture, sustainable materials, renewable energy, critical minerals, circular economy, battery recycling, catalysis sustainability, food waste, decarbonization', 'P,T'),
 ('planet', 'chemistry-physics-of-life', 'Chemistry and physics of life', 'origin of life, protocell, prebiotic chemistry, self-assembly, biophysics, active matter, synthetic cell, autocatalysis, RNA world, molecular evolution in vitro', 'P,M'),
 ('planet', 'human-futures-planetary-health', 'Planetary health and human futures', 'planetary health, urban ecology, Anthropocene, demography, environmental exposure, heat and health, air pollution, sustainable development, human-wildlife interface, environmental justice', 'E,C,H'),
 # ---------------- MATTER ----------------
 ('matter', 'ai-models-scientific-discovery', 'AI models for scientific discovery', 'AI for science, foundation model, large language model, autonomous laboratory, scientific agent, benchmark, machine learning interatomic potential, retrieval augmented generation, reproducibility of AI', 'T,X'),
 ('matter', 'machine-learning-biology', 'Machine learning for biology and medicine', 'protein structure prediction, protein design, generative biology, geometric deep learning, virtual cell, medical artificial intelligence, network medicine, drug repurposing computation, model interpretability', 'T,M,N'),
 ('matter', 'materials-by-design', 'Materials by design', 'materials discovery, high-throughput screening, metal-organic framework, perovskite, catalyst design, alloys, machine learning materials, robotic synthesis, defects, interfaces', 'P,T'),
 ('matter', 'energy-storage-conversion', 'Energy storage and conversion', 'battery, solid electrolyte, lithium metal anode, electrocatalysis, hydrogen production, fuel cell, solar fuel, CO2 reduction, supercapacitor, grid storage', 'P'),
 ('matter', 'quantum-photonics-computing', 'Quantum, photonics and condensed matter', 'quantum computing, quantum error correction, superconducting qubit, quantum materials, topological state, photonics, metamaterial, two-dimensional material, spintronics, quantum sensing', 'P,T'),
 ('matter', 'soft-matter-biophysics-mechanics', 'Soft matter, biophysics and mechanics', 'active matter, mechanobiology, hydrogel, biomaterial, self-assembly, microfluidics, cellular mechanics, liquid-liquid phase separation physics, tissue mechanics, DNA nanotechnology', 'P,M'),
 ('matter', 'nanomedicine-biosensing', 'Nanomedicine and biosensing', 'nanoparticle, drug delivery, lipid nanoparticle, biosensor, wearable sensor, point-of-care diagnostic, nanomedicine, exosome diagnostic, implantable sensor, CRISPR diagnostic', 'P,T,I'),
 ('matter', 'robotics-autonomous-systems', 'Robotics and autonomous systems', 'soft robot, robot learning, embodied artificial intelligence, surgical robot, legged locomotion, swarm robotics, human-robot interaction, manipulation, field robotics, micro-robot', 'T,P'),
 ('matter', 'data-computation-methods', 'Data, computation and methods', 'causal inference, statistical methodology, machine learning theory, simulation, high-performance computing, data privacy, reproducibility, network science, optimization, fair machine learning', 'T,X,H'),
 ('matter', 'engineering-for-health-planet', 'Engineering for health and planet', 'biomedical device, neural implant, organ-on-chip, synthetic biology application, water treatment, air quality monitoring, precision agriculture technology, manufacturing, biofoundry, bioeconomy', 'T,P,C'),
]

def all_chapters():
    out = []
    for f, fname, fp, fdesc, fcodes in FIELDS:
        for (ff, slug, title, query, codes) in CHAPTERS:
            if ff == f:
                out.append(dict(field=f, field_title=fname, prefix=fp, field_desc=fdesc, field_codes=fcodes,
                                slug=slug, title=title, query=query, codes=[c for c in codes.split(',')]))
    return out

if __name__ == '__main__':
    ch = all_chapters()
    print(len(ch), 'chapters')
    for c in ch: print(c['field'], c['slug'], c['title'])
