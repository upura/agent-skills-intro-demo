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
    └── build_zips.sh                           # Agent Registry 登録用 ZIP を生成するスクリプト
```

> ※ セキュリティスキャン検証用の「リスク混入版サンプル」は安全のため `.gitignore` で除外し、公開リポジトリには含めていません。

---

## デモ①：Antigravity で「生出力 vs スキルあり」を比較する（1 ブランチ手順）

### 共通プロンプト
> `data.csv` を分析して、注意点と分析方針を出して

### 1. Before（スキルなし・生の出力）
`.agents` フォルダを一時的に退避してから、新しいチャットで共通プロンプトを実行します：
```bash
mv .agents .agents.bak
```
* 一般的なアドバイスやコード例に留まり、`cancel_email_sent` のデータリークや `customer_id` の重複を見落としやすいことを確認します。

### 2. After（スキルあり・Antigravity）
`.agents` フォルダを元に戻し、新しいチャットで**まったく同じプロンプト**を実行します：
```bash
mv .agents.bak .agents
```
* Antigravity が自律的に `data-analysis-guard` を選択・読み込みし、`scripts/check_data.py` を実行したうえで、実測値に基づいた定型レポートを出力することを確認します：
  * **リーク疑い（HIGH）**：`cancel_email_sent`（目的変数 `churned` と相関係数 **0.9377**）
  * **同一 ID 重複**：`customer_id`（300 行中 125 ユニーク → グループ分割推奨）
  * **時系列列**：`event_date`（`2026-01-01` 〜 `2026-06-30` → 時系列分割の検討）
  * **クラス不均衡**：`churned` 陽性率 **8.0%**
  * **品質問題**：`last_login_days` 欠損 **16.0%** ＋ 完全重複行 **5 件**

---

## デモ②：Google Cloud Agent Registry でスキルをスキャンする

### 1. アップロード用 ZIP の作成
Agent Registry は **ZIP のルート直下に `SKILL.md`** を配置する必要があります。同梱スクリプトで生成できます：
```bash
bash scan-demo/build_zips.sh
```
`scan-demo/dist/safe-skill.zip` が生成されます（ローカルに `scan-demo/risky-skill-sample/` がある場合は `risky-skill.zip` も同時に生成されます）。

### 2. Agent Registry への登録とスキャン結果の確認
```bash
export PROJECT_ID="YOUR_PROJECT_ID"
export LOCATION="global" # 利用するロケーションに合わせて変更

# 安全版スキルを登録（アップロード時に自動セキュリティスキャンが開始）
gcloud agent-registry skills create data-analysis-guard \
  --location="${LOCATION}" \
  --payload="scan-demo/dist/safe-skill.zip" \
  --project="${PROJECT_ID}"

# リビジョン一覧・スキャン状態の確認
gcloud agent-registry skills revisions list \
  --skill=data-analysis-guard \
  --location="${LOCATION}" \
  --project="${PROJECT_ID}"

# セキュリティ Findings の確認
gcloud agent-registry findings list \
  --location="${LOCATION}" \
  --project="${PROJECT_ID}"
```

### 参考リンク
* Agent Skills 仕様：https://agentskills.io
* Google Cloud Agent Registry スキルスキャン：https://docs.cloud.google.com/agent-registry/scan-skills?hl=ja
