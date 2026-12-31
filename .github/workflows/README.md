# GitHub Actions ワークフロー運用ガイド

このドキュメントでは、リポジトリ内の GitHub Actions ワークフローの仕様および運用手順を説明します。

---

## 対象ファイル

| ファイル | 役割 |
| :--- | :--- |
| `.github/workflows/update-libs.yml` | 定期実行／手動実行を定義するワークフロー本体 |
| `scripts/update_libs.py` | npm 最新版チェック・SRI 計算・ファイル更新を行うスクリプト（Python 標準ライブラリのみ） |

---

## 1. ワークフロー一覧

### `Auto-Update CDN Libraries` (`.github/workflows/update-libs.yml`)

`index.html` と `README.md` で参照している以下の外部 CDN ライブラリの更新を自動検出し、`dev` ブランチ宛の PR を作成／更新します。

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
    P --> J{"パッチ / マイナー更新\nあり?"}
    J -- いいえ --> E["終了（変更なし）\n※メジャー更新はログのみ出力"]
    J -- はい --> S["jsDelivr から実ファイル取得\nSHA-384 の SRI ハッシュ計算"]
    S --> U["index.html と README.md を更新\n(URL / integrity / 確認ダイアログ JA・EN)"]
    U --> B["chore/auto-update-libs にコミット & push"]
    B --> PR{"dev 宛のオープン PR\nあり?"}
    PR -- あり --> ED["既存 PR のタイトル・本文を更新"]
    PR -- なし --> CR["dev 宛の PR を新規作成"]
```

### 更新される箇所

`scripts/update_libs.py` は以下を一括で書き換えます。

1. **`index.html`**
   - CDN URL（`https://cdn.jsdelivr.net/npm/<pkg>@<ver>/<dist_path>`）
   - `integrity: 'sha384-...'`（jsDelivr から取得した実ファイルから算出）
   - 起動前確認ダイアログ内のライブラリ一覧 `<li>... (vX.Y.Z)</li>`（HTML 本文、`I18N.ja`、`I18N.en` の3箇所）
2. **`README.md`**
   - オフライン版セクションのダウンロードリンク

> [!NOTE]
> `index.html` の `APP_VERSION` や `README.md` の変更履歴は自動では書き換えません。PR マージ時やリリース時に必要に応じて手動で更新してください。

---

## 3. 実行仕様

- **定期実行 (`schedule`)**: 毎週月曜 `00:00 UTC`（**09:00 JST**）
- **手動実行 (`workflow_dispatch`)**: GitHub の `Actions` タブからいつでも実行可能
  - 入力パラメータ `include_major`（デフォルト: `false`）
    - `false`: **パッチ／マイナー更新のみ** PR 化（メジャー更新はスキップし、次回更新PRがあれば本文に参考記載）
    - `true`: **メジャー更新も含めて** PR 化（破壊的変更がないか要確認）
- **同時実行制御 (`concurrency`)**: `group: auto-update-cdn-libs`（重複実行を防止）
- **必要権限 (`permissions`)**: `contents: write`、`pull-requests: write`
- **ターゲットブランチ**: `BASE_BRANCH: dev`（`main` には一切自動コミットしない）
- **作業用 PR ブランチ**: `chore/auto-update-libs`（毎回 `dev` 起点で強制更新）

---

## 4. 初回セットアップ（必須）

1. **ワークフローファイルを `main`（デフォルトブランチ）へマージする**
   - GitHub Actions の仕様上、`schedule`（定期実行）および UI 上の `workflow_dispatch`（手動実行）は、**デフォルトブランチにワークフローファイルが存在しないと有効になりません**。
   - 一度 `dev` → `main` にマージすれば、以降はワークフロー内設定（`BASE_BRANCH: dev`）に従って `dev` ブランチのみが更新対象になります。
2. **GitHub の PR 作成権限を有効化する**
   - リポジトリの `Settings` → `Actions` → `General` → `Workflow permissions` を開く
   - **「Read and write permissions」** を選択
   - **「Allow GitHub Actions to create and approve pull requests」** にチェックを入れて保存

---

## 5. 日常の運用手順

### パッチ／マイナー更新 PR が届いたとき
1. PR の差分を確認（URL・SRI ハッシュ・確認画面のバージョン表記）。
2. 必要であれば [index.html](../../index.html) をブラウザで開き、オンライン版の起動・学習・グラフ描画が正常に動くか軽く確認。
3. 問題なければ `dev` へマージ。
4. （任意）リリース時に `APP_VERSION` / `README.md` 履歴を更新し、`dev` → `main` へ PR・マージ。

### メジャー更新を確認したいとき
- 破壊的変更（API 変更など）が含まれる可能性があるため、デフォルトでは自動 PR 対象外にしています。
- 試したい場合は GitHub の `Actions` → `Auto-Update CDN Libraries` → **`Run workflow`** で **`include_major` にチェック** を入れて手動実行し、作成された PR 上で動作確認してください。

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
| `gh pr create` が権限エラーで失敗する | `Settings` → `Actions` → `General` → `Workflow permissions` で PR 作成権限を有効化する。 |
| `Could not find CDN URL` / `Expected 1 URL+integrity block` で失敗する | `index.html` 内の CDN URL 形式や `integrity` 行のインデント／書式が変更された可能性。`scripts/update_libs.py` の正規表現と合わせる。 |
| `cron` の時刻通りに動かない | GitHub Actions の `schedule` は混雑状況により数分〜数十分遅延することがある（仕様）。 |
