#!/bin/sh
# Writes new posts for a channel: feed/telegram/collect.sh work [how many] ["extra wish"]
# Uses the Claude Code login, or CLAUDE_CODE_OAUTH_TOKEN. It has no Telegram token and sends nothing.
set -eu
cd "$(dirname "$0")/../.."
channel=$1
file=feed/telegram/posts/$channel/$(date -u +%F).yaml
count=${2:-$(python3 -c "import yaml,sys; print(yaml.safe_load(open('feed/telegram/channels.yaml'))[sys.argv[1]]['collect'])" "$channel")}
[ -e "$file" ] && file=${file%.yaml}-$(date -u +%H%M).yaml
unset TELEGRAM_BOT_TOKEN
{ cat feed/telegram/collect.md
  printf '\n---\nChannel: %s\nFile: %s\nPosts: %s\nToday: %s\n%s\n' "$channel" "$file" "$count" "$(date -u +%F)" "${3:-}"
} | claude -p --settings feed/telegram/collect-settings.json --setting-sources project \
  --strict-mcp-config --tools WebSearch,WebFetch,Read,Write,Edit,Bash
[ -s "$file" ] || { echo "no posts were written"; exit 1; }
python3 feed/telegram/check.py "$file" --drop
