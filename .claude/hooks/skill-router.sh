#!/usr/bin/env bash
# UserPromptSubmit hook: every message, remind Claude to pick and run the matching
# skill from the "خريطة المهارات" in CLAUDE.md by itself (the store owner won't name it).
cat <<'JSON'
{"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":"DHI skill routing: before working on this message, match it to the «خريطة المهارات» in CLAUDE.md and run the matching skill(s) yourself with the Skill tool, then follow them. The store owner will not name skills; choosing them is your job. Skip only for a plain greeting, thanks or a one-word yes/no. If a skill is already loaded this turn, don't load it again. In your reply, name the skills you used in one short Darija line (مثال: «خدمت بـ: hook-writing + ad-creative»)."}}
JSON
