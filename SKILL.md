---
name: chatgpt-web-pool
description: >-
  Connect to an already-logged-in web ChatGPT or third-party shared web pool mirror (such as aizex.me/plusPool)
  in a local Chrome CDP session (default 127.0.0.1:9229) to orchestrate multi-model text workflows
  (GPT-6.2, GPT-6.2 Instant, ChatGPT Work Codex 6.2 sol, Deep Research, Grok, Claude Code Web, Gemini,
  Nano Banana, DeepSeek) for brainstorming, prose polishing, rewriting, translation, and second-opinion review,
  saving replies directly to local files.
  Activate when: (1) the user asks to use "aizex", "shared pool / 合租面板", "GPT-6.2", "Grok", "DeepSeek",
  or another web-pool model; or (2) local Antigravity / Claude Code / Codex / Gemini Web quotas are nearly
  exhausted or rate-limited and heavy text/polishing tasks should be offloaded.
---

# ChatGPT Web Pool (Multi-Model Web & Shared Pool Orchestrator)

> **Security & Safety Boundaries**
> - **Never store, request, or hardcode credentials** (passwords, cookies, tokens). Always reuse the user's own manually logged-in browser session in an isolated Chrome CDP window (`127.0.0.1:9229` by default).
> - **Never bypass CAPTCHAs or anti-bot gates**. If the shared pool session expires or shows a verification prompt, pause and ask the user to refresh or complete it inside the Chrome window.
> - **Never kill or modify the user's daily Chrome profile**. Use `--launch-chrome` for an isolated profile (`~/.gemini-web-chrome` if present, otherwise `~/.ai-web-chrome`).

## Activation & Quota-Fallback Policy

Compatible with **Antigravity**, **Claude Code**, and **OpenAI Codex CLI**:

1. **Explicit Request**: Activate immediately whenever the user asks to use `aizex`, a shared web pool (`合租面板`), `GPT-6.2`, `GPT-6.2 Instant`, `Grok`, `DeepSeek`, or web ChatGPT.
2. **Quota-Fallback Offloading**: When local **Antigravity**, **Claude Code**, **Codex CLI**, or **Gemini Web** quotas are running low or rate-limited, proactively offload prose polishing, brainstorming, critique/devil's-advocate review, translation, and summarization to this web pool to preserve local coding/tool-use quota.

## Supported Multi-Model Matrix (`--model`)

The mirror/web model switcher supports selecting top-level models or expanding submenus via `Category>SubModel`:

| Model / Category | Best For | `--model` Example |
| :--- | :--- | :--- |
| **GPT-6.2** (thinking depth e.g. `极高`) | Deep prose polishing, academic logic refinement, brainstorming | `--model "GPT-6.2"` |
| **GPT-6.2 Instant** | Fast rewriting, translation, quick Q&A | `--model "GPT-6.2 Instant"` |
| **ChatGPT Work (Codex) [6.2 sol]** | Standalone code snippets, script drafts, debugging ideas | `--model "Codex"` |
| **更多模型 [Deep Research]** | Long-horizon synthesis and structured research briefs | `--model "Deep Research"` |
| **Grok 系列 [原生]** | Divergent ideation, sharp counter-arguments, trend sense | `--model "Grok"` |
| **Claude Code 网页版 [原生]** | Nuanced long-form drafting and architecture second opinions | `--model "Claude Code"` |
| **Gemini 系列 [原生]** | Long-context synthesis and cross-document checks | `--model "Gemini"` |
| **香蕉模型 [Nano Banana]** | Lightweight web image creation / editing fallback | `--model "Nano Banana"` |
| **DeepSeek 系列** | Chinese academic phrasing polish and reasoning comparison | `--model "DeepSeek"` |

> Use `"Category>SubModel"` (e.g., `--model "DeepSeek>R1"`) to expand nested menus automatically, or run `--list-models` to inspect the live menu items.

## Setup & Diagnostics

Run from the directory containing this `SKILL.md` (`SKILL_DIR`):

```bash
# Auto-install .venv + playwright (no browser binary download) and verify CDP
python scripts/setup_skill.py --auto
python scripts/setup_skill.py --doctor

# Optional: launch an isolated Chrome window on port 9229 for first-time manual login
python scripts/setup_skill.py --launch-chrome
```

## Cross-Platform CLI Usage

Resolve `SKILL_DIR` dynamically (do not hardcode user-specific paths):

**Windows (PowerShell):**
```powershell
$skillDir = "$env:USERPROFILE\.gemini\config\skills\chatgpt-web-pool"  # or ~/.claude/skills/... or ~/.codex/skills/...
$py = Join-Path $skillDir ".venv\Scripts\python.exe"
$cli = Join-Path $skillDir "scripts\chatgpt_web.py"

# 0. Inspect live model menu
& $py $cli --list-models

# 1. Start a fresh chat with a specific model and save the reply
& $py $cli --new-chat --model "GPT-6.2" --prompt-file "./prompt.txt" --out-file "./gpt_reply.md" --timeout 180

# 2. Get a second opinion from another model in the pool
& $py $cli --new-chat --model "Grok" --prompt "Give 3 sharp counter-arguments to this thesis." --out-file "./grok_critique.md"

# 3. Follow up in the active conversation (omit --new-chat)
& $py $cli --prompt "Provide 3 more concise academic title candidates." --out-file "./titles.md"
```

**macOS / Linux (Bash):**
```bash
SKILL_DIR="${SKILL_DIR:-$HOME/.gemini/config/skills/chatgpt-web-pool}"
PY="$SKILL_DIR/.venv/bin/python"
CLI="$SKILL_DIR/scripts/chatgpt_web.py"

"$PY" "$CLI" --list-models
"$PY" "$CLI" --new-chat --model "GPT-6.2" --prompt-file "./prompt.txt" --out-file "./gpt_reply.md" --timeout 180
```

## Troubleshooting
- **`no_chatgpt_tab`**: Ask the user to open ChatGPT (`https://chatgpt.com`) or their shared web pool panel (e.g., `https://aizex.me/plusPool` → click **「点此一键使用」**) in the CDP Chrome window so an active chat tab is open.
- **`cdp_connect_failed`**: Run `python scripts/setup_skill.py --launch-chrome` (or launch Chrome with `--remote-debugging-port=9229`) and confirm the user is logged in.
