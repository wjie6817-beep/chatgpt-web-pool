# chatgpt-web-pool

> **Cross-client web ChatGPT & multi-model shared pool orchestrator for Antigravity, Claude Code, and OpenAI Codex CLI.**  
> 将灵感探讨、文字润色、改写、翻译与多模型交叉审稿分流到你本地 Chrome 中**已手动登录**的 ChatGPT / 第三方合租面板（如 `aizex.me/plusPool` 等镜像页），把本地 Coding Agent 宝贵的配额留给核心编码、文件操作与命令行测试。

---

## 核心作用 / What It Does

1. **本地配额兜底与省流（Quota-Fallback Offloading）**
   * 当你的 **Antigravity**、**Claude Code** 或 **Codex CLI** 滚窗/周配额接近见底，或者遇到限流时，AI 可自动将长文润色、头脑风暴、摘要翻译等纯文本重活外包给你浏览器里用不完的网页端额度池，并将结果直接写回本地文件。
2. **多模型一键切换（Multi-Model Pool）**
   * 支持直接调度同一网页面板下挂载的多个模型系列，并支持 `类别>子模型` 二级菜单自动展开：
     * `GPT-6.2`（深度润色、逻辑推敲） / `GPT-6.2 Instant`（极速改写、翻译）
     * `ChatGPT Work (Codex) [6.2 sol]`（代码草稿与排错）
     * `更多模型 [Deep Research]`（长程综合调研）
     * `Grok 系列 [原生]`（发散脑暴、犀利反方视角）
     * `Claude Code 网页版 [原生]`（长文写作、架构讨论）
     * `Gemini 系列 [原生]` / `香蕉模型 [Nano Banana]` / `DeepSeek 系列`
3. **零凭证安全设计（Zero-Credential Architecture）**
   * 仓库**不保存、不读取任何账号密码、Cookie 或 Token**；所有登录态均由你自己在隔离的 Chrome Profile 中手动完成，纯本地通过 Chrome DevTools Protocol（CDP，默认 `127.0.0.1:9229`）收发消息。
4. **多客户端原生兼容（Open Agent Skills Standard）**
   * 采用开放 `SKILL.md` 规范，一套脚本同时兼容 **Antigravity**、**Claude Code** 和 **OpenAI Codex CLI**（支持 Windows / macOS / Linux）。

---

## 一键让你的 AI 自动配置 / Zero-Touch AI Setup

如果你正在使用 **Antigravity / Claude Code / Codex CLI**，直接把下面这句话发给你的 AI 助手即可自动拉取并配好环境：

```text
请帮我拉取并自动配置这个 Skill：https://github.com/wjie6817-beep/chatgpt-web-pool
（克隆后运行 python scripts/setup_skill.py --auto，并检查 CDP 通道状态）
```

---

## 手动安装与多客户端配置 / Installation

### 1. 按客户端克隆到全局 Skills 目录

* **Antigravity（Windows PowerShell）**
  ```powershell
  git clone https://github.com/wjie6817-beep/chatgpt-web-pool.git "$env:USERPROFILE\.gemini\config\skills\chatgpt-web-pool"
  cd "$env:USERPROFILE\.gemini\config\skills\chatgpt-web-pool"
  python scripts/setup_skill.py --auto --client antigravity
  ```
* **Claude Code（macOS / Linux / Git Bash）**
  ```bash
  git clone https://github.com/wjie6817-beep/chatgpt-web-pool.git ~/.claude/skills/chatgpt-web-pool
  cd ~/.claude/skills/chatgpt-web-pool && python3 scripts/setup_skill.py --auto --client claude
  ```
* **OpenAI Codex CLI（macOS / Linux / Windows）**
  ```bash
  git clone https://github.com/wjie6817-beep/chatgpt-web-pool.git ~/.codex/skills/chatgpt-web-pool
  cd ~/.codex/skills/chatgpt-web-pool && python3 scripts/setup_skill.py --auto --client codex
  ```
* **一次装给本机全部已安装客户端**
  ```bash
  python3 scripts/setup_skill.py --auto --client all
  ```

### 2. 启动独立 AI Chrome（端口 `9229`）并手动登录一次

如果你已经使用过 `gemini-web-agent`，可以直接**共用同一个 `9229` 端口和 `~/.gemini-web-chrome` 窗口**，无需另开浏览器；否则运行：

```bash
python scripts/setup_skill.py --launch-chrome
```

在弹出的隔离 Chrome 窗口中访问 `https://chatgpt.com` 或你的合租面板（如 `https://aizex.me/plusPool` → 点击 **「点此一键使用」**）完成手动登录，随后可运行体检确认连通：

```bash
python scripts/setup_skill.py --doctor
```

---

## 各客户端调用方式 / How to Trigger

* **Antigravity & Claude Code**：直接自然语言描述即可自动激活（如 *“用 aizex 合租面板的 GPT 6.2 帮我润色这段摘要”*、*“省点本地额度，让网页端 Grok 和 DeepSeek 分别提三条修改意见”*），也可在 Claude Code 中使用 `/chatgpt-web-pool`。
* **OpenAI Codex CLI**：在对话中使用 `$chatgpt-web-pool` 显式点名调用，或直接提及 `aizex` / `GPT 6.2` 触发。

---

## CLI 命令行速查 / CLI Reference

```powershell
# 查看当前网页端可用的模型菜单
.venv\Scripts\python.exe scripts\chatgpt_web.py --list-models

# 指定模型新开对话并把结果保存为本地 Markdown 文件
.venv\Scripts\python.exe scripts\chatgpt_web.py --new-chat --model "GPT-6.2" --prompt-file ".\prompt.txt" --out-file ".\reply.md" --timeout 180

# 切换其他模型（支持 Category>SubModel 二级菜单写法）
.venv\Scripts\python.exe scripts\chatgpt_web.py --new-chat --model "Grok" --prompt "从反方视角给出三条尖锐质疑" --out-file ".\grok.md"

# 在当前对话继续追问（不加 --new-chat）
.venv\Scripts\python.exe scripts\chatgpt_web.py --prompt "请精简为 200 字以内摘要" --out-file ".\summary.md"
```

---

## 隐私与安全 / Privacy & Security

* 本项目纯本地运行，绝不采集、上传或硬编码任何邮箱、密码、Cookie 或 API Key。
* 遇到会话过期或人机验证时，请直接在你本机开启的 AI Chrome 窗口中手动刷新或完成验证，脚本绝不尝试绕过任何风控或验证码。

## License

[MIT](LICENSE)
