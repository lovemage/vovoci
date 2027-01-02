<div align="center">

<img src="./logo.png" width="140" />

# VOVOCI

**隨口說，就能打出通順文字**

免費的桌面 AI 語音輸入工具。按住一個鍵，想到什麼說什麼，VOVOCI 會把條理清楚的文字直接打進你正在用的程式。

![VOVOCI](./site/hero-zh.webp)

[![Version](https://img.shields.io/badge/version-0.1.14-blue)](https://github.com/lovemage/vovoci/releases)
[![License](https://img.shields.io/badge/license-Apache%202.0-green)](./LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-4C8BF5)](https://github.com/lovemage/vovoci)
[![Downloads](https://img.shields.io/github/downloads/lovemage/vovoci/total)](https://github.com/lovemage/vovoci/releases)

Languages: [English](README.md) | [繁體中文](README.zh-TW.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md)

</div>

## v0.1.14 新功能

**你負責說，它負責整理。**

- **你說什麼，就寫對什麼** — 聽錯的字會依照前後文改正，你的用詞和順序保持原樣。如果模型只回傳片段，就直接給你原本說的話。
- **思考強度自己選** — 可以選關閉、低、中、高。預設的「低」適合大多數情況；「高」會花更多時間處理難判斷的內容；「關閉」最快。
- **認得你常用的專有名詞** — Seedance、Claude Code、DeepSeek、Cloudflare、Neon 等 90 多個產品與技術名稱已經內建，常見的誤聽（例如「cloud code」）也會自動改正。
- **一眼就知道它在做什麼** — 桌面上的鸚鵡在聆聽時是橘圈，整理文字時是轉動的綠圈。點一下開始說話，點兩下打開視窗。
- **有問題，先告訴你** — 沒有麥克風、沒有語音模型、沒填 API Key？開啟時和每三小時都會自動檢查，直接顯示在視窗上方，點一下就能處理。
- **點一下就更新** — 有新版本時，視窗上方會出現提示。在 Windows 上點一下，就會自動下載、核對並重新開啟；macOS 與 Linux 會開啟下載頁。
- **視窗更小，還有深色模式** — 視窗佔用的螢幕空間少了六成，深色模式一鍵切換。

v0.1.14 更新：語音辨識使用的記憶體大幅減少。在我們的 Intel 測試電腦上，medium 模型從約 5 GB 降到 0.9 GB，閒置十分鐘後還會自動釋放。現在也可以關掉 AI 整理，只用語音辨識。

![VOVOCI](./site/parrot-states-zh.webp)

## 為什麼要結構化語音？

說話會啟動一種不同的思考方式 — 你會探索想法、發現漏洞，並即時修正方向。VOVOCI 把這些原始思考轉化為乾淨的結構化輸出，讓你可以：

- **邊說邊想** — 語音將思緒外化，幫助大腦比純打字更快地處理和精煉想法
- **掌握方向** — 聽到自己的推理過程，發現哪裡不對，在句子說到一半時就調整開發方向
- **直送任何場景** — 結構化輸出直接流入你的 IDE、agent prompt、筆記或聊天視窗 — 不需要額外整理

## 運作方式

```mermaid
graph LR
    A[🎤 按住快捷鍵 <br> 自然說話] --> B[🖥️ 本機 STT <br> faster-whisper]
    B --> C[🤖 LLM 精煉 <br> 你選擇的供應商]
    C --> D[📋 自動貼上 <br> 作用中視窗]
```

> 本機轉錄。你自己的 API key。在 LLM 步驟之前，資料不會離開你的電腦 — 而且你可以選擇信任哪個供應商。

## 亮點

| 💰 API 成本可選 | 📖 術語掃描器 | 🪟 語音結束檢視視窗 |
|:---:|:---:|:---:|
| 不用訂閱。你可以使用付費網路 LLM API、免費額度供應商，或本地 OpenAI-compatible 大模型服務；不強制接入付費的網路 API。 | 把內建 prompt 複製到你的 AI agent — 它會掃描你的程式碼庫並匯出詞彙表。匯入後，每次聽寫都能用正確的拼寫。 | 語音結束時可彈出檢視視窗：左側顯示原始輸入語言轉錄，右側顯示 AI 重組後的語意內容，方便貼上或複製前確認。 |

## 快速開始

### Linux 備註

- `Linux` 為 Linux 平台版本（不是 `Lanus`）。
- 應用程式現在會自動儲存並在下次啟動時自動載入「目前選擇的模型」，不需每次重選。

### 發佈檔案

| 平台 | 檔案 | Release | 使用方式 |
|:---|:---|:---|:---|
| Windows | `VOVOCI-portable-0.1.14.zip` 或 `VOVOCI-Setup-0.1.14.exe` | [vovoci/releases/latest](https://github.com/lovemage/vovoci/releases/latest) | 解壓 ZIP 並執行首次啟動程式，或直接執行安裝程式。 |
| macOS | `VOVOCI-macOS-0.1.14-unsigned.dmg` | [vovoci/releases/latest](https://github.com/lovemage/vovoci/releases/latest) | 將 `VOVOCI.app` 拖到 `Applications`；若 Gatekeeper 擋住，請右鍵選擇「打開」。 |
| Linux x86_64 | `VOVOCI-Linux-0.1.14-x86_64.tar.gz` | [vovoci/releases/latest](https://github.com/lovemage/vovoci/releases/latest) | 解壓後執行 `VOVOCI/VOVOCI`；桌面環境可能仍需安裝輸入輔助工具。 |

### 維護者發佈流程

當本地變更準備更新到遠端 release 與網站時，使用以下流程：

1. 將 source 變更 commit 並 push 到 `lovemage/vovoci`，必須包含 `site/` 與全部語言 README。
2. 推送到 `main` 且變更 `site/` 時，`site-deploy` workflow 會把 `site/` 部署到 Cloudflare Worker `vovoci`（靜態資源，設定在 `wrangler.jsonc`），也就是 `https://vovoci.com`。需要在 repo secrets 設定 `CLOUDFLARE_API_TOKEN` 與 `CLOUDFLARE_ACCOUNT_ID`；手動部署可在專案根目錄執行 `npx wrangler@4 deploy`。
3. 推送對應版本 tag（例如 `v0.1.14`），或手動執行 `release` workflow 並填入 `release_version=0.1.14`。
4. Workflow 會檢查 `APP_VERSION`、執行測試、編譯三個平台，並發佈到 `lovemage/vovoci` Releases。
5. 確認 Release 內含 Windows 安裝程式與免安裝 ZIP、macOS DMG、Linux x86_64 壓縮檔，再確認 `https://vovoci.com` 已顯示最新網站。

### 免安裝版（推薦）

1. 從 [Releases](https://github.com/lovemage/vovoci/releases/latest) 下載 `VOVOCI-portable-0.1.14.zip`
2. 解壓縮後執行 `Run-VOVOCI-First-Time.cmd`
3. 啟動 `VOVOCI.exe`

> STT 模型在首次使用時自動下載（需要一次網路連線），之後會快取在本機供離線使用。

### 從原始碼安裝

```powershell
git clone https://github.com/lovemage/vovoci.git
cd vovoci
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## 供應商

VOVOCI 內建支援六個 LLM 供應商，也支援本機 OpenAI-compatible 模型服務 — 你永遠不會被綁定。

**OpenAI Compatible** · **OpenRouter** · **Xiaomi MiMo** · **Google Gemini** · **NVIDIA NIM** *（免費方案）* · **Local Model**

> 已經有自己的本地大模型服務？選擇 Local Model，填入本機 API Base URL、模型名稱，以及伺服器需要時才填 API Key。這可讓你使用本地大模型，不必強制接入付費網路 API。

## 應用程式截圖

![VOVOCI App Screenshot](./docs/images/app-screenshot.zh.png)

<div align="center">

🌐 [官方網站](https://vovoci.com) · 📄 [Apache 2.0 License](./LICENSE)

</div>
