# -*- coding: utf-8 -*-
"""选择页 - 好友/群列表选择 + 群成员选择"""

import json
from collections import Counter
from pathlib import Path

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QGroupBox,
    QRadioButton,
    QMessageBox,
)

from ..theme import (
    C_ACCENT,
    C_CARD,
    C_SUBTEXT,
    C_TEXT,
    C_WARN,
    btn_ghost_style,
    btn_style,
    hex_rgba,
    list_style,
    make_card,
    make_divider,
    make_label,
    radio_style,
)
from ..threads import ExportThread


class SelectPage(QWidget):
    target_selected = pyqtSignal(bool, str, str)
    go_home = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.friends = []
        self.groups = []
        self.qq = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 32, 36, 32)
        layout.setSpacing(18)

        top = QHBoxLayout()
        top.addWidget(make_label("选择分析目标", 28, True))
        top.addStretch()
        back_btn = QPushButton("返回首页")
        back_btn.setFixedHeight(40)
        back_btn.setStyleSheet(btn_ghost_style(radius=14))
        back_btn.clicked.connect(self.go_home.emit)
        top.addWidget(back_btn)
        layout.addLayout(top)

        sub = QLabel("你可以分析好友的一对一聊天风格，也可以从群聊里选定一个成员做人物画像。")
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color: {C_SUBTEXT}; font-size: 13px; line-height: 1.8;")
        layout.addWidget(sub)
        layout.addWidget(make_divider())

        type_card, type_layout = make_card("分析类型", padding=(24, 22, 24, 22))
        type_row = QHBoxLayout()
        type_row.setSpacing(18)
        self.rb_friend = QRadioButton("私聊好友")
        self.rb_group = QRadioButton("群聊成员")
        self.rb_friend.setChecked(True)
        self.rb_friend.setStyleSheet(radio_style())
        self.rb_group.setStyleSheet(radio_style())
        type_row.addWidget(self.rb_friend)
        type_row.addWidget(self.rb_group)
        type_row.addStretch()
        type_layout.addLayout(type_row)
        layout.addWidget(type_card)

        self.rb_friend.toggled.connect(self._refresh_list)
        self.rb_group.toggled.connect(self._refresh_list)

        content_row = QHBoxLayout()
        content_row.setSpacing(18)

        list_card, list_layout = make_card(
            "会话列表",
            "双击可直接确认；切到群聊后，右侧会显示可供选择的群成员。",
            padding=(24, 22, 24, 24),
        )
        self.list_widget = QListWidget()
        self.list_widget.setMinimumHeight(360)
        self.list_widget.setStyleSheet(list_style(item_height=54, selected=C_ACCENT))
        self.list_widget.itemDoubleClicked.connect(self._on_confirm)
        self.list_widget.itemSelectionChanged.connect(self._on_list_sel_change)
        list_layout.addWidget(self.list_widget)
        content_row.addWidget(list_card, 1)

        member_card, member_layout = make_card(
            "群成员",
            "如果本地还没有这个群的聊天缓存，可以先导出一次群聊记录。",
            padding=(24, 22, 24, 24),
        )
        self.member_list = QListWidget()
        self.member_list.setMinimumHeight(360)
        self.member_list.setStyleSheet(list_style(item_height=50, selected=C_ACCENT))
        self.member_list.itemSelectionChanged.connect(self._on_member_sel_change)
        member_layout.addWidget(self.member_list)

        self.export_member_btn = QPushButton("先导出该群聊天记录")
        self.export_member_btn.setFixedHeight(42)
        self.export_member_btn.setStyleSheet(btn_style(C_WARN, padding="10px 18px", radius=15))
        self.export_member_btn.clicked.connect(self._export_group_for_members)
        self.export_member_btn.setVisible(False)
        member_layout.addWidget(self.export_member_btn)
        content_row.addWidget(member_card, 1)

        layout.addLayout(content_row, 1)

        self.confirm_btn = QPushButton("确认并开始分析")
        self.confirm_btn.setFixedHeight(46)
        self.confirm_btn.setStyleSheet(btn_style(C_ACCENT, padding="10px 22px", radius=16))
        self.confirm_btn.setEnabled(False)
        self.confirm_btn.clicked.connect(self._on_confirm)
        layout.addWidget(self.confirm_btn, alignment=Qt.AlignLeft)

    def load(self, qq, friends, groups):
        self.qq = qq
        self.friends = friends
        self.groups = groups
        self._refresh_list()

    def _refresh_list(self):
        self.list_widget.clear()
        self.member_list.clear()
        self.export_member_btn.setVisible(False)
        self.confirm_btn.setEnabled(False)

        if self.rb_friend.isChecked():
            for friend in self.friends:
                name = friend.get("remark") or friend.get("nick", "?")
                nick = friend.get("nick", "")
                display = f"{name}  ·  {nick}" if name != nick and nick else name
                item = QListWidgetItem(display)
                item.setData(Qt.UserRole, ("friend", friend.get("remark") or friend.get("nick", ""), display))
                self.list_widget.addItem(item)
        else:
            for group in self.groups:
                name = group.get("groupName", "?")
                count = group.get("memberCount", 0)
                item = QListWidgetItem(f"{name}  ·  {count} 人")
                item.setData(Qt.UserRole, ("group", group.get("groupName", ""), name))
                self.list_widget.addItem(item)

    def _on_list_sel_change(self):
        items = self.list_widget.selectedItems()
        if not items:
            self.confirm_btn.setEnabled(False)
            return

        kind, name, _display = items[0].data(Qt.UserRole)
        if kind == "group":
            self._load_group_members(name)
            self.confirm_btn.setEnabled(bool(self.member_list.selectedItems()))
        else:
            self.member_list.clear()
            self.export_member_btn.setVisible(False)
            self.confirm_btn.setEnabled(True)

    def _load_group_members(self, group_name: str):
        self.member_list.clear()
        script_dir = Path(__file__).parent.parent.parent
        export_dirs = [script_dir, Path.home() / ".qq-chat-exporter" / "exports"]
        jsons = []
        for export_dir in export_dirs:
            if export_dir.exists():
                jsons.extend(export_dir.glob("group_*.json"))
        jsons = sorted(jsons, key=lambda p: p.stat().st_mtime, reverse=True)

        for json_path in jsons:
            try:
                with open(json_path, encoding="utf-8") as f:
                    data = json.load(f)
                if data.get("chatInfo", {}).get("name") == group_name:
                    counter = Counter()
                    for msg in data.get("messages", []):
                        speaker = msg.get("sender", {}).get("name", "")
                        if speaker:
                            counter[speaker] += 1
                    for name, count in counter.most_common():
                        item = QListWidgetItem(f"{name}  ·  {count} 条消息")
                        item.setData(Qt.UserRole, name)
                        self.member_list.addItem(item)
                    self.export_member_btn.setVisible(False)
                    return
            except Exception:
                continue

        item = QListWidgetItem("还没有本地群聊缓存，请先导出一次该群聊天记录。")
        item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
        self.member_list.addItem(item)
        self._show_export_btn(group_name)

    def _show_export_btn(self, group_name: str):
        self._pending_export_group = group_name
        self.export_member_btn.setVisible(True)
        self.export_member_btn.setText(f"导出「{group_name}」聊天记录")

    def _export_group_for_members(self):
        if not self.qq:
            return
        self.export_member_btn.setEnabled(False)
        self.export_member_btn.setText("正在导出，请稍候…")
        self._export_thread = ExportThread(self.qq, True, self._pending_export_group)
        self._export_thread.done.connect(self._on_member_export_done)
        self._export_thread.error.connect(self._on_member_export_error)
        self._export_thread.start()

    def _on_member_export_done(self, _json_path: str):
        self.export_member_btn.setVisible(False)
        self.export_member_btn.setEnabled(True)
        self._load_group_members(self._pending_export_group)

    def _on_member_export_error(self, msg: str):
        self.export_member_btn.setEnabled(True)
        self.export_member_btn.setText("导出失败，点击重试")
        QMessageBox.warning(self, "导出失败", f"导出群聊数据时出错：\n{msg}")

    def _on_member_sel_change(self):
        if self.rb_group.isChecked():
            self.confirm_btn.setEnabled(bool(self.member_list.selectedItems()))

    def _on_confirm(self):
        items = self.list_widget.selectedItems()
        if not items:
            return

        kind, name, display = items[0].data(Qt.UserRole)
        if kind == "group":
            member_items = self.member_list.selectedItems()
            if not member_items:
                return
            member_name = member_items[0].data(Qt.UserRole)
            if not member_name:
                return
            self.target_selected.emit(True, name, member_name)
        else:
            self.target_selected.emit(False, name, display)
