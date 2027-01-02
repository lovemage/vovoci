<div align="center">

<img src="./logo.png" width="140" />

# VOVOCI

**思いつくまま話すだけ。整った文章に。**

デスクトップ向けの無料AI音声入力ツール。キーを押しながら話すと、VOVOCI が整理した文章を使用中のアプリにそのまま入力します。

![VOVOCI](./site/hero-en.webp)

[![Version](https://img.shields.io/badge/version-0.1.14-blue)](https://github.com/lovemage/vovoci/releases)
[![License](https://img.shields.io/badge/license-Apache%202.0-green)](./LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-4C8BF5)](https://github.com/lovemage/vovoci)
[![Downloads](https://img.shields.io/github/downloads/lovemage/vovoci/total)](https://github.com/lovemage/vovoci/releases)

Languages: [English](README.md) | [繁體中文](README.zh-TW.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md)

</div>

## v0.1.14 の新機能

**話すのはあなた。整えるのは VOVOCI。**

- **話した言葉を正しく** — 聞き間違いは前後の文脈から直し、言葉づかいと順序はそのまま残します。モデルが一部しか返さないときは、元の文章を使います。
- **思考の強さを選べる** — オフ、低、中、高から選べます。初期設定の「低」はほとんどの場面に合い、「高」は難しい内容に時間をかけ、「オフ」が最速です。
- **よく使う名前を知っています** — Seedance、Claude Code、DeepSeek、Cloudflare、Neon など 90 以上の製品名・技術名を内蔵。「cloud code」のような聞き間違いも自動で直します。
- **何をしているか一目で分かる** — デスクトップのオウムは、聞き取り中はオレンジ、文章の整理中は回転する緑の輪で知らせます。クリックで話し始め、ダブルクリックでウィンドウを開きます。
- **問題を先にお知らせ** — マイク、音声モデル、API Key が足りないときは、起動時と3時間ごとの自動チェックでウィンドウ上部に表示。クリックするだけで対処できます。
- **ワンクリックで更新** — 新しいバージョンはバナーでお知らせ。Windows ではクリックするとダウンロード、検証、再起動まで自動で行います。macOS と Linux ではダウンロードページを開きます。
- **小さなウィンドウとダークモード** — ウィンドウの占有面積を60%削減。ダークモードもワンクリックです。

v0.1.14 の更新：音声認識に必要なメモリが大幅に減りました。Intel のテスト用パソコンでは medium モデルが約 5 GB から 0.9 GB になり、10 分間使わないと自動で解放します。AI 補正をオフにして、音声認識だけで使うこともできます。

![VOVOCI](./site/parrot-states-en.webp)

## なぜ「構造化された音声入力」なのか？

話すことは、タイピングとは異なる思考回路を活性化させます — アイデアを探り、抜け漏れに気づき、リアルタイムで軌道修正できます。VOVOCIはその生の思考を整った構造化テキストに変換します。

- **話しながら考える** — 声に出すことで思考が外在化され、タイピングだけより速く脳が処理・整理できます
- **方向を修正する** — 自分の推論を声に出して聞き、おかしな点に気づき、文の途中でもアプローチを調整できます
- **あらゆる場面にそのまま使える** — 構造化された出力がIDE、エージェントプロンプト、メモ、チャットに直接流れます — 手直し不要です

## 仕組み

```mermaid
graph LR
    A[🎤 ホットキー長押し <br> 自然に話す] --> B[🖥️ ローカルSTT <br> faster-whisper]
    B --> C[🤖 LLMで整形 <br> お好みのプロバイダー]
    C --> D[📋 自動ペースト <br> アクティブウィンドウ]
```

> ローカルで文字起こし。APIキーはあなた自身のもの。LLMステップまでデータは外部に送信されません — どのプロバイダーを信頼するかはあなたが選べます。

## 特長

| 💰 API コストは任意 | 📖 用語スキャナー | 🪟 音声終了後の確認ウィンドウ |
|:---:|:---:|:---:|
| サブスクリプション不要。オンラインの有料 LLM API、無料枠のあるプロバイダー、またはローカルの OpenAI-compatible モデルサーバーを選べます。有料のネットワーク API 接続は必須ではありません。 | 内蔵プロンプトをAIエージェントにコピーするだけ — コードベースをスキャンして用語テーブルをエクスポートします。インポートすれば、すべての音声入力で正しいスペルが使われます。 | 音声終了時に確認ウィンドウを表示できます。左側に元の入力言語の文字起こし、右側に AI が再構成した意味内容を表示し、貼り付けやコピー前に確認できます。 |

## クイックスタート

### 配布パッケージ

| プラットフォーム | パッケージ | Release | 使い方 |
|:---|:---|:---|:---|
| Windows | `VOVOCI-portable-0.1.14.zip` または `VOVOCI-Setup-0.1.14.exe` | [vovoci/releases/latest](https://github.com/lovemage/vovoci/releases/latest) | ZIP を展開して初回起動ツールを実行するか、インストーラーを起動します。 |
| macOS | `VOVOCI-macOS-0.1.14-unsigned.dmg` | [vovoci/releases/latest](https://github.com/lovemage/vovoci/releases/latest) | `VOVOCI.app` を `Applications` に移動し、Gatekeeper の警告時は右クリックして「開く」を選びます。 |
| Linux x86_64 | `VOVOCI-Linux-0.1.14-x86_64.tar.gz` | [vovoci/releases/latest](https://github.com/lovemage/vovoci/releases/latest) | 展開して `VOVOCI/VOVOCI` を実行します。デスクトップ環境によっては入力補助ツールが必要です。 |

### メンテナー向けリリース手順

ローカル変更をリモート release とウェブサイトへ反映する場合は、次の手順を使います。

1. source の変更を `lovemage/vovoci` に commit して push します。`site/` と全言語の README を必ず含めます。
2. `site/` を変更して `main` に push すると、`site-deploy` workflow が `site/` を Cloudflare Worker `vovoci`（静的アセット、設定は `wrangler.jsonc`）にデプロイし、`https://vovoci.com` に反映されます。repo secrets に `CLOUDFLARE_API_TOKEN` と `CLOUDFLARE_ACCOUNT_ID` が必要です。手動でデプロイする場合はリポジトリのルートで `npx wrangler@4 deploy` を実行します。
3. 対応する version tag（例: `v0.1.14`）を push するか、`release` workflow を `release_version=0.1.14` で手動実行します。
4. Workflow は `APP_VERSION` の確認、テスト、3プラットフォームのビルドを行い、`lovemage/vovoci` Releases に公開します。
5. Windows installer/portable ZIP、macOS DMG、Linux x86_64 archive が Release にあることと、`https://vovoci.com` が最新サイトを表示することを確認します。

### ポータブル版（推奨）

1. [Releases](https://github.com/lovemage/vovoci/releases/latest) から `VOVOCI-portable-0.1.14.zip` をダウンロード
2. 解凍して `Run-VOVOCI-First-Time.cmd` を実行
3. `VOVOCI.exe` を起動

> STTモデルは初回使用時に自動ダウンロードされます（インターネット接続が一度だけ必要）。以降はローカルにキャッシュされ、オフラインで再利用できます。

### ソースから実行

```powershell
git clone https://github.com/lovemage/vovoci.git
cd vovoci
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## プロバイダー

VOVOCIは6つのLLMプロバイダーにすぐ対応し、ローカルの OpenAI-compatible モデルサーバーも使えます — ロックインはありません。

**OpenAI Compatible** · **OpenRouter** · **Xiaomi MiMo** · **Google Gemini** · **NVIDIA NIM** *（無料枠あり）* · **Local Model**

> 独自のローカル大規模モデルサーバーがある場合は、Local Model を選択し、API Base URL、モデル名、サーバーが必要とする場合のみ API Key を入力してください。これにより、有料オンライン API を必須にせずローカルモデルを利用できます。

## アプリのスクリーンショット

![VOVOCI App Screenshot](./docs/images/app-screenshot.png)

<div align="center">

🌐 [ウェブサイト](https://vovoci.com) · 📄 [Apache 2.0 License](./LICENSE)

</div>
