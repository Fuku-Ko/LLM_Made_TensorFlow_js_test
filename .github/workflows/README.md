# GitHub Actions ワークフロー運用ガイド

このドキュメントでは、リポジトリ内の GitHub Actions ワークフローの仕様および運用手順を説明します。

---

## 対象ファイル

| ファイル | 役割 |
| :--- | :--- |
| [`.github/workflows/update-libs.yml`](update-libs.yml) | 定期実行／手動実行を定義するワークフロー本体 |
| [`scripts/update_libs.py`](../../scripts/update_libs.py) | npm 最新版チェック・SRI 計算・ファイル更新・実行サマリー出力を行うスクリプト（Python 標準ライブラリのみ） |

---

## 1. ワークフロー一覧

### `Auto-Update CDN Libraries` ([`update-libs.yml`](update-libs.yml))

[`index.html`](../../index.html) と [`README.md`](../../README.md) で参照している以下の外部 CDN ライブラリの更新を自動検出し、**`dev` ブランチへ直接コミット＆プッシュ**します。

| 対象ライブラリ | npm パッケージ | jsDelivr パス |
| :--- | :--- | :--- |
| TensorFlow.js | `@tensorflow/tfjs` | `dist/tf.min.js` |
| Chart.js | `chart.js` | `dist/chart.umd.js` |
| PapaParse | `papaparse` | `papaparse.min.js` |

---

## 2. 処理フロー

```mermaid
flowchart TD
    T["トリガー\n毎週月曜 9:00 JST / 手動実行"] --> C["dev ブランチをチェックアウト"]
    C --> P["scripts/update_libs.py を実行\n(npm registry で最新バージョン確認)"]
    P --> M["GitHub Actions 実行サマリー\n($GITHUB_STEP_SUMMARY) に判定表を出力"]
    M --> J{"パッチ / マイナー更新\nあり?"}
    J -- いいえ --> E["終了（変更なし）\n※メジャー更新はサマリーに記録"]
    J -- はい --> S["jsDelivr から実ファイル取得\nサイズ検証 + SHA-384 の SRI ハッシュ計算"]
    S --> U["index.html と README.md を更新\n(URL / integrity / 確認ダイアログ JA・EN)"]
    U --> D["dev ブランチに直接コミット & rebase push"]
```

### 更新される箇所

[`scripts/update_libs.py`](../../scripts/update_libs.py) は以下を一括で書き換えます。

1. **[`index.html`](../../index.html)**
   - CDN URL（`https://cdn.jsdelivr.net/npm/<pkg>@<ver>/<dist_path>`）
   - `integrity: 'sha384-...'`（jsDelivr から取得した実ファイルから算出）
   - 起動前確認ダイアログ内のライブラリ一覧 `<li>... (vX.Y.Z)</li>`（HTML 本文、`I18N.ja`、`I18N.en` の計3箇所すべて一致を検証して置換）
2. **[`README.md`](../../README.md)**
   - オフライン版セクションのダウンロードリンク

> [!NOTE]
> `index.html` の `APP_VERSION` や `README.md` の変更履歴は自動では書き換えません。`dev` → `main` のマージ時やリリース時に必要に応じて手動で更新してください。

---

## 3. 実行仕様

- **定期実行 (`schedule`)**: 毎週月曜 `00:00 UTC`（**09:00 JST**）
- **手動実行 (`workflow_dispatch`)**: GitHub の `Actions` タブからいつでも実行可能
  - 入力パラメータ `include_major`（デフォルト: `false`）
    - `false`: **パッチ／マイナー更新のみ** `dev` へ反映（メジャー更新はスキップし、実行サマリーに記録）
    - `true`: **メジャー更新も含めて** `dev` へ反映（破壊的変更がないか要確認）
- **実行サマリー (`$GITHUB_STEP_SUMMARY`)**: 更新の有無にかかわらず、毎回 GitHub Actions の実行結果画面に「現在バージョン／npm最新／判定／SRIハッシュ」の一覧表を出力
- **タイムアウト (`timeout-minutes`)**: `10` 分（外部通信ハング時の長時間滞留を防止）
- **同時実行制御 (`concurrency`)**: `group: auto-update-cdn-libs`（重複実行を防止）
- **競合防止**: プッシュ直前に `git pull --rebase origin dev` を実行
- **必要権限 (`permissions`)**: `contents: write`
- **ターゲットブランチ**: `TARGET_BRANCH: dev`（`main` には一切自動コミットしない）

---

## 4. 初回セットアップ（必須）

1. **ワークフローファイルを `main`（デフォルトブランチ）へマージする**
   - GitHub Actions の仕様上、`schedule`（定期実行）および UI 上の `workflow_dispatch`（手動実行）は、**デフォルトブランチにワークフローファイルが存在しないと有効になりません**。
   - 一度 `dev` → `main` にマージすれば、以降はワークフロー内設定（`TARGET_BRANCH: dev`）に従って **`dev` ブランチのみが直接自動更新**されます。
2. **GitHub のワークフロー書き込み権限を確認する**
   - リポジトリの `Settings` → `Actions` → `General` → `Workflow permissions` を開く
   - **「Read and write permissions」** が選択されていることを確認（PR 作成権限のチェックは不要）

---

## 5. 日常の運用手順

### ローカルで `dev` ブランチの作業を始める前
- GitHub Actions がリモート（`origin/dev`）へ直接コミットを追加している場合があるため、ローカルで開発を始める前に必ず最新状態を取り込んでください。
  ```bash
  git checkout dev
  git pull origin dev
  ```

### パッチ／マイナー更新が自動反映されたとき
- `dev` ブランチに `chore: auto-update CDN libs (...)` というコミットが自動で追加されます（詳細は GitHub の `Actions` タブの各実行サマリーで確認可能）。
- `main` へ取り込む際は、普段の開発変更とあわせて `dev` → `main` の PR を作成し、動作確認の上でマージしてください。

### メジャー更新を適用したいとき
- 破壊的変更（API 変更など）が含まれる可能性があるため、デフォルトでは自動更新対象外にしています。
- 適用したい場合は GitHub の `Actions` → `Auto-Update CDN Libraries` → **`Run workflow`** で **`include_major` にチェック** を入れて手動実行してください。

### ローカルから手動で試す場合

```bash
# チェックのみ（ファイルは変更しない）
python3 scripts/update_libs.py --dry-run

# パッチ / マイナー更新を実際に適用
python3 scripts/update_libs.py

# メジャー更新も含めて確認
python3 scripts/update_libs.py --dry-run --include-major
```

---

## 6. トラブルシューティング

| 症状 | 主な原因と対処 |
| :--- | :--- |
| Actions タブにワークフローが出ない / 定期実行されない | デフォルトブランチ（`main`）に `.github/workflows/update-libs.yml` が存在しない。`dev` → `main` へマージする。 |
| `git push` が権限エラー（403）で失敗する | `Settings` → `Actions` → `General` → `Workflow permissions` で「Read and write permissions」を有効化する。または `dev` に PR 必須のブランチ保護ルールが設定されていないか確認する。 |
| `Could not find CDN URL` / `Expected 1 URL+integrity block` / `Expected 3 occurrences` で失敗する | `index.html` 内の CDN URL 形式、`integrity` 行、または確認ダイアログの `<li>... (vX.Y.Z)</li>`（HTML・JA・EN の3箇所）の書式が変更された可能性。`scripts/update_libs.py` のパターンと合わせる。 |
| `cron` の時刻通りに動かない | GitHub Actions の `schedule` は混雑状況により数分〜数十分遅延することがある（仕様）。 |
