#!/bin/zsh
# Drain helper: wait for a claim file to appear, print its first 3 lines summary.
cd /Users/bdba/Desktop/cursor_project_ww/1219-new-hypotheses-from-everyday-unpadded-research
for i in $(seq 1 200); do
  f=$(ls /tmp/hyp_claim_*.txt 2>/dev/null | sort | tail -1)
  if [ -n "$f" ] && [ "$f" != "$(cat /tmp/hyp_last_shown 2>/dev/null)" ]; then
    echo "$f" > /tmp/hyp_last_shown
    grep -m1 "You are" "$f" | cut -c1-90
    sed -n 3p "$f" | cut -c1-200
    exit 0
  fi
  sleep 3
done
echo TIMEOUT
