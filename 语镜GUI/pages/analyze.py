# -*- coding: utf-8 -*-
"""分析页 - 导出进度 + LLM 分析日志"""

import json
from datetime import datetime
from pathlib import Path

from PyQt5.QtCore import QTimer, pyqtSignal
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit, QProgressBar

from ..theme import (
    C_ACCENT,
    C_DANGER,
    C_SUBTEXT,
    C_SUCCESS,
    C_TEXT,
    btn_ghost_style,
    hex_rgba,
    make_card,
    make_divider,
    make_label,
    progress_style,
    textedit_style,
)
from ..threads import AnalyzeThread, ExportThread


class AnalyzePage(QWidget):
    finished = pyqtSignal(dict, str, str)
    back_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._export_thread = None
        self._analyze_thread = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 32, 36, 32)
        layout.setSpacing(18)

        top = QHBoxLayout()
        self.title_lbl = make_label("分析进行中", 28, True)
        top.addWidget(self.title_lbl)
        top.addStretch()
        self.back_btn = QPushButton("返回上一步")
        self.back_btn.setFixedHeight(40)
        self.back_btn.setStyleSheet(btn_ghost_style(radius=14))
        self.back_btn.clicked.connect(self.back_requested.emit)
        self.back_btn.setVisible(False)
        top.addWidget(self.back_btn)
        layout.addLayout(top)
        layout.addWidget(make_divider())

        progress_card, progress_layout = make_card(
            "执行状态",
            "这一步会先准备聊天样本，再调用模型生成人设文本。",
            padding=(24, 22, 24, 24),
            variant="hero",
        )
        self.stage_lbl = make_label("等待开始", 18, True, C_TEXT)
        progress_layout.addWidget(self.stage_lbl)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(16)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet(progress_style())
        progress_layout.addWidget(self.progress)
        layout.addWidget(progress_card)

        log_card, log_layout = make_card("实时日志", padding=(24, 22, 24, 24))
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setStyleSheet(textedit_style(mono=True))
        self.log_box.setStyleSheet(
            self.log_box.styleSheet() + f"QTextEdit {{ font-size: 12px; color: {C_SUBTEXT}; }}"
        )
        log_layout.addWidget(self.log_box)
        layout.addWidget(log_card, 1)

    def start(self, qq, is_group: bool, target_name: str, group_name: str = None):
        self.qq = qq
        self.is_group = is_group
        self.target_name = target_name
        self.group_name = group_name or target_name
        self.log_box.clear()
        self.back_btn.setVisible(False)
        self.progress.setRange(0, 0)
        self.stage_lbl.setStyleSheet(f"color: {C_TEXT}; font-size: 18px; font-weight: 700;")

        if is_group:
            script_dir = Path(__file__).parent.parent.parent
            export_dirs = [script_dir, Path.home() / ".qq-chat-exporter" / "exports"]
            jsons = []
            for export_dir in export_dirs:
                if export_dir.exists():
                    jsons.extend(export_dir.glob("group_*.json"))
            jsons = sorted(jsons, key=lambda p: p.stat().st_mtime, reverse=True)
            found = None
            for json_path in jsons:
                try:
                    with open(json_path, encoding="utf-8") as f:
                        data = json.load(f)
                    if data.get("chatInfo", {}).get("name") == group_name:
                        found = str(json_path)
                        break
                except Exception:
                    continue
            if found:
                self._log(f"使用现有聊天记录：{found}")
                self._start_analyze(found)
            else:
                self._start_export(group_name)
        else:
            self._start_export(target_name)

    def _log(self, msg: str):
        now = datetime.now().strftime("%H:%M:%S")
        self.log_box.append(f"[{now}]  {msg}")

    def _start_export(self, name: str):
        self.stage_lbl.setText("正在导出聊天记录…")
        self._export_thread = ExportThread(self.qq, self.is_group, name)
        self._export_thread.log.connect(self._log)
        self._export_thread.done.connect(self._start_analyze)
        self._export_thread.error.connect(self._on_error)
        self._export_thread.start()

    def _start_analyze(self, json_path: str):
        self.json_path = json_path
        self.stage_lbl.setText("正在生成画像…")
        self._analyze_thread = AnalyzeThread(json_path, self.target_name)
        self._analyze_thread.log.connect(self._log)
        self._analyze_thread.stats_ready.connect(self._on_stats)
        self._analyze_thread.done.connect(self._on_done)
        self._analyze_thread.error.connect(self._on_error)
        self._analyze_thread.start()

    def _on_stats(self, stats: dict):
        self.stats = stats
        self._log("统计分析完成，正在进入画像生成阶段。")
        self.stage_lbl.setText("正在用模型整理人设文本…")

    def _on_done(self, persona: str, saved_path: str):
        self.progress.setRange(0, 1)
        self.progress.setValue(1)
        self.stage_lbl.setText("分析完成")
        self.stage_lbl.setStyleSheet(f"color: {C_SUCCESS}; font-size: 18px; font-weight: 700;")
        QTimer.singleShot(600, lambda: self.finished.emit(self.stats, persona, saved_path))

    def _on_error(self, msg: str):
        self.stage_lbl.setText("执行失败")
        self.stage_lbl.setStyleSheet(f"color: {C_DANGER}; font-size: 18px; font-weight: 700;")
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self._log(f"错误：{msg}")
        self.back_btn.setVisible(True)
