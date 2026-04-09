"""Persistence for per-app settings."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .models import AppConfig


class ConfigStore:
    """アプリごとの GUI 設定を読み書きするストア。"""

    def __init__(self, path: Path) -> None:
        """設定ファイルの保存先を受け取り、初期設定を読み込む。"""
        self.path = path
        self._data: dict[str, AppConfig] = {}
        self.load()

    def load(self) -> None:
        """JSON ファイルから設定を読み込み、メモリ上へ復元する。"""
        if not self.path.exists():
            self._data = {}
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            self._data = {}
            return

        result: dict[str, AppConfig] = {}
        for name, values in raw.items():
            if not isinstance(values, dict):
                continue
            result[name] = AppConfig(
                auto_pan=bool(values.get("auto_pan", True)),
                bias=float(values.get("bias", 0.0)),
                strength=float(values.get("strength", 1.0)),
                manual_pan=float(values.get("manual_pan", 0.0)),
                curve=str(values.get("curve", "equal_power")),
            )
        self._data = result

    def save(self) -> None:
        """現在の設定内容を JSON ファイルへ保存する。"""
        payload = {name: asdict(config) for name, config in sorted(self._data.items())}
        self.path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get(self, process_name: str) -> AppConfig:
        """指定アプリの設定を返し、未登録なら既定値で作成する。"""
        if process_name not in self._data:
            self._data[process_name] = AppConfig()
        return self._data[process_name]

    def items(self):
        """保持中の設定一覧を返す。"""
        return self._data.items()
