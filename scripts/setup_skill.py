#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
setup_skill.py - Cross-platform installer and CDP diagnostics for chatgpt-web-pool.
Compatible with Antigravity, Claude Code, OpenAI Codex CLI, and ~/.agents/skills.
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SKILL_NAME = "chatgpt-web-pool"
DEFAULT_CDP_PORT = 9229
COPY_ITEMS = ("SKILL.md", "README.md", "requirements.txt", "LICENSE", "scripts")


def client_roots() -> dict[str, Path]:
    home = Path.home()
    return {
        "antigravity": home / ".gemini" / "config" / "skills",
        "claude": home / ".claude" / "skills",
        "codex": home / ".codex" / "skills",
        "agents": home / ".agents" / "skills",
    }


def resolve_target_dirs(source_root: Path, client: str, explicit_target: str = "") -> list[Path]:
    if explicit_target:
        return [Path(explicit_target).expanduser().resolve()]

    roots = client_roots()
    if client == "all":
        existing = [(r / SKILL_NAME).resolve() for r in (roots["antigravity"], roots["claude"], roots["codex"]) if r.parent.exists()]
        return existing or [(roots["antigravity"] / SKILL_NAME).resolve()]

    if client in roots:
        return [(roots[client] / SKILL_NAME).resolve()]

    # client == "auto": keep in-place if already inside a known skill root
    resolved_src = source_root.resolve()
    for root in roots.values():
        if resolved_src == (root / SKILL_NAME).resolve():
            return [resolved_src]
    for root in (roots["antigravity"], roots["claude"], roots["codex"], roots["agents"]):
        if root.exists() or root.parent.exists():
            return [(root / SKILL_NAME).resolve()]
    return [(roots["antigravity"] / SKILL_NAME).resolve()]


def sync_files(source_root: Path, target_dir: Path) -> bool:
    if source_root.resolve() == target_dir.resolve():
        return False
    target_dir.mkdir(parents=True, exist_ok=True)
    ignore = shutil.ignore_patterns(".git", ".venv", "venv", "__pycache__", "*.pyc", ".DS_Store")
    for item in COPY_ITEMS:
        src = source_root / item
        dst = target_dir / item
        if not src.exists():
            continue
        if src.is_dir():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=ignore)
        else:
            shutil.copy2(src, dst)
    return True


def venv_python_path(skill_dir: Path) -> Path:
    if platform.system().lower().startswith("win"):
        return skill_dir / ".venv" / "Scripts" / "python.exe"
    return skill_dir / ".venv" / "bin" / "python"


def ensure_venv_and_deps(skill_dir: Path, skip_pip: bool = False) -> dict:
    py = venv_python_path(skill_dir)
    created = False
    if not py.exists():
        venv_dir = skill_dir / ".venv"
        proc = subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], capture_output=True, text=True)
        if proc.returncode != 0:
            return {
                "venv_python": str(py),
                "venv_created": False,
                "dependencies_ready": False,
                "error": (proc.stderr or proc.stdout).strip(),
            }
        created = True

    def check_import() -> bool:
        p = subprocess.run([str(py), "-c", "import playwright; print('OK')"], capture_output=True, text=True)
        return p.returncode == 0 and "OK" in p.stdout

    ready = check_import()
    err = ""
    if not ready and not skip_pip:
        req = skill_dir / "requirements.txt"
        cmd = [str(py), "-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", str(req)]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            rc = p.returncode
            err = p.stderr or ""
        except subprocess.TimeoutExpired:
            rc = 1
            err = "pip install timed out (>120s)"
        if rc != 0:
            mirror_cmd = [
                str(py), "-m", "pip", "install", "--disable-pip-version-check", "-q",
                "-i", "https://pypi.tuna.tsinghua.edu.cn/simple", "-r", str(req),
            ]
            try:
                p2 = subprocess.run(mirror_cmd, capture_output=True, text=True, timeout=120)
                if p2.returncode == 0:
                    err = ""
                else:
                    err = (p2.stderr or err).strip()
            except subprocess.TimeoutExpired:
                err = f"{err}; mirror fallback timed out (>120s)".strip("; ")
        ready = check_import()

    return {
        "venv_python": str(py),
        "venv_created": created,
        "dependencies_ready": ready,
        "error": err or None,
    }


def probe_cdp_http(port: int, timeout_sec: float = 1.5) -> dict | None:
    """Probe http://127.0.0.1:<port>/json/version bypassing system proxies."""
    url = f"http://127.0.0.1:{port}/json/version"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(url, timeout=timeout_sec) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            if isinstance(data, dict) and (data.get("webSocketDebuggerUrl") or data.get("Browser")):
                return data
    except Exception:
        pass
    return None


def find_chrome_executable() -> str:
    sys_name = platform.system().lower()
    candidates: list[str] = []
    if sys_name.startswith("win"):
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        la = os.environ.get("LOCALAPPDATA", "")
        candidates.extend([
            rf"{pf}\Google\Chrome\Application\chrome.exe",
            rf"{pf86}\Google\Chrome\Application\chrome.exe",
            rf"{la}\Google\Chrome\Application\chrome.exe",
            rf"{pf86}\Microsoft\Edge\Application\msedge.exe",
            rf"{pf}\Microsoft\Edge\Application\msedge.exe",
        ])
    elif sys_name == "darwin":
        candidates.extend([
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ])
    else:
        for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
            found = shutil.which(name)
            if found:
                candidates.append(found)
    for c in candidates:
        if c and Path(c).exists():
            return c
    return ""


def get_ai_profile_dir() -> Path:
    home = Path.home()
    gemini_chrome = home / ".gemini-web-chrome"
    if gemini_chrome.exists():
        return gemini_chrome
    return home / ".ai-web-chrome"


def launch_isolated_chrome(port: int) -> dict:
    if probe_cdp_http(port):
        return {"already_running": True, "port": port, "profile_dir": str(get_ai_profile_dir())}
    exe = find_chrome_executable()
    if not exe:
        raise RuntimeError("No Chrome/Edge/Chromium executable found on this machine.")
    profile_dir = get_ai_profile_dir()
    profile_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        exe,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
    ]
    kwargs: dict = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if platform.system().lower().startswith("win"):
        kwargs["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen(cmd, **kwargs)
    return {"already_running": False, "launched": True, "port": port, "profile_dir": str(profile_dir), "exe": exe}


def main() -> None:
    parser = argparse.ArgumentParser(description="Setup and diagnose chatgpt-web-pool skill")
    parser.add_argument("--auto", action="store_true", help="Install/sync skill files and setup .venv")
    parser.add_argument(
        "--client",
        default="auto",
        choices=("auto", "antigravity", "claude", "codex", "agents", "all"),
        help="Target AI client skills directory",
    )
    parser.add_argument("--target", default="", help="Explicit target skill directory")
    parser.add_argument("--skip-pip", action="store_true", help="Skip pip install step")
    parser.add_argument("--doctor", action="store_true", help="Check .venv dependencies and Chrome CDP readiness")
    parser.add_argument("--launch-chrome", action="store_true", help="Launch isolated AI Chrome profile with CDP")
    parser.add_argument("--chrome-port", type=int, default=DEFAULT_CDP_PORT, help="Chrome CDP port (default 9229)")
    args = parser.parse_args()

    source_root = Path(__file__).resolve().parent.parent

    if args.launch_chrome:
        info = launch_isolated_chrome(args.chrome_port)
        print(f"ok | chrome_cdp | port={info['port']} | profile={info['profile_dir']} | already_running={info['already_running']}")
        return

    targets = resolve_target_dirs(source_root, args.client, args.target)
    if args.auto or args.target or args.client != "auto":
        for t in targets:
            sync_files(source_root, t)
            venv_info = ensure_venv_and_deps(t, skip_pip=args.skip_pip)
    else:
        t = targets[0]
        venv_info = ensure_venv_and_deps(t, skip_pip=True)

    primary = targets[0]
    cdp_info = probe_cdp_http(args.chrome_port)
    cdp_tag = f"ready:{args.chrome_port}" if cdp_info else f"inactive:{args.chrome_port}"
    deps_tag = "ok" if venv_info["dependencies_ready"] else "missing"
    ok_flag = venv_info["dependencies_ready"] and (cdp_info is not None if args.doctor else True)
    cli_path = primary / "scripts" / "chatgpt_web.py"
    print(
        f"ok={str(ok_flag).lower()} | cdp={cdp_tag} | deps={deps_tag} "
        f"| py={venv_info['venv_python']} | cli={cli_path}"
    )
    if not venv_info["dependencies_ready"]:
        if venv_info.get("error"):
            print(f"error: {venv_info['error']}", file=sys.stderr)
        sys.exit(1)
    if args.doctor and cdp_info is None:
        print(
            f"hint: Chrome CDP port {args.chrome_port} is inactive. Run `--launch-chrome` to start an isolated AI Chrome window.",
            file=sys.stderr,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
