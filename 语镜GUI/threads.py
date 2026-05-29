# -*- coding: utf-8 -*-
"""语镜 GUI — 后台工作线程"""

import json
import traceback
from pathlib import Path
from PyQt5.QtCore import QThread, pyqtSignal


class ConnectThread(QThread):
    log = pyqtSignal(str)
    done = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, napcat_dir=None):
        super().__init__()
        self.napcat_dir = napcat_dir

    def run(self):
        try:
            from qq_exporter import QQExporter, QQExporterError
            self.log.emit("正在连接 QQ 服务...")
            try:
                qq = QQExporter.connect()
                self.log.emit("已连接到本地服务")
                self.done.emit(qq)
            except QQExporterError:
                if self.napcat_dir:
                    self.log.emit("服务未运行，自动启动 NapCat ...")
                    qq = QQExporter.start(self.napcat_dir)
                    self.log.emit("NapCat 已启动，QQ 已登录")
                    self.done.emit(qq)
                else:
                    self.error.emit("服务未运行且未找到 NapCat 目录，请先启动 QQ 服务。")
        except Exception as e:
            self.error.emit(f"{e}\n{traceback.format_exc()}")


class FetchListThread(QThread):
    done = pyqtSignal(list, list)
    error = pyqtSignal(str)

    def __init__(self, qq):
        super().__init__()
        self.qq = qq

    def run(self):
        try:
            friends = self.qq.list_friends()
            groups  = self.qq.list_groups()
            self.done.emit(friends, groups)
        except Exception as e:
            self.error.emit(str(e))


class ExportThread(QThread):
    log = pyqtSignal(str)
    done = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, qq, is_group: bool, name: str):
        super().__init__()
        self.qq = qq
        self.is_group = is_group
        self.name = name

    def run(self):
        try:
            self.log.emit(f"导出「{self.name}」的聊天记录...")
            script_dir = str(Path(__file__).parent.parent.resolve())
            if self.is_group:
                path = self.qq.export_group(self.name, output_dir=script_dir)
            else:
                path = self.qq.export_friend(self.name, output_dir=script_dir)
            if not path.is_file():
                raise RuntimeError(f"导出文件无效: {path}")
            with open(path, "r", encoding="utf-8") as f:
                exported = json.load(f)
            message_count = len(exported.get("messages", []))
            if message_count == 0:
                chat_name = exported.get("chatInfo", {}).get("name") or self.name
                raise RuntimeError(
                    f"「{chat_name}」导出成功，但文件里是 0 条消息。"
                    "这通常表示本机没有该会话的历史记录，或 QQ 还没有把历史消息加载出来。"
                    "请先在 QQ 里打开这个聊天窗口、向上加载/同步历史记录，或换一个有消息的好友/群成员后再试。"
                )
            self.log.emit(f"导出完成: {path}")
            self.done.emit(str(path))
        except Exception as e:
            self.error.emit(str(e))


class AnalyzeThread(QThread):
    log = pyqtSignal(str)
    stats_ready = pyqtSignal(dict)
    done = pyqtSignal(str, str)
    error = pyqtSignal(str)

    def __init__(self, json_path: str, target_name: str):
        super().__init__()
        self.json_path = json_path
        self.target_name = target_name

    def run(self):
        try:
            from persona_analyzer import PersonaAnalyzer
            self.log.emit("加载聊天数据...")
            analyzer = PersonaAnalyzer(self.json_path)
            analyzer.load()

            self.log.emit("统计分析中...")
            stats = analyzer.full_stats(self.target_name)
            self.stats_ready.emit(stats)

            self.log.emit("LLM 推理生成画像（可能需要 1-3 分钟）...")
            persona = analyzer.generate_persona(self.target_name)

            saved = analyzer.save_persona(persona, self.target_name)
            self.log.emit(f"画像已保存: {saved}")
            self.done.emit(persona, saved)
        except Exception as e:
            self.error.emit(str(e))


class ChatThread(QThread):
    reply_ready = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, system_prompt: str, user_message: str, history: list = None):
        super().__init__()
        self.system_prompt = system_prompt
        self.user_message = user_message
        self.history = history or []

    def run(self):
        try:
            from llm_client import chat
            messages = [{"role": "system", "content": self.system_prompt}]
            messages.extend(self.history)
            messages.append({"role": "user", "content": self.user_message})
            reply = chat(messages)
            self.reply_ready.emit(reply)
        except Exception as e:
            self.error.emit(str(e))
