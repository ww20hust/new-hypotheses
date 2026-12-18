#!/bin/bash
# Wait (ground truth: running writer agents < 19) for a free slot, then claim the next batch prompt into /tmp/hyp_claim_<k>.txt (k=$1, default 0).
cd "$(dirname "$0")/.." || exit 1
K=${1:-0}
while :; do
  r=$(python3 pipeline/nudge.py | grep -c " run ")
  if [ "$r" -lt 17 ]; then
    python3 pipeline/take2.py > /tmp/hyp_claim_$K.txt; rc=$?
    if [ $rc -eq 0 ]; then echo "CLAIMED $K r=$r"; exit 0; fi
    if [ $rc -eq 4 ]; then echo QUEUE_EMPTY; exit 4; fi
  fi
  sleep 5
done
