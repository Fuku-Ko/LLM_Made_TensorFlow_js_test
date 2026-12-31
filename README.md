# LLM_Made_TensorFlow_js_test お手軽機械学習
TensorFlow.jsをAI生成コードで試してみたもの

# 使い方 (How to Use)

## Online Version (English)

Click the link below to try it out (this launches the main branch).

https://fuku-ko.github.io/LLM_Made_TensorFlow_js_test/

This project is released under the **MIT License**.

## オンライン版

以下のリンクをクリックして試してみてください(mainブランチのものが起動します)。

https://fuku-ko.github.io/LLM_Made_TensorFlow_js_test/

## オフライン版（ローカル版：本命）

シンプルに作っているため、ネットワークから切り離して内部で使うのがより良い使い方です。

以下の構成を想定します。

```
my-ml-app/
├── index.html               (メインプログラム)
│
└── js/                      (ライブラリ用フォルダ)
    ├── tf.min.js            (TensorFlow.js)
    ├── chart.umd.js         (Chart.js)
    └── papaparse.min.js     (PapaParse)
```

index.htmlをダウンロード、またはコードをコピーして、PCの分かる場所に保存してください。

保存した場所とおなじところ（ディレクトリ）に js という名前のフォルダを作成してください。

jsの中に、以下の3つのファイルを作成してください。

以下のリンクから右クリックし、「名前を付けて保存」等で、それぞれのファイルを js フォルダの中に保存してください。


   tf.min.js:
   https://cdn.jsdelivr.net/npm/@tensorflow/tfjs@4.22.0/dist/tf.min.js


   chart.umd.js:
   https://cdn.jsdelivr.net/npm/chart.js@4.6.4/dist/chart.umd.js


   papaparse.min.js:
   https://cdn.jsdelivr.net/npm/papaparse@5.7.2/papaparse.min.js



index.htmlをダブルクリックで開くと、オフライン版を選択できるようになっているはずです。

# 考え方

## アプリの目的

機械学習やディープラーニングの基礎的な部分を最も手軽に体感できること。

## 作成の目的

TensorFlow.jsがどんなものなのか試してみること。

## できること

■　機械学習の一連の流れ（学習・推論・運用）をすぐに体感できる。

■　単純な予測モデルとしてのニューラルネットワーク（NN）の動作を手軽に体感できる。

■　それなりの精度を実現できる。

## 意図していないこと

◆　EDA（探索的データ解析）をすること。

◆　最高性能を目指すこと。

## アプリケーションとしての作り方

「誰でもすぐ使える」を最重要事項に置いています。

そのため、効率やモデル性能をある程度犠牲にしても良いということが、このアプリ作成の前提になっています。

## 開発言語

JavaScript (HTML+JavaScript+CSS)にて作成されています。

ブラウザで動作するという特長があり、「とりあえず動かしてみる」ことにおいては非常に優れており、

アプリのフロント（表層）開発言語として人気です。

## モデル

ニューラルネットワーク（NN）によっています。ライブラリとしてTensorFlow.jsを用いています。

## 学習

(train, val) と test についてはホールドアウト検証の形をとっています。

test データの設定をユーザーの判断に委ねられるようにするためです。

train と val については一般的なk分割交差検証(アンサンブル学習)を実装しています。

## リポジトリ構成

```text
.
├── index.html                        # メインアプリケーション（単一HTML）
├── README.md                         # 本ドキュメント
├── LICENSE                           # MITライセンス
├── .gitignore                        # Git追跡除外設定（OS・Pythonキャッシュ等）
├── scripts/
│   └── update_libs.py                # CDNライブラリ自動更新・SRI計算スクリプト
└── .github/
    └── workflows/
        ├── update-libs.yml           # 定期更新用 GitHub Actions ワークフロー
        └── README.md                 # GitHub Actions ワークフロー運用ガイド
```

- **ブランチ運用**:
  - `main`: 公開用ブランチ（GitHub Pages 配信元・安定版）
  - `dev`: 開発・外部CDNライブラリ定期自動更新用ブランチ
- 自動更新の仕様・運用手順は [.github/workflows/README.md](.github/workflows/README.md) を参照してください。

## 主要な機能追加・修正の履歴

（メモ：バージョン名は履歴のほかindex.htmlのヘッダーのみに付している）

* 2026/8/12 目的変数の標準化、欠損値の処理、損失関数(LOSS)の保存機能を追加しました。
* 2026/9/4 補完時のリークを防ぐ措置、誤差の表示、乱数シードの表示、UIシンプル化、説明の充実化を実施しました。
* 2026/9/14 CSV読み込みの選択肢追加、自動最適化機能の追加を実施しました。
* 2026/9/15 補完部分を修正し、Version 1.0.0 としました！
* 2026/12/12 Trainデータに関するバグをはじめ、Gemini 4 シリーズによる全面修正を実施し、Version 1.1.0 としました。
* 2026/12/18 サンプルCSVダウンロード機能追加、単一設定実行モードへのUI再編・共通設定分離、各種数値・状態整合性修正を実施し、Version 1.2.0 としました。
* 2026/12/22 操作UI・グラフ・理論解説全体の日英ライブ切り替え（多言語対応）機能を追加し、Version 2.0.0 としました。
* 2026/12/22 オンライン版の外部CDN読込にSRI（integrity属性）と事前確認ステップを追加し、Version 2.1.0 としました。
* 2026/12/22 オンライン版の事前確認画面に読み込むライブラリ名・バージョンを明記し、ボタン文言を修正して Version 2.1.1 としました。
* 2026/12/31 ヘッダー上部ボタンを緑色の「お手軽モード」（デフォルト設定で単一設定実行）に変更し、設定Boxを「単一設定実行モード」「自動最適化モード」「共通設定」の順に再編（自動最適化・共通設定を折りたたみ収納）、初期化ボタンをUI最下部へ移動、Chart.js を 4.6.4 へ更新して Version 2.2.0 としました。
* 2026/12/31 GitHub Actions による外部CDNライブラリ（TensorFlow.js / Chart.js / PapaParse）の `dev` ブランチ定期自動更新・SRI自動計算ワークフローおよび運用ガイドを追加しました。

