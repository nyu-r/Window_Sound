# Window Sound Panner

Windows のデスクトップアプリが出している音を、ウィンドウ位置に合わせて左右へ振り分けるツールです。

## 主な機能

- アプリごとの音声セッション単位で左右の音量バランスを調整します。
- 複数モニタ環境では仮想デスクトップ全体を使ってパン範囲を広げます。
- ウィンドウ位置に自動追従します。
- GUI からアプリごとに挙動を調整できます。
- 設定は `app_settings.json` に保存されます。

## GUI の項目

- `ウィンドウ位置に自動追従`
  - オンのときはウィンドウ位置に応じて自動でパンします。
  - オフのときは `手動パン` を使います。
- `位置補正`
  - 自動判定されたパン値にオフセットを加えます。
- `効きの強さ`
  - 左右へどれだけ強く振るかを調整します。
- `手動パン`
  - 自動追従をオフにしたときだけ使います。
- `変化カーブ`
  - `自然`: 音量感のバランスがよく、基本はこちら推奨です。
  - `直線`: 左右へ素直に変化します。
  - `なめらか`: 中央付近の変化をやわらかくします。

## 必要環境

- Windows 10 以降
- ステレオ出力に対応した再生デバイス
- Python 3.10 以降

## `uv` でのセットアップ

```powershell
uv venv
.venv\Scripts\Activate.ps1
uv sync
```

Python のバージョンを指定したい場合は、たとえば次のようにします。

```powershell
uv venv --python 3.14
```

## 起動方法

```powershell
uv run .\window_sound.py
```

## 実行ファイルの作成

`build_exe.bat` は `PyInstaller` を `onedir` モードで使います。
`onefile` よりも起動時の展開負荷が少なく、軽めに動かしやすい構成です。

```powershell
.\build_exe.bat
```

生成された実行ファイルは次の場所に出力されます。

```text
dist\WindowSound\WindowSound.exe
```

## C# 版

場所:

```text
csharp\WindowSoundCs
```

ビルド:

```powershell
.\csharp\build_csharp_single_file.bat
```

確認済み:

- `dotnet build -c Release`
- `dotnet publish -c Release -r win-x64 --self-contained false`

出力先:

```text
csharp\WindowSoundCs\bin\Release\net10.0-windows\win-x64\publish\WindowSoundCs.exe
```

補足:

- `build_csharp_single_file.bat` は、今は `WindowSoundCs.exe` と同梱ファイルの通常 publish を優先します。
- これは圧縮された単一ファイル exe より、Smart App Control で疑われにくい傾向があります。
- どうしても真の単一ファイルが必要な場合は `.\csharp\build_csharp_true_single_file.bat` を使ってください。

## Rust 版

場所:

```text
rust\window_sound_rust
```

ビルド:

```powershell
.\rust\build_rust_release.bat
```

確認済み:

- `cargo check`

補足:

- 現在の環境では、Cargo の build script 実行時にローカルのアプリ制御ポリシーで Rust の release ビルドが止まります。
- Rust 版は GUI と設定の土台までは整っていますが、Windows の音声セッション制御バックエンドはまだ Python / C# 版と同等まで移植しきれていません。

## 補足

- 表示ウィンドウが見つからないアプリは中央扱いになります。
- 3 チャンネル以上の音声セッションは、先頭 2 チャンネルを左右として扱い、それ以外は平均値を使います。
- GUI のチェックボックスで、終了時に元のバランスへ戻せます。
