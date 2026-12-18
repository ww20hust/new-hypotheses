#!/bin/zsh
# Exit as soon as a writer slot is free (or queue is empty). Then claim one batch.
cd /Users/bdba/Desktop/cursor_project_ww/1219-new-hypotheses-from-everyday-unpadded-research
while true; do
  out=$(python3 pipeline/take_if_slot.py 2>/dev/null)
  rc=$?
  if [ $rc -eq 0 ]; then print -r -- "$out" > /tmp/hyp_pending_prompt.txt; echo "CLAIMED $(grep -o 'data/briefs/[^ ]*\.md' /tmp/hyp_pending_prompt.txt | head -1)"; exit 0; fi
  if [ $rc -eq 4 ]; then echo QUEUE_EMPTY; exit 0; fi
  sleep 4
done
