---
name: wpk-audit
description: Check skill metadata, local prompt fixtures and web interfaces in an isolated workspace.
---
# Audit a workspace

Use the activated kit. Run agnix --target codex --format json DIR and plugin-eval analyze DIR --format json on the selected skill with the audit profile. Inspect each finding in context. Keep prompt tests on local echo fixtures. Do not send metrics, prompts or project files to external models. For UI checks use the browser profile and a clean Playwright context with local fixtures. Report skipped checks separately.
