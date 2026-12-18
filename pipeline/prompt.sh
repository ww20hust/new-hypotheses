#!/bin/bash
# print the subagent prompt for the next queued batch. usage: pipeline/prompt.sh "PREFIX|slug|batch|n|ids|out|field"
IFS='|' read -r prefix slug batch n ids out field <<< "$1"
getrole() {
  case "$1" in
    BIO) case "$slug" in
      tumour-ecosystems) echo "a senior cancer biologist and physician-scientist";;
      immune-checkpoints-autoimmunity) echo "a senior immunologist and translational scientist";;
      infection-antimicrobials) echo "a senior infectious-disease scientist and microbiologist";;
      vaccines-antibodies-mRNA) echo "a senior vaccinologist and antibody engineer";;
      cardiometabolic-disease) echo "a senior physician-scientist in cardiometabolic medicine and metabolism";;
      ageing-geroscience) echo "a senior geroscientist";;
      neuro-psych-clinical) echo "a senior neurologist and psychiatrist";;
      trials-evidence-policy) echo "a senior clinical epidemiologist and health-policy researcher";;
      microbiome-one-health) echo "a senior microbiome scientist and physician";;
      regenerative-stem-cell-therapy) echo "a senior stem-cell biologist and regenerative-medicine researcher";;
      *) echo "a senior biomedical scientist";; esac;;
    MOL) echo "a senior molecular and cell biologist";;
    BRN) echo "a senior neuroscientist and cognitive scientist";;
    PLN) echo "a senior evolutionary biologist / ecologist / plant scientist";;
    MAT) echo "a senior physical scientist, engineer or computational scientist";;
  esac
}
if [ "$prefix" = "MOL" ]; then
  case "$slug" in
    genomics-evolutionary-genetics) role="a senior population geneticist and genomicist";;
    single-cell-spatial-multiomics) role="a senior computational biologist working on single-cell and spatial atlases";;
    synthetic-biology-bioengineering) role="a senior synthetic biologist and bioengineer";;
    rna-epitranscriptome) role="a senior RNA biologist";;
    proteostasis-structure) role="a senior structural biologist and protein biochemist";;
    signalling-pharmacology) role="a senior signalling biologist and chemical biologist";;
    development-stem-cells) role="a senior developmental biologist and stem-cell researcher";;
    cell-cycle-dna-repair) role="a senior genome-stability researcher";;
    organelles-trafficking) role="a senior cell biologist";;
    genome-architecture-regulation) role="a senior chromatin and gene-regulation researcher";;
  esac
elif [ "$prefix" = "BRN" ]; then
  case "$slug" in
    psychiatry-mental-health) role="a senior psychiatrist and clinical neuroscientist";;
    cognition-decision-society) role="a senior cognitive scientist / decision scientist";;
    brain-aging-disease) role="a senior neurologist and neurodegenerative-disease researcher";;
    neurotech-ai-mind) role="a senior neuroengineer and computational neuroscientist";;
    sleep-circadian-rhythms) role="a senior chronobiologist and sleep researcher";;
    molecules-of-the-brain) role="a senior neurobiologist";;
    pain-interoception-body) role="a senior pain and interoception researcher";;
    *) role="a senior systems neuroscientist";; esac
elif [ "$prefix" = "PLN" ]; then
  case "$slug" in
    plant-science-agriculture) role="a senior plant scientist and crop physiologist";;
    climate-earth-life) role="a senior Earth-system scientist and ecologist";;
    microbial-ecology-evolution) role="a senior microbial ecologist and evolutionary biologist";;
    animal-behaviour-sociality) role="a senior behavioural ecologist and animal-cognition researcher";;
    sustainability-materials-energy) role="a senior sustainability scientist and materials chemist";;
    chemistry-physics-of-life) role="a senior origins-of-life chemist and biophysicist";;
    human-futures-planetary-health) role="a senior planetary-health researcher and environmental epidemiologist";;
    biodiversity-ecosystems) role="a senior ecologist and conservation scientist";;
    evolution-of-disease-one-health) role="a senior evolutionary medicine researcher";;
    *) role="a senior evolutionary biologist";; esac
elif [ "$prefix" = "MAT" ]; then
  case "$slug" in
    ai-models-scientific-discovery) role="an AI researcher working on machine learning for science";;
    machine-learning-biology) role="a computational biologist and machine-learning researcher";;
    materials-by-design) role="a materials scientist and computational chemist";;
    energy-storage-conversion) role="a electrochemist and energy-materials researcher";;
    quantum-photonics-computing) role="a quantum information and condensed-matter physicist";;
    soft-matter-biophysics-mechanics) role="a soft-matter physicist and mechanobiologist";;
    nanomedicine-biosensing) role="a nanomedicine and biosensing researcher";;
    robotics-autonomous-systems) role="a robotics researcher";;
    data-computation-methods) role="a statistician and computer scientist working on methods";;
    engineering-for-health-planet) role="a biomedical engineer and sustainability engineer";;
  esac
fi
role=$(getrole "$prefix")
cat <<PROMPT
You are $role writing one batch of new, grounded scientific hypotheses for the "New Hypotheses from Everyday Unpadded Research" catalog. Project root: /Users/bdba/Desktop/cursor_project_ww/1219-new-hypotheses-from-everyday-unpadded-research — run everything from there.

1. Read your brief completely first: data/briefs/${slug}-${batch}.md (and the note data/plan/_sources.md). It specifies the output file (${out}), your ids (${ids}), your primary sub-topic, the JSON schema and the workflow.
2. HARD BUDGET: at most 18 tool calls in total. Batch queries in single Bash calls (shell for-loops); read only the brief, _sources.md, the seed file data/plan/${slug}.seed.json, and your own output. A search daemon is already running: \`python3 pipeline/search.py "query words" --n 8 --chars 450\` returns in ~0.1 s (use --full for complete abstracts, --list-refs X01234,K00017 --full to verify). When you reach 12 calls, stop searching and write.
3. Write your output file in ONE Bash heredoc or Write call (all ${n} hypotheses, complete), then run \`python3 pipeline/validate_hyp.py ${out}\` and fix every ERROR (also sensible WARNs: avoid News/Editorial refs, ensure every ref is cited). Exit when exit code 0.
4. Content rules: English only, no emojis, no hype; every ref id must be a real corpus paper whose abstract you actually read and whose finding you describe accurately; never invent numbers; hypotheses must go beyond the cited papers' own conclusions and be important, specific and falsifiable; vary the hypothesis families across the batch and give at least 3 entries a \`bridge\` string naming the transferred concept/method.
5. Never edit any file other than your own output file. Do not start background servers.
Return: the ${n} titles (one line each), the validator result, and the number of distinct corpus papers you read. (Coordination note: the coordinator launches batches by script; it does not read your report text, only the file you write and the validator exit code — so put your effort into the file.)
PROMPT
