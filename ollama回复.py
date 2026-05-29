#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 模拟回复 — 加载人物画像，模拟目标人物的聊天风格

用法:
  python ollama回复.py                          # 交互式多轮聊天
  python ollama回复.py 蒺藜                      # 加载人设，多轮聊天
  python ollama回复.py 蒺藜 "消息内容"            # 单次回复
  python ollama回复.py 蒺藜 --clipboard          # 读剪贴板 → 回复 → 写回剪贴板
  python ollama回复.py 蒺藜 -c                   # 同上，简写
"""

import sys
import os
import subprocess
from pathlib import Path

from llm_client import chat, get_model

ROLE_DIR = Path(__file__).parent / "role"


# ========== 剪贴板 ==========

def _read_clipboard() -> str:
    """读取系统剪贴板"""
    if sys.platform == "win32":
        r = subprocess.run(
            ["powershell", "-command", "Get-Clipboard"],
            capture_output=True, text=True,
        )
        return r.stdout.strip()
    else:
        try:
            r = subprocess.run(["xclip", "-o", "-selection", "clipboard"],
                               capture_output=True, text=True)
            return r.stdout.strip()
        except FileNotFoundError:
            return ""


def _write_clipboard(text: str):
    """写入系统剪贴板"""
    if sys.platform == "win32":
        subprocess.run(["clip"], input=text, text=True)
    else:
        try:
            subprocess.run(["xclip", "-selection", "clipboard"],
                           input=text, text=True)
        except FileNotFoundError:
            pass


# ========== 人设管理 ==========

def list_personas() -> list[Path]:
    if not ROLE_DIR.exists():
        return []
    return sorted(ROLE_DIR.glob("人设_*.txt"))


def parse_persona_name(filepath: Path) -> str:
    return filepath.stem.replace("人设_", "")


def find_persona(target: str) -> Path | None:
    """按名称查找人设文件，支持精确和模糊匹配"""
    fp = ROLE_DIR / f"人设_{target}.txt"
    if fp.exists():
        return fp
    for p in list_personas():
        if target in parse_persona_name(p):
            return p
    return None


def pick_persona() -> Path | None:
    personas = list_personas()
    if not personas:
        print(f"[错误] 未找到任何人设文件，请先运行 run.py 或 gui.py 生成画像。")
        return None

    print("\n可用人设:")
    print("-" * 40)
    for i, fp in enumerate(personas, 1):
        print(f"  [{i}] {parse_persona_name(fp)}")
    print(f"  [0] 退出")

    while True:
        try:
            choice = input("\n请选择人设序号: ").strip()
            idx = int(choice)
            if idx == 0:
                return None
            if 1 <= idx <= len(personas):
                return personas[idx - 1]
        except (ValueError, IndexError):
            pass
        print("无效选择，请重试")


def load_system_prompt(filepath: Path) -> str:
    raw = filepath.read_text(encoding="utf-8")
    lines = []
    for line in raw.split("\n"):
        stripped = line.strip()
        if stripped.startswith("#") and any(
            kw in stripped for kw in ("人物画像", "生成时间", "数据来源", "====")
        ):
            continue
        lines.append(line)
    return "\n".join(lines).strip()


# ========== 聊天模式 ==========

MULTI_TURN_SYSTEM = """你会收到用户发来的消息。请完全以系统提示词中描述的人物身份、性格、语言风格来回复。
保持人物一致性。回复长度参照人物的聊天习惯。只输出回复内容，不要加任何前缀或说明。"""


def chat_loop(system_prompt: str, name: str):
    """多轮交互式聊天"""
    print(f"\n已加载人设: {name}")
    print(f"模型: {get_model()}")
    print(f"输入 /quit 退出，/clear 清空上下文")
    print("-" * 50)

    messages = [
        {"role": "system", "content": system_prompt + "\n\n" + MULTI_TURN_SYSTEM},
    ]

    while True:
        try:
            user_input = input("\n你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出")
            break

        if not user_input:
            continue
        if user_input.lower() in ("/quit", "/exit", "/q"):
            print("已退出")
            break
        if user_input.lower() == "/clear":
            messages = [{"role": "system", "content": system_prompt}]
            print("[上下文已清空]")
            continue

        messages.append({"role": "user", "content": user_input})

        try:
            print(f"\n{name}: ", end="", flush=True)
            reply = chat(messages)
            print(reply)
            messages.append({"role": "assistant", "content": reply})
        except Exception as e:
            print(f"\n[请求错误] {e}")
            break
        except Exception as e:
            print(f"\n[错误] {e}")
            break


# ========== 单次回复 ==========

REPLY_SYSTEM = """你会收到一条别人发来的QQ消息。请完全以系统提示词中描述的人物身份、性格、语言风格来回复这条消息。
保持人物一致性。回复长度参照该人物的聊天习惯（短消息为主）。只输出回复内容，不要加任何前缀、引号或说明。"""


def generate_reply(system_prompt: str, message: str, name: str) -> str:
    """生成单次回复"""
    messages = [
        {"role": "system", "content": system_prompt + "\n\n" + REPLY_SYSTEM},
        {"role": "user", "content": f"对方发来: {message}\n\n请以{name}的身份回复:"},
    ]

    return chat(messages)


# ========== 入口 ==========

def main():
    print("=" * 50)
    print("  AI 模拟回复 — 人物角色聊天")
    print("=" * 50)

    args = sys.argv[1:]
    clipboard_mode = False
    persona_arg = None
    message_arg = None

    # 解析参数
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-c", "--clipboard"):
            clipboard_mode = True
        elif persona_arg is None:
            persona_arg = a
        elif message_arg is None and not clipboard_mode:
            # 剩余部分拼接为消息
            message_arg = " ".join(args[i:])
            break
        i += 1

    # 1. 确定人设
    if persona_arg:
        persona_path = find_persona(persona_arg)
        if not persona_path:
            print(f"[错误] 未找到匹配「{persona_arg}」的人设文件")
            return
    else:
        persona_path = pick_persona()

    if not persona_path:
        print("已退出")
        return

    name = parse_persona_name(persona_path)
    system_prompt = load_system_prompt(persona_path)

    # 2. 剪贴板模式
    if clipboard_mode:
        incoming = _read_clipboard()
        if not incoming:
            print("[错误] 剪贴板为空或无法读取")
            return
        print(f"收到消息: {incoming[:100]}{'...' if len(incoming) > 100 else ''}")
        print(f"\n{name} 正在回复...", flush=True)
        try:
            reply = generate_reply(system_prompt, incoming, name)
            print(f"\n{name}: {reply}")
            _write_clipboard(reply)
            print("\n[回复已复制到剪贴板，直接 Ctrl+V 粘贴]")
        except Exception as e:
            print(f"\n[请求错误] {e}")
        except Exception as e:
            print(f"\n[错误] {e}")
        return

    # 3. 单次回复模式
    if message_arg:
        print(f"收到消息: {message_arg}")
        print(f"\n{name} 正在回复...", flush=True)
        try:
            reply = generate_reply(system_prompt, message_arg, name)
            print(f"\n{name}: {reply}")
            _write_clipboard(reply)
            print("\n[回复已复制到剪贴板]")
        except Exception as e:
            print(f"\n[请求错误] {e}")
        except Exception as e:
            print(f"\n[错误] {e}")
        return

    # 4. 默认：多轮聊天模式
    chat_loop(system_prompt, name)


if __name__ == "__main__":
    main()
