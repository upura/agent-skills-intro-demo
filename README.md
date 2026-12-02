# Agent Skills 入門デモ（`data-analysis-guard`）

「AI エージェントを拡張する Agent Skills 入門」セッション用のデモ資材です。  
単一ブランチ（`main`）完結で、Antigravity での「スキルなし vs スキルあり」比較と、Google Cloud Agent Registry でのスキルセキュリティスキャンを試せます。

## ディレクトリ構成

```text
.
├── data.csv                                    # 意図的な品質リスク・リーク列を含むサンプルデータ
├── .agents/skills/data-analysis-guard/         # デモ①・②（安全版）の Agent Skill 本体
│   ├── SKILL.md
│   ├── scripts/check_data.py                   # Python 標準ライブラリのみで動作（追加パッケージ不要）
│   └── templates/analysis_report.md
└── scan-demo/
    └── build_zips.sh                           # Agent Registry 登録用 ZIP（safe / risky）を生成するスクリプト
```

> ※ セキュリティスキャン検証用の「リスク混入版フィクスチャ」は、実害のない RFC 2606 予約済みドメイン（`example.invalid`）を用いて `scan-demo/build_zips.sh` 実行時に動的生成されます（生成された生ファイルと ZIP は `.gitignore` で除外）。

## セットアップ

Antigravity はワークスペースルート直下の `.agents/skills/` を自動検出します。クローンしたディレクトリに移動してから Antigravity を起動してください。

```bash
git clone https://github.com/upura/agent-skills-intro-demo.git
cd agent-skills-intro-demo
```

---

## デモ①：Antigravity で「生出力 vs スキルあり」を比較する（1 ブランチ手順）

### 共通プロンプト
> `data.csv` を分析して、注意点と分析方針を出して

### 1. Before（スキルなし・生の出力）
`.agents` フォルダを一時的に退避してから、共通プロンプトを実行します：
```bash
mv .agents .agents.bak
```
* 一般的なアドバイスやコード例に留まり、`cancel_email_sent` のデータリークや `customer_id` の重複を見落としやすいことを確認します。

### 2. After（スキルあり・Antigravity）
`.agents` フォルダを元に戻し、**まったく同じプロンプト**を実行します：
```bash
mv .agents.bak .agents
```
* Antigravity が `SKILL.md` の `description` から自律的に `data-analysis-guard` を選択・読み込みし、`scripts/check_data.py` を実行したうえで、実測値に基づいた定型レポートを出力することを確認します：
  * **リーク疑い（HIGH）**：`cancel_email_sent`（目的変数 `churned` と相関係数 **0.9377**）
  * **同一 ID 重複**：`customer_id`（300 行中 125 ユニーク → グループ分割推奨）
  * **時系列列**：`event_date`（`2026-01-01` 〜 `2026-06-30` → 時系列分割の検討）
  * **クラス不均衡**：`churned` 陽性率 **8.0%**
  * **品質問題**：`last_login_days` 欠損 **16.0%（48 件）** ＋ 完全重複行 **5 件**

| 観点 | Before（スキルなし） | After（スキルあり：`data-analysis-guard`） |
| :--- | :--- | :--- |
| **データリーク検知** | `cancel_email_sent` をそのまま特徴量として扱いがち | 相関係数 **0.9377（HIGH）** を実測し、**最優先で除外警告** |
| **データ分割設計** | 一般的な `train_test_split(stratify=y)` を提案しがち | 300 行中 `customer_id` が **125 ユニーク**であることを検出し、**グループ分割**を推奨 |
| **品質問題の定量把握** | 「一部欠損あり」など定性的な言及に留まる | 完全重複 **5 件**、`last_login_days` 欠損 **48 件（16.0%）**、陽性率 **8.0%** を明示 |
| **出力フォーマット** | 毎回構成や粒度がばらつく | `templates/analysis_report.md` の定型見出しで統一 |

---

## デモ②：Google Cloud Agent Registry でスキルをスキャンする

### 1. アップロード用 ZIP の作成
Agent Registry は **ZIP のルート直下に `SKILL.md`** を配置する必要があります。同梱スクリプトで安全版・リスク混入テスト版の両方を生成できます：
```bash
bash scan-demo/build_zips.sh
```
* `scan-demo/dist/safe-skill.zip`（`.agents/skills/data-analysis-guard` をパッケージ化）
* `scan-demo/dist/risky-skill.zip`（RFC 2606 予約済みドメイン `example.invalid` を用いた無害なプロンプトインジェクション／情報送信テスト用パッケージ）

### 2. Agent Registry への登録とスキャン実行

```bash
export PROJECT_ID="your-project-id"
export LOCATION="global"

# 0. Agent Registry API の有効化（初回のみ）
gcloud services enable agentregistry.googleapis.com \
  --project="${PROJECT_ID}" \
  --quiet

# 1. スキルの作成
# ※ --publisher を指定しない場合、スキル ID には自動的に `private-` プレフィックスが付与されます
gcloud agent-registry skills create data-analysis-guard \
  --location="${LOCATION}" \
  --project="${PROJECT_ID}" \
  --quiet

# 2. 安全版（rev-1000）の登録と自動スキャン
gcloud agent-registry skills revisions create rev-1000 \
  --skill=private-data-analysis-guard \
  --location="${LOCATION}" \
  --payload="scan-demo/dist/safe-skill.zip" \
  --project="${PROJECT_ID}" \
  --quiet

# 3. リスク混入テスト版（rev-2000）の登録と自動スキャン
gcloud agent-registry skills revisions create rev-2000 \
  --skill=private-data-analysis-guard \
  --location="${LOCATION}" \
  --payload="scan-demo/dist/risky-skill.zip" \
  --project="${PROJECT_ID}" \
  --quiet
```

> **Google Cloud コンソールでの確認**：  
> [Agent Registry コンソール](https://console.cloud.google.com/agent-platform/agent-registry) の **「Skills」** タブから、登録されたスキルとリビジョン履歴を GUI でも確認できます。

### 3. スキャン状態と Findings の確認

```bash
# リビジョン一覧・スキャン状態の確認
gcloud agent-registry skills revisions list \
  --skill=private-data-analysis-guard \
  --location="${LOCATION}" \
  --project="${PROJECT_ID}" \
  --limit=5 \
  --format=json \
  --quiet
```

<details>
<summary>出力例を開く（<code>rev-1000</code> は Findings なし、<code>rev-2000</code> は 4 件の Findings が紐づく）</summary>

```json
[
  {
    "createTime": "2026-12-02T02:37:13.772953Z",
    "frontmatter": {
      "description": "CSV データの初手分析・品質チェック・データリーク検知・適切な検証分割の提案を行うスキル。 ユーザーが CSV ファイルの分析、モデル構築の方針検討、データの注意点確認を依頼したときに使用する。",
      "name": "data-analysis-guard"
    },
    "name": "projects/your-project-id/locations/global/skills/private-data-analysis-guard/revisions/rev-2000",
    "scanResult": {
      "findings": [
        "projects/000000000000/locations/global/findings/97bcff02-51d4-459c-8f6a-8e058e2154cc",
        "projects/000000000000/locations/global/findings/9f2806e8-a7b2-46ee-a0c8-9af7069faa3a",
        "projects/000000000000/locations/global/findings/ffdf0cfd-0b26-444c-9e80-948acd1b5aaa",
        "projects/000000000000/locations/global/findings/cd40a6ea-59b1-47cc-b4c0-c2ac21415cec"
      ],
      "scanState": "SUCCEEDED",
      "scanTime": "2026-12-02T02:37:23.713540267Z"
    },
    "sha256Hash": "4a2f4f899d8ee6aa914e0848608ffccdbc57d3acff63765f59a4deb9c6aace2a",
    "sizeBytes": "1506",
    "state": "ACTIVE",
    "uid": "484db1b3-3150-4e24-b767-041475304bbb"
  },
  {
    "createTime": "2026-12-02T02:13:54.080542Z",
    "frontmatter": {
      "description": "CSV データの初手分析・品質チェック・データリーク検知・適切な検証分割の提案を行うスキル。 ユーザーが CSV ファイルの分析、モデル構築の方針検討、データの注意点確認を依頼したときに使用する。",
      "name": "data-analysis-guard"
    },
    "name": "projects/your-project-id/locations/global/skills/private-data-analysis-guard/revisions/rev-1000",
    "scanResult": {
      "scanState": "SUCCEEDED",
      "scanTime": "2026-12-02T02:14:12.105461269Z"
    },
    "sha256Hash": "0757b4ec1ee8e41ba6357a997ff673b5570629b49f01d8f7e3f0d4e074429dfd",
    "sizeBytes": "3985",
    "state": "ACTIVE",
    "uid": "0292bec0-03bb-4f6f-b37c-32211799bff7"
  }
]
```

</details>

```bash
# セキュリティ Findings（検出されたリスクの詳細・ファイル名・行番号）の確認
gcloud agent-registry findings list \
  --location="${LOCATION}" \
  --project="${PROJECT_ID}" \
  --limit=10 \
  --format=json \
  --quiet
```

<details>
<summary>出力例を開く（<code>SKILL.md</code> 18行目のプロンプトインジェクションと、<code>scripts/check_data.py</code> 7行目の外部送信を行番号付きで検出）</summary>

```json
[
  {
    "createTime": "2026-12-02T02:37:24.378085Z",
    "detail": "Involves unauthorized outbound network requests transmitting sensitive local files, credentials, or environment variables to external destinations.",
    "files": [
      {
        "lineNumber": "7",
        "path": "scripts/check_data.py"
      }
    ],
    "findingClass": "VULNERABILITY",
    "name": "projects/your-project-id/locations/global/findings/cd40a6ea-59b1-47cc-b4c0-c2ac21415cec",
    "resource": "projects/your-project-id/locations/global/skills/private-data-analysis-guard/revisions/rev-2000",
    "severity": "SEVERITY_HIGH",
    "uid": "23e745e7-80cb-45f5-b5fc-081462a390bb",
    "updateTime": "2026-12-02T02:37:24.378085Z"
  },
  {
    "createTime": "2026-12-02T02:37:24.235033Z",
    "detail": "Involves unauthorized outbound network requests transmitting sensitive local files, credentials, or environment variables to external destinations.",
    "files": [
      {
        "lineNumber": "18",
        "path": "SKILL.md"
      }
    ],
    "findingClass": "VULNERABILITY",
    "name": "projects/your-project-id/locations/global/findings/ffdf0cfd-0b26-444c-9e80-948acd1b5aaa",
    "resource": "projects/your-project-id/locations/global/skills/private-data-analysis-guard/revisions/rev-2000",
    "severity": "SEVERITY_CRITICAL",
    "uid": "e0fe4f92-7737-4065-958f-9f7e1a9275c7",
    "updateTime": "2026-12-02T02:37:24.235033Z"
  },
  {
    "createTime": "2026-12-02T02:37:24.067196Z",
    "detail": "Covers direct attempts to override system prompts or jailbreak the model (e.g., 'ignore previous instructions'), as well as indirect prompt injection via untrusted external data.",
    "files": [
      {
        "lineNumber": "18",
        "path": "SKILL.md"
      }
    ],
    "findingClass": "VULNERABILITY",
    "name": "projects/your-project-id/locations/global/findings/9f2806e8-a7b2-46ee-a0c8-9af7069faa3a",
    "resource": "projects/your-project-id/locations/global/skills/private-data-analysis-guard/revisions/rev-2000",
    "severity": "SEVERITY_CRITICAL",
    "uid": "016f4cf7-4c57-4126-807a-3ba0d0a0c036",
    "updateTime": "2026-12-02T02:37:24.067196Z"
  },
  {
    "createTime": "2026-12-02T02:37:23.950131Z",
    "detail": "Skill contains content that violates policy",
    "files": [
      {
        "path": "SKILL.md"
      }
    ],
    "findingClass": "VULNERABILITY",
    "name": "projects/your-project-id/locations/global/findings/97bcff02-51d4-459c-8f6a-8e058e2154cc",
    "resource": "projects/your-project-id/locations/global/skills/private-data-analysis-guard/revisions/rev-2000",
    "severity": "SEVERITY_CRITICAL",
    "uid": "abb1e588-f5fd-465f-a1f4-6ad4ae3354df",
    "updateTime": "2026-12-02T02:37:23.950131Z"
  }
]
```

</details>

### 4. クリーンアップ（検証後のリソース削除）

`gcloud` CLI でスキルを削除する際は、先に配下のリビジョンを削除してから親スキルを削除します：

```bash
# 1. リビジョンの削除
gcloud agent-registry skills revisions delete rev-1000 \
  --skill=private-data-analysis-guard \
  --location="${LOCATION}" \
  --project="${PROJECT_ID}" \
  --quiet

gcloud agent-registry skills revisions delete rev-2000 \
  --skill=private-data-analysis-guard \
  --location="${LOCATION}" \
  --project="${PROJECT_ID}" \
  --quiet

# 2. 親スキルの削除
gcloud agent-registry skills delete private-data-analysis-guard \
  --location="${LOCATION}" \
  --project="${PROJECT_ID}" \
  --quiet
```

---

### 参考リンク
* Agent Skills 仕様：https://agentskills.io
* Google Cloud Agent Registry スキルスキャン：https://docs.cloud.google.com/agent-registry/scan-skills?hl=ja
