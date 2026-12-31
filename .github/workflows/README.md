# GitHub Actions ワークフロー運用ガイド

このドキュメントでは、リポジトリ内の GitHub Actions ワークフローの仕様および運用手順を説明します。

本リポジトリは **`main` ブランチを最小構成（アプリ本体・最小限の README・ライセンス・ワークフロー定義のみ）に保ち、開発用スクリプトや運用ガイドは `dev` ブランチのみで管理する構成** を採用しています。

---

## ブランチ別ファイル管理方針

| ファイル / ディレクトリ | `main`（公開トップ） | `dev`（開発・管理） | 備考 |
| :--- | :---: | :---: | :--- |
| [`index.html`](../../index.html) | あり | あり | アプリ本体（GitHub Pages 配信対象） |
| [`README.md`](../../README.md) | あり | あり | 公開用ドキュメント（詳細は `dev` 参照と案内） |
| [`LICENSE`](../../LICENSE) | あり | あり | MIT ライセンス |
| [`.github/workflows/update-libs.yml`](update-libs.yml) | あり | あり | 定期実行 (`schedule`) を有効にするため `main` に必須 |
| [`.github/workflows/publish-main.yml`](publish-main.yml) | あり | あり | UI 上の手動実行 (`workflow_dispatch`) のため `main` に必須 |
| [`scripts/update_libs.py`](../../scripts/update_libs.py) | **省略** | あり | Actions 実行時は `dev` ブランチをチェックアウトして使用 |
| [`.github/workflows/README.md`](README.md) | **省略** | あり | 本ドキュメント（`dev` 側のみで管理） |
| `.gitignore` / その他作業用ファイル | **省略** | あり | 開発・作業用ファイルのため `main` には含めない |

> [!IMPORTANT]
> **`dev` → `main` への通常の Pull Request（ブランチ丸ごとのマージ）は行わないでください。**
> ブランチごとマージすると、`scripts/` や本ガイドなどの開発用ファイルがすべて `main` に取り込まれてしまいます。`main` への反映は必ず後述の **「`Publish App to main`（方法A）」** を使用してください。

---

## 対象ファイル

| ファイル | 役割 |
| :--- | :--- |
| [`.github/workflows/update-libs.yml`](update-libs.yml) | 外部 CDN ライブラリの定期更新／手動更新を行うワークフロー |
| [`.github/workflows/publish-main.yml`](publish-main.yml) | `dev` ブランチから公開対象ファイル（`index.html`, `README.md`, `LICENSE`）のみを `main` へ反映するワークフロー |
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

### `Publish App to main` ([`publish-main.yml`](publish-main.yml))

`dev` ブランチで開発・更新したファイルのうち、**公開に必要な3ファイル（[`index.html`](../../index.html)・[`README.md`](../../README.md)・[`LICENSE`](../../LICENSE)）だけを抜き出して `main` ブランチへ反映**する手動ワークフローです。

```mermaid
flowchart TD
    T["トリガー\nActions タブの Run workflow ボタン"] --> C["main ブランチをチェックアウト\norigin/dev を fetch"]
    C --> D["公開対象3ファイルの差分を確認\n(index.html / README.md / LICENSE)"]
    D --> J{"差分あり &<br/>dry_run=false?"}
    J -- いいえ --> S["コミットせず終了\n(サマリーに判定表を出力)"]
    J -- はい --> O["origin/dev から上記3ファイルのみ取得\n(git checkout origin/dev -- ...)"]
    O --> P["main ブランチへコミット & rebase push"]
    P --> W["ワークフロー定義 (.yml) の差分チェック\n(差分があればサマリーに警告を表示)"]
```

#### 実行仕様

- **トリガー (`workflow_dispatch`)**: GitHub の `Actions` タブから手動実行（自動実行はしない）
  - 入力パラメータ `commit_message`（任意）: 空欄の場合は `chore: publish updates from dev (<dev短縮SHA>)` を自動設定
  - 入力パラメータ `dry_run`（デフォルト: `false`）: `true` にすると `main` へのコミット・プッシュは行わず、どのファイルに差分があるかだけを実行サマリーで確認可能
- **対象ファイル（固定）**: `index.html`, `README.md`, `LICENSE` のみ（`scripts/` や `.github/workflows/README.md` 等は `main` へ持ち込まない）
- **実行サマリー (`$GITHUB_STEP_SUMMARY`)**: 反映元 `dev` のコミットハッシュ、実行前後の `main` コミットハッシュ、各ファイルの判定表を出力
- **ワークフロー定義の差分警告**: GitHub Actions のセキュリティ仕様上、通常の `GITHUB_TOKEN` では `.github/workflows/*.yml` 自体を書き換えるプッシュができないため、`update-libs.yml` または `publish-main.yml` に `dev` と `main` 間で差分がある場合はサマリーに警告（Warning）を出します
- **必要権限 (`permissions`)**: `contents: write`
- **同時実行制御 (`concurrency`)**: `group: publish-to-main`（重複実行を防止）

---

## 4. 初回セットアップ（必須）

1. **公開ファイルとワークフロー定義ファイルだけを `main` へ初回反映する**
   - GitHub Actions の仕様上、`schedule`（定期実行）および UI 上の `workflow_dispatch`（手動実行）は、**デフォルトブランチ（`main`）にワークフロー定義ファイルが存在しないと有効になりません**。
   - また、**GitHub Actions 自身からは `.github/workflows/*.yml` を作成・更新できない**ため、初回のみローカルから「必要なファイルだけ」を `main` へ取り込みます（`git merge dev` は使わないでください）。

   ```bash
   # dev の最新変更をプッシュ済みであることを確認した上で実行
   git checkout main
   git pull origin main

   # 公開対象3ファイル + ワークフロー定義2ファイルだけを取り込む
   git checkout origin/dev -- \
     index.html \
     README.md \
     LICENSE \
     .github/workflows/update-libs.yml \
     .github/workflows/publish-main.yml

   git commit -m "chore: configure minimal main branch and GitHub Actions workflows"
   git push origin main

   # 作業ブランチを dev に戻す
   git checkout dev
   ```

2. **GitHub のワークフロー書き込み権限を確認する**
   - リポジトリの `Settings` → `Actions` → `General` → `Workflow permissions` を開く
   - **「Read and write permissions」** が選択されていることを確認（`update-libs.yml` と `publish-main.yml` の両方で `dev` / `main` への自動プッシュに使用します。PR 作成権限のチェックは不要）

---

## 5. 日常の運用手順

### ローカルで `dev` ブランチの作業を始める前
- GitHub Actions がリモート（`origin/dev`）へ直接コミットを追加している場合があるため、ローカルで開発を始める前に必ず最新状態を取り込んでください。
  ```bash
  git checkout dev
  git pull origin dev
  ```

### パッチ／マイナー更新が自動反映されたとき
- 毎週月曜 09:00 JST に `Auto-Update CDN Libraries` が実行され、更新があれば `dev` ブランチに `chore: auto-update CDN libs (...)` というコミットが自動で追加されます（詳細は GitHub の `Actions` タブの各実行サマリーで確認可能）。
- 内容を公開する準備ができたら、下の **「`dev` の更新を `main`（公開環境）へ反映するとき」** の手順でボタン1つで `main` に反映します。

### `dev` の更新を `main`（公開環境）へ反映するとき（方法A）
1. 公開したい変更がすべて `origin/dev` にプッシュされていることを確認します（アプリを変更した場合は `index.html` の `APP_VERSION` や `README.md` の変更履歴の更新も `dev` 側で済ませておきます）。
2. GitHub リポジトリの **`Actions`** タブを開き、左メニューから **`Publish App to main`** を選択します。
3. 右側の **`Run workflow`** ボタンをクリックします（`Use workflow from` は **`Branch: main`** のままにします）。
4. 必要に応じてパラメータを入力し、緑色の **`Run workflow`** を実行します：
   - まずは差分だけ確認したい場合：`dry_run` にチェックを入れて実行し、実行サマリー（Summary）を確認します。
   - 実際に公開反映する場合：`dry_run` はオフのまま実行します（`commit_message` は空欄でも自動生成されます）。
5. 完了後、実行結果の Summary に「`main` ブランチへ反映しました」と表示されれば完了です（GitHub Pages も自動で更新されます）。

> [!TIP]
> **`.github/workflows/update-libs.yml` や `publish-main.yml` 自体を `dev` で編集した場合の注意**
> ワークフロー定義（`.github/workflows/*.yml`）の変更は `Publish App to main` からは `main` へコピーできません（実行時サマリーに Warning が表示されます）。ワークフロー本体を改修したときだけ、ローカルで以下を実行して `.yml` ファイルを `main` へ同期してください。
> ```bash
> git checkout main
> git pull origin main
> git checkout origin/dev -- .github/workflows/update-libs.yml .github/workflows/publish-main.yml
> git commit -m "ci: sync workflow definitions from dev"
> git push origin main
> git checkout dev
> ```

### メジャー更新を適用したいとき
- 破壊的変更（API 変更など）が含まれる可能性があるため、デフォルトでは自動更新対象外にしています。
- 適用したい場合は GitHub の `Actions` → `Auto-Update CDN Libraries` → **`Run workflow`**（`Branch: main` のまま）で **`include_major` にチェック** を入れて手動実行してください。`dev` ブランチに反映された後、動作確認をしてから **`Publish App to main`** で公開します。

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
| Actions タブにワークフローが出ない / 定期実行されない | デフォルトブランチ（`main`）に `.github/workflows/*.yml` が存在しない。「4. 初回セットアップ」の手順で必要な `.yml` ファイルのみを `main` へ取り込む。 |
| `git push` が権限エラー（403）で失敗する | `Settings` → `Actions` → `General` → `Workflow permissions` で「Read and write permissions」を有効化する。または `dev` / `main` に PR 必須のブランチ保護ルールが設定されていないか確認する。 |
| `Publish App to main` のサマリーにワークフロー差分の Warning が出る | `dev` 側で `.github/workflows/*.yml` を変更したが `main` へ未反映の状態。GitHub Actions 自身はワークフローファイルをプッシュできないため、上記「`.github/workflows/...` を `dev` で編集した場合の注意」の手順でローカルから反映する。 |
| 誤って `dev` の不要ファイルまで `main` にマージしてしまった | `git merge` で `dev` を丸ごと取り込むと `scripts/` 等も入る。`main` 上で不要ファイルを `git rm` してコミットし、以降は必ず `Publish App to main` を使う。 |
| `Could not find CDN URL` / `Expected 1 URL+integrity block` / `Expected 3 occurrences` で失敗する | `index.html` 内の CDN URL 形式、`integrity` 行、または確認ダイアログの `<li>... (vX.Y.Z)</li>`（HTML・JA・EN の3箇所）の書式が変更された可能性。`scripts/update_libs.py` のパターンと合わせる。 |
| `cron` の時刻通りに動かない | GitHub Actions の `schedule` は混雑状況により数分〜数十分遅延することがある（仕様）。 |
