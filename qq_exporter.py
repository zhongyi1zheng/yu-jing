#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QQ 聊天记录导出器 — Python 原生控制
直接管理 NapCat 服务生命周期，调用 qq-chat-exporter API，无需手动操作 web 界面

用法:
  from qq_exporter import QQExporter

  qq = QQExporter.start(napcat_dir="NapCat-Framework-QCE-v5.5.64")
  qq.list_friends()
  json_path = qq.export_friend("好友名")      # 导出好友聊天 JSON
  json_path = qq.export_group("群名")         # 导出群聊 JSON

  # 用完后
  qq.stop()
"""

import json
import time
import subprocess
import sys
from pathlib import Path
from typing import Optional

import requests


DEFAULT_BASE_URL = "http://localhost:40653"
SECURITY_FILE = Path.home() / ".qq-chat-exporter" / "security.json"


class QQExporterError(Exception):
    pass


class QQExporter:
    """QQ 聊天导出器 — 管理 NapCat 服务 + 调用导出 API"""

    def __init__(self, napcat_dir: str = "", base_url: str = DEFAULT_BASE_URL):
        self.napcat_dir = Path(napcat_dir).resolve() if napcat_dir else None
        self.base_url = base_url.rstrip("/")
        self.token: Optional[str] = None
        self.session = requests.Session()
        self.session.headers.setdefault("User-Agent", "QQPersonaAnalyzer/1.0")
        self._proc: Optional[subprocess.Popen] = None

    # ----- 认证 -----
    def _auto_auth(self) -> bool:
        if SECURITY_FILE.exists():
            try:
                data = json.loads(SECURITY_FILE.read_text("utf-8"))
                self.token = data.get("accessToken", "")
                if self.token:
                    self.session.headers.update({
                        "Authorization": f"Bearer {self.token}",
                        "X-Access-Token": self.token,
                    })
                    return True
            except Exception:
                pass
        return False

    # ----- HTTP 底层 -----
    def _get(self, path: str, **params) -> dict:
        r = self.session.get(f"{self.base_url}{path}", params=params, timeout=30)
        return self._handle(r)

    def _post(self, path: str, body: dict = None) -> dict:
        r = self.session.post(f"{self.base_url}{path}", json=body, timeout=120)
        return self._handle(r)

    def _handle(self, r: requests.Response) -> dict:
        if r.status_code == 503:
            raise QQExporterError("服务未就绪(503)，请确认 QQ 已登录")
        if r.status_code == 403:
            raise QQExporterError(f"认证失败(403)，token 可能过期，请检查 {SECURITY_FILE}")
        if not r.ok:
            raise QQExporterError(f"HTTP {r.status_code}: {r.text[:300]}")
        data = r.json()
        if not data.get("success", True):
            err = data.get("error", {})
            raise QQExporterError(f"{err.get('type','?')}: {err.get('message','?')}")
        return data

    # ----- 系统 -----
    def _ping(self) -> bool:
        try:
            return self.session.get(f"{self.base_url}/health", timeout=3).ok
        except Exception:
            return False

    def _system_info(self) -> dict:
        return self._get("/api/system/info").get("data", {})

    def _is_ready(self) -> bool:
        try:
            return self._system_info().get("mode") == "plugin"
        except Exception:
            return False

    # ----- 好友 & 群 -----
    def list_friends(self) -> list[dict]:
        return self._get("/api/friends", limit=999).get("data", {}).get("friends", [])

    def list_groups(self) -> list[dict]:
        return self._get("/api/groups", limit=999).get("data", {}).get("groups", [])

    def _find_friend(self, name: str) -> Optional[dict]:
        for f in self.list_friends():
            if name in (f.get("remark") or "", f.get("nick", ""), f.get("uin", "")):
                return f
        return None

    def _find_group(self, name: str) -> Optional[dict]:
        for g in self.list_groups():
            if name == g.get("groupName", ""):
                return g
        return None

    # ----- 导出 -----
    def _create_export(self, peer_uid: str, chat_type: int = 1,
                       fmt: str = "JSON", output_dir: str = None,
                       start_time: int = None, end_time: int = None) -> str:
        body = {
            "peer": {"chatType": chat_type, "peerUid": peer_uid, "guildId": ""},
            "format": fmt,
            "filter": {},
            "options": {
                "includeResourceLinks": False,
                "includeSystemMessages": True,
                "filterPureImageMessages": False,
                "prettyFormat": True,
                "exportAsZip": False,
                "preferGroupMemberName": True,
            },
        }
        if start_time or end_time:
            body["filter"]["startTime"] = start_time or 0
            body["filter"]["endTime"] = end_time or int(time.time())
        if output_dir:
            body["options"]["outputDir"] = output_dir
        return self._post("/api/messages/export", body)["data"]["taskId"]

    def _get_task(self, task_id: str) -> dict:
        return self._get(f"/api/tasks/{task_id}").get("data", {})

    def _wait_task(self, task_id: str, poll: float = 2.0, timeout: float = 600) -> dict:
        t0 = time.time()
        while True:
            task = self._get_task(task_id)
            status = task.get("status", "")
            if status == "completed":
                return task
            if status == "failed":
                raise QQExporterError(f"导出失败: {task.get('error', '?')}")
            if time.time() - t0 > timeout:
                raise QQExporterError(f"导出超时 ({timeout}s)")
            pct = task.get("progress", 0)
            cnt = task.get("messageCount", 0)
            print(f"\r  导出中... {pct}% ({cnt} 条)", end="", flush=True)
            time.sleep(poll)

    def _export_and_wait(self, peer_uid: str, chat_type: int = 1,
                         fmt: str = "JSON", output_dir: str = None) -> Path:
        tid = self._create_export(peer_uid, chat_type, fmt, output_dir)
        print(f"  任务ID: {tid}")
        task = self._wait_task(tid)
        print()
        search_dir = output_dir or "."
        fp = Path(task.get("filePath", ""))
        if not fp.is_absolute():
            fp = Path(search_dir) / fp
        if not fp.is_file():
            result = task.get("result", {})
            alt = result.get("filePath", "") or result.get("path", "")
            if alt:
                fp = Path(alt)
                if not fp.is_absolute():
                    fp = Path(search_dir) / fp
        if not fp.is_file():
            # API 返回了无效路径，在输出目录中查找最新 JSON
            candidates = sorted(
                Path(search_dir).glob("*.json"),
                key=lambda p: p.stat().st_mtime, reverse=True,
            )
            if candidates:
                fp = candidates[0]
        if not fp.is_file():
            raise QQExporterError(f"导出文件无效: {fp}")
        return fp.resolve()

    def export_friend(self, name: str, output_dir: str = None) -> Path:
        """按好友昵称/备注导出聊天记录，返回 JSON 文件路径"""
        f = self._find_friend(name)
        if not f:
            friends = self.list_friends()
            names = [(x.get("remark") or x.get("nick", "")) for x in friends[:10]]
            raise QQExporterError(f"未找到好友「{name}」。最近的好友: {names}")
        display = f.get("remark") or f.get("nick", name)
        print(f"好友: {display}")
        return self._export_and_wait(f["uid"], chat_type=1, output_dir=output_dir)

    def export_group(self, name: str, output_dir: str = None) -> Path:
        """按群名导出群聊记录，返回 JSON 文件路径"""
        g = self._find_group(name)
        if not g:
            groups = self.list_groups()
            names = [x.get("groupName", "") for x in groups[:10]]
            raise QQExporterError(f"未找到群「{name}」。最近的群: {names}")
        print(f"群: {g['groupName']} ({g.get('memberCount', 0)}人)")
        return self._export_and_wait(g["groupCode"], chat_type=2, output_dir=output_dir)

    # ----- 服务生命周期 -----
    @classmethod
    def start(cls, napcat_dir: str, base_url: str = DEFAULT_BASE_URL) -> "QQExporter":
        """启动 NapCat 服务，等待 QQ 登录就绪，返回可用的 QQExporter 实例"""
        qq = cls(napcat_dir, base_url)
        qq._launch()
        return qq

    @classmethod
    def connect(cls, base_url: str = DEFAULT_BASE_URL) -> "QQExporter":
        """连接到已经在运行的 qq-chat-exporter 服务（不启动新进程）"""
        qq = cls("", base_url)
        if not qq._auto_auth():
            raise QQExporterError(
                f"未找到 token，请确认服务已运行。\n"
                f"Token 路径: {SECURITY_FILE}"
            )
        if not qq._is_ready():
            raise QQExporterError("服务已运行但 QQ 未登录，请扫码登录后重试。")
        print(f"已连接到 {base_url}")
        return qq

    def _launch(self):
        """内部：启动 NapCat + QQ"""
        if self.napcat_dir is None:
            raise QQExporterError("未提供 NapCat 目录路径")
        if self.napcat_dir.is_file() and self.napcat_dir.suffix.lower() == ".zip":
            extracted_dir = self.napcat_dir.with_suffix("")
            if extracted_dir.is_dir():
                self.napcat_dir = extracted_dir
        launcher = self.napcat_dir / "napiLoader.bat"
        if not launcher.exists():
            raise QQExporterError(
                f"启动脚本不存在: {launcher}\n"
                f"请确认 NapCat-Framework-QCE 解压到了 {self.napcat_dir}"
            )

        if self._auto_auth() and self._is_ready():
            print("服务已在运行，无需重复启动。")
            return

        print(f"启动 NapCat + QQ ...")
        print(f"  目录: {self.napcat_dir}")

        self._proc = subprocess.Popen(
            [str(launcher)],
            cwd=str(self.napcat_dir),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )

        print("  等待服务启动...", end="", flush=True)
        for _ in range(90):
            if self._ping():
                print(" OK")
                break
            time.sleep(2)
            print(".", end="", flush=True)
        else:
            raise QQExporterError("服务启动超时（90秒），请检查 QQ 是否正常启动。")

        print("  等待 QQ 登录...", end="", flush=True)
        for i in range(180):
            time.sleep(2)
            if self._auto_auth() and self._is_ready():
                print(" 已登录")
                break
            if i % 15 == 0:
                print()
                print(f"  >>> 如果 QQ 显示了登录窗口，请手动登录或扫码 <<<")
            print(".", end="", flush=True)
        else:
            raise QQExporterError(
                "QQ 登录超时（6分钟）。\n"
                "  1. 确认 QQ 已启动并登录\n"
                "  2. 如果是首次使用，需要用手机 QQ 扫码"
            )

    def stop(self):
        """停止 NapCat 进程"""
        if self._proc:
            print("正在关闭...")
            self._proc.terminate()
            try:
                self._proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._proc.kill()
            self._proc = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.stop()
