#!/bin/zsh
# Wait until a subagent slot actually frees, then mark ONE next batch launched and print it.
cd /Users/bdba/Desktop/cursor_project_ww/1219-new-hypotheses-from-everyday-unpadded-research
D=/Users/bdba/.claude/projects/-Users-bdba-Desktop-cursor-project-ww-1218-claude-----------------/75451238-00d6-40f1-b4e7-56893d446f16/subagents
while true; do
  run=$(python3 pipeline/nudge.py | grep -c " run ")
  if [ "$run" -lt 20 ]; then break; fi
  sleep 5
done
sleep 2
python3 pipeline/bqueue.py sync >/dev/null
python3 pipeline/bqueue.py next 1
