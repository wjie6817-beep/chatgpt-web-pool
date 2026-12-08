#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
chatgpt_web.py - Connect to an already-logged-in ChatGPT or shared web pool tab
in a local Chrome CDP session (default http://127.0.0.1:9229) to switch models,
send prompts, and save replies locally without storing any credentials.
"""

import argparse
import os
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

DEFAULT_CDP_URL = os.environ.get("AI_CHROME_CDP_URL", "").strip() or "http://127.0.0.1:9229"


def find_chatgpt_page(browser, url_hint: str = ""):
    """Find an already-open ChatGPT or web-pool mirror tab in Chrome."""
    candidates = []
    for ctx in browser.contexts:
        for pg in ctx.pages:
            u = (pg.url or "").lower()
            if u.startswith("chrome://") or u.startswith("devtools://"):
                continue
            try:
                title = (pg.title() or "").lower()
            except Exception:
                title = ""
            if url_hint and url_hint.lower() in u:
                return pg
            if (
                "chatgpt" in title
                or "chatgpt.com" in u
                or "chat.openai.com" in u
                or "memofun" in u
                or "oaifree" in u
            ):
                candidates.append(pg)
                continue
            try:
                has_box = pg.locator(
                    '#prompt-textarea, button[data-testid="send-button"], button[aria-label*="发送提示词"]'
                ).count()
                if has_box > 0:
                    candidates.append(pg)
            except Exception:
                pass
    return candidates[0] if candidates else None


def start_new_chat(page) -> None:
    """Click the New Chat button if available."""
    selectors = [
        '[data-testid="create-new-chat-button"]',
        'button:has-text("创建新聊天")',
        'a:has-text("创建新聊天")',
        'button:has-text("New chat")',
        'button[aria-label*="新聊天"]',
        'button[aria-label*="New chat"]',
    ]
    for sel in selectors:
        loc = page.locator(sel).first
        try:
            if loc.count() > 0 and loc.is_visible():
                loc.click(force=True, timeout=3000)
                page.wait_for_timeout(800)
                return
        except Exception:
            continue


def get_assistant_messages(page) -> list[str]:
    """Extract all assistant message texts from the current conversation."""
    return page.evaluate(
        """() => {
            const nodes = [...document.querySelectorAll('[data-message-author-role="assistant"]')];
            if (nodes.length > 0) {
                return nodes.map(n => (n.innerText || '').trim());
            }
            const articles = [...document.querySelectorAll('article')];
            return articles.map(a => (a.innerText || '').trim());
        }"""
    )


def is_generating(page) -> bool:
    """Check if the assistant is currently streaming/thinking."""
    try:
        return page.evaluate(
            """() => {
                const stopBtn = document.querySelector(
                    'button[data-testid="stop-button"], button[aria-label*="停止"], button[aria-label*="Stop streaming"]'
                );
                return !!(stopBtn && stopBtn.offsetParent !== null);
            }"""
        )
    except Exception:
        return False


def open_model_menu(page):
    """Open the Radix/ChatGPT model switcher menu and return the trigger button."""
    btn = page.locator(
        'button.__composer-pill[aria-haspopup="menu"], button[data-testid="model-switcher-dropdown-button"]'
    ).last
    btn.wait_for(state="visible", timeout=10000)
    if btn.get_attribute("aria-expanded") != "true":
        btn.evaluate("el => el.focus()")
        page.keyboard.press("Enter")
        page.wait_for_timeout(500)
    return btn


def list_models(page) -> list[str]:
    """List top-level models/categories in the model switcher menu."""
    open_model_menu(page)
    items = page.evaluate(
        """() => [...document.querySelectorAll('[role="menuitem"], [role="menuitemradio"], [data-radix-collection-item]')]
            .map(el => (el.innerText || '').trim().replace(/\\s+/g, ' '))
            .filter(Boolean)"""
    )
    page.keyboard.press("Escape")
    return items


def select_model(page, model_spec: str) -> str:
    """Select a model (supports 'Name' or 'Category>SubModel') from the Radix menu."""
    parts = [p.strip() for p in model_spec.split(">", 1) if p.strip()]
    if not parts:
        return ""
    open_model_menu(page)
    target = parts[0].lower()
    items = page.locator('[role="menuitem"], [role="menuitemradio"], [data-radix-collection-item]')
    count = items.count()
    matched = None
    matched_text = ""
    for i in range(count):
        txt = (items.nth(i).inner_text() or "").strip().replace("\n", " ")
        if target in txt.lower():
            matched = items.nth(i)
            matched_text = txt
            break
    if matched is None:
        page.keyboard.press("Escape")
        raise ValueError(f"Model '{parts[0]}' not found in menu.")

    matched.evaluate("el => el.focus()")
    if len(parts) > 1 or matched.get_attribute("aria-haspopup") == "menu":
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(500)
        sub_items = page.locator('[role="menuitem"], [role="menuitemradio"], [data-radix-collection-item]')
        if len(parts) > 1:
            sub_target = parts[1].lower()
            for j in range(sub_items.count()):
                stxt = (sub_items.nth(j).inner_text() or "").strip().replace("\n", " ")
                if sub_target in stxt.lower():
                    sub_items.nth(j).evaluate("el => el.focus()")
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(400)
                    return f"{matched_text} > {stxt}"
        page.keyboard.press("Enter")
        page.wait_for_timeout(400)
    else:
        page.keyboard.press("Enter")
        page.wait_for_timeout(400)
    return matched_text


def send_prompt(page, prompt: str, new_chat: bool = False, model: str = "", timeout: int = 180) -> str:
    """Send a prompt to the ChatGPT/mirror tab and wait for the complete reply."""
    page.bring_to_front()
    if new_chat:
        start_new_chat(page)
    if model:
        select_model(page, model)

    before_msgs = get_assistant_messages(page)
    before_count = len(before_msgs)

    # Locate visible input box (#prompt-textarea ProseMirror or visible contenteditable)
    box = page.locator('#prompt-textarea:visible, div[contenteditable="true"]:visible, textarea:visible').first
    box.wait_for(state="visible", timeout=15000)
    box.evaluate("el => el.focus()")
    box.fill(prompt)
    page.wait_for_timeout(300)

    # Submit via Enter (most reliable in ProseMirror), fallback to JS click on send button
    box.press("Enter")
    page.wait_for_timeout(500)
    remaining = (box.inner_text() or "").strip()
    if remaining:
        send_btn = page.locator(
            'button[data-testid="send-button"], button[aria-label*="发送提示词"], button[aria-label*="Send"]'
        ).first
        if send_btn.count() > 0 and send_btn.is_enabled():
            send_btn.evaluate("el => el.click()")

    # Wait for generation to start & finish
    deadline = time.time() + timeout
    started = False
    last_text = ""
    stable_ticks = 0

    while time.time() < deadline:
        page.wait_for_timeout(700)
        generating = is_generating(page)
        msgs = get_assistant_messages(page)
        if generating or len(msgs) > before_count:
            started = True

        if started:
            cur_text = msgs[-1] if msgs else ""
            if not generating and cur_text and len(msgs) > before_count:
                if cur_text == last_text:
                    stable_ticks += 1
                    if stable_ticks >= 2:
                        return cur_text
                else:
                    last_text = cur_text
                    stable_ticks = 0
            elif cur_text != last_text:
                last_text = cur_text
                stable_ticks = 0

    if last_text:
        return last_text
    raise TimeoutError(f"Timed out after {timeout}s waiting for ChatGPT reply.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Call logged-in ChatGPT or shared web pool tab via Chrome CDP")
    parser.add_argument("--prompt", default="", help="Prompt text")
    parser.add_argument("--prompt-file", default="", help="Read prompt from file")
    parser.add_argument("--out-file", default="", help="Write reply to file")
    parser.add_argument("--new-chat", action="store_true", help="Start a new chat before sending")
    parser.add_argument(
        "--model",
        default="",
        help="Switch model before sending (e.g. 'GPT-6.2 Instant', 'DeepSeek', 'Grok', 'Category>SubModel')",
    )
    parser.add_argument("--list-models", action="store_true", help="List available models in the menu and exit")
    parser.add_argument("--url-hint", default="", help="Optional URL substring to match target tab")
    parser.add_argument("--cdp-url", default=DEFAULT_CDP_URL, help="Chrome CDP endpoint (default http://127.0.0.1:9229)")
    parser.add_argument("--timeout", type=int, default=180, help="Timeout in seconds")
    args = parser.parse_args()

    prompt = args.prompt
    if args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    if not args.list_models and not prompt.strip():
        print("error | empty prompt", file=sys.stderr)
        sys.exit(2)

    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(args.cdp_url)
        except Exception as exc:
            print(f"error | cdp_connect_failed | {exc}", file=sys.stderr)
            sys.exit(1)

        page = find_chatgpt_page(browser, url_hint=args.url_hint)
        if page is None:
            print(
                "error | no_chatgpt_tab | Please open ChatGPT (https://chatgpt.com) or your shared web pool panel "
                "(e.g. https://aizex.me/plusPool) in the CDP Chrome window and enter the chat page first.",
                file=sys.stderr,
            )
            sys.exit(1)

        if args.list_models:
            for item in list_models(page):
                print(item)
            return

        reply = send_prompt(page, prompt, new_chat=args.new_chat, model=args.model, timeout=args.timeout)

    if args.out_file:
        out = Path(args.out_file)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(reply, encoding="utf-8")
        print(f"ok | saved={out} | chars={len(reply)}")
    else:
        print(reply)


if __name__ == "__main__":
    main()
