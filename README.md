<div align="center">

<img src="./logo.png" width="140" />

# VOVOCI

**Say it messy. Get it clean.**

Free AI voice typing for your desktop. Hold a key, talk the way you think, and VOVOCI types clear, organised text into the app you are using.

![VOVOCI](./site/hero-en.webp)

[![Version](https://img.shields.io/badge/version-0.1.14-blue)](https://github.com/lovemage/vovoci/releases)
[![License](https://img.shields.io/badge/license-Apache%202.0-green)](./LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-4C8BF5)](https://github.com/lovemage/vovoci)
[![Downloads](https://img.shields.io/github/downloads/lovemage/vovoci/total)](https://github.com/lovemage/vovoci/releases)

Languages: [English](README.md) | [繁體中文](README.zh-TW.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md)

</div>

## What’s new in v0.1.14

**You talk. It tidies up. You keep working.**

- **Gets your words right** — Misheard words are corrected from the rest of what you said, while your own wording and order stay as they are. If the model returns only a fragment, you get your original words back.
- **Choose how hard it thinks** — Off, Low, Medium or High. Low is the default and suits most dictation; High spends longer on difficult passages; Off is fastest.
- **Knows the names you use** — Seedance, Claude Code, DeepSeek, Cloudflare, Neon: more than 90 product and tech names are built in, and common mishearings such as “cloud code” are corrected for you.
- **See what it is doing** — The desktop parrot shows an orange ring while it listens and a turning green ring while it writes. Click to talk, double-click to open the window.
- **Finds problems before you do** — No microphone, no speech model, no API key? VOVOCI checks at startup and every three hours, tells you at the top of the window, and one click takes you to the fix.
- **Updates in one click** — A new version shows up as a banner. On Windows, click it: VOVOCI downloads the update, verifies it, and reopens. On macOS and Linux it opens the download page.
- **Smaller window, dark mode** — The window takes 60% less screen space, and dark mode is one click away.

New in v0.1.14: speech recognition needs far less memory, about 0.9 GB instead of 5 GB with the medium model on our Intel test PC, and gives it back after ten idle minutes. You can also switch AI cleanup off and use speech recognition alone.

![VOVOCI](./site/parrot-states-en.webp)

## Why Structured Voice?

Speaking activates a different kind of thinking — you explore ideas, catch gaps, and course-correct in real time. VOVOCI turns that raw thinking into clean, structured output so you can:

- **Think while you speak** — voice externalizes your thoughts, helping your brain process and refine faster than typing alone
- **Steer your direction** — hear your own reasoning out loud, spot what's off, and adjust your development approach mid-sentence
- **Ship to any context** — structured output flows directly into your IDE, agent prompt, note, or chat — no cleanup needed

## How It Works

```mermaid
graph LR
    A[🎤 Hold Hotkey <br> Speak naturally] --> B[🖥️ Local STT <br> faster-whisper]
    B --> C[🤖 LLM Refine <br> Your chosen provider]
    C --> D[📋 Auto Paste <br> Active window]
```

> Local transcription. Your API key. No data leaves your machine until the LLM step — and you choose which provider to trust.

## Highlights

| 💰 Optional API Cost | 📖 Term Scanner | 🪟 Review Window |
|:---:|:---:|:---:|
| No subscription. You can use paid online LLM APIs, free-tier providers, or a local OpenAI-compatible model server. Paid network APIs are not required. | Copy a built-in prompt into your AI agent — it scans your codebase and exports a vocabulary table. Import it, and every dictation uses the right spelling. | When speech ends, VOVOCI can show a pop-up review window: the original transcript appears on the left, and the AI-restructured semantic output appears on the right before you paste or copy it. |

## Quick Start

### Linux Note

- `Linux` refers to the Linux platform version (not `Lanus`).
- The app now auto-saves and auto-loads the currently selected model on next launch, so you no longer need to re-select it every time.

### Release Packages

| Platform | Package | Release | How to use |
|:---|:---|:---|:---|
| Windows | `VOVOCI-portable-0.1.14.zip` or `VOVOCI-Setup-0.1.14.exe` | [vovoci/releases/latest](https://github.com/lovemage/vovoci/releases/latest) | Extract the ZIP and run `Run-VOVOCI-First-Time.cmd`, or launch the installer. |
| macOS | `VOVOCI-macOS-0.1.14-unsigned.dmg` | [vovoci/releases/latest](https://github.com/lovemage/vovoci/releases/latest) | Move `VOVOCI.app` to `Applications`, then right-click `Open` if Gatekeeper warns. |
| Linux x86_64 | `VOVOCI-Linux-0.1.14-x86_64.tar.gz` | [vovoci/releases/latest](https://github.com/lovemage/vovoci/releases/latest) | Extract the archive and run `VOVOCI/VOVOCI`; desktop input helpers may still be required. |

### Maintainer Release Workflow

Use this flow when local changes are ready to update the remote release and website:

1. Commit and push the source changes to `lovemage/vovoci`, including `site/` and all README language files.
2. Pushing `site/` changes to `main` runs the `site-deploy` workflow, which deploys `site/` to the `vovoci` Cloudflare Worker (static assets, configured in `wrangler.jsonc`) behind `https://vovoci.com`. It needs the `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` repository secrets; to deploy by hand, run `npx wrangler@4 deploy` from the repository root.
3. Push a matching version tag such as `v0.1.14`, or manually dispatch the `release` workflow with `release_version=0.1.14`.
4. The workflow validates `APP_VERSION`, runs tests, builds all three platforms, and publishes the assets to `lovemage/vovoci` Releases.
5. Confirm the Release contains the Windows installer/portable ZIP, macOS DMG, and Linux x86_64 archive, then check that `https://vovoci.com` shows the latest static site.

### Portable (Recommended)

1. Download `VOVOCI-portable-0.1.14.zip` from [Releases](https://github.com/lovemage/vovoci/releases/latest)
2. Extract and run `Run-VOVOCI-First-Time.cmd`
3. Launch `VOVOCI.exe`

> STT models auto-download on first use (internet required once), then cached locally for offline reuse.

### From Source

```powershell
git clone https://github.com/lovemage/vovoci.git
cd vovoci
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## Providers

VOVOCI works with six LLM providers out of the box, including local OpenAI-compatible model servers, so you're never locked in.

**OpenAI Compatible** · **OpenRouter** · **Xiaomi MiMo** · **Google Gemini** · **NVIDIA NIM** *(free tier)* · **Local Model**

> Running your own model server? Select Local Model, then enter your local API base URL, API key if your server requires one, and model name. This lets you use a local large language model without forcing a paid online API.

## App Screenshot

![VOVOCI App Screenshot](./docs/images/app-screenshot.png)

<div align="center">

🌐 [Website](https://vovoci.com) · 📄 [Apache 2.0 License](./LICENSE)

</div>
