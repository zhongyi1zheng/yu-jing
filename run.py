#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QQ 人物画像分析 — 一键交互式入口
双击 run.bat 或 python run.py 即可使用
"""

import sys
import os
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    os.system("chcp 65001 >nul")

SCRIPT_DIR = Path(__file__).parent
NAPCAT_DIRS = sorted(
    (
        path for path in SCRIPT_DIR.glob("NapCat-Framework-QCE*")
        if path.is_dir() and (path / "napiLoader.bat").exists()
    ),
    reverse=True,
)
NAPCAT_DIR = str(NAPCAT_DIRS[0]) if NAPCAT_DIRS else None


def pick_from_list(items, title, name_key="nick", remark_key="remark", extra_info=None):
    print(f"\n{title}")
    print("-" * 50)
    for i, item in enumerate(items, 1):
        name = item.get(remark_key) or item.get(name_key, "?")
        if extra_info:
            print(f"  [{i}] {name}  {extra_info(item)}")
        else:
            print(f"  [{i}] {name}")
    print(f"  [0] 返回")

    while True:
        try:
            choice = input("\n请选择序号: ").strip()
            idx = int(choice)
            if idx == 0:
                return None
            if 1 <= idx <= len(items):
                return items[idx - 1]
        except (ValueError, IndexError):
            pass
        print("无效选择，请重试")


def main():
    from qq_exporter import QQExporter, QQExporterError
    from persona_analyzer import PersonaAnalyzer

    print("=" * 55)
    print("  QQ 人物画像分析器")
    print("=" * 55)

    # 1. 连接或启动服务
    print("\n[1/4] 连接 QQ 服务...")
    try:
        qq = QQExporter.connect()
    except QQExporterError:
        if NAPCAT_DIR:
            print(f"  服务未运行，自动启动: {NAPCAT_DIR}")
            print("  (如果 QQ 弹出登录窗口，请登录或扫码)")
            try:
                qq = QQExporter.start(NAPCAT_DIR)
            except QQExporterError as e:
                print(f"\n[错误] 启动失败: {e}")
                sys.exit(1)
        else:
            print("[错误] 服务未运行，且未找到 NapCat 目录。")
            print("请先启动 qq-chat-exporter 或解压 NapCat 包到本目录。")
            sys.exit(1)

    # 2. 选择聊天类型
    print("\n[2/4] 选择聊天类型")
    print("-" * 30)
    print("  [1] 私聊 - 分析某位好友")
    print("  [2] 群聊 - 分析群聊中的某个人")
    print("  [0] 退出")

    while True:
        choice = input("\n请选择: ").strip()
        if choice == "0":
            print("已退出")
            return
        if choice in ("1", "2"):
            break
        print("请输入 1 或 2")

    is_group = (choice == "2")

    # 3. 选择具体的人/群并导出
    if is_group:
        groups = qq.list_groups()
        if not groups:
            print("[错误] 没有群聊数据")
            return
        group = pick_from_list(
            groups, "请选择群聊:",
            name_key="groupName",
            extra_info=lambda g: f"({g.get('memberCount', 0)}人) [{g.get('groupCode', '')}]"
        )
        if not group:
            return

        print(f"\n[3/4] 正在导出群聊「{group['groupName']}」...")
        json_path = qq.export_group(group["groupName"])
    else:
        friends = qq.list_friends()
        if not friends:
            print("[错误] 没有好友数据")
            return
        friend = pick_from_list(friends, "请选择好友:")
        if not friend:
            return

        target = friend.get("remark") or friend.get("nick", "?")
        display = f"{friend.get('nick','?')} ({target})" if friend.get("remark") else target

        print(f"\n[3/4] 正在导出与「{display}」的聊天记录...")
        json_path = qq.export_friend(target)

    print(f"  导出完成: {json_path}")
    qq.stop()
    print("  服务已关闭")

    # 4. 加载分析器
    analyzer = PersonaAnalyzer(str(json_path))
    analyzer.load()

    # 群聊需要选目标人物
    if is_group:
        speakers = analyzer.list_speakers()
        print("\n请选择要分析的人:")
        print("-" * 50)
        for i, (name, count) in enumerate(speakers, 1):
            marker = " ← 自己" if name == analyzer.self_name else ""
            print(f"  [{i}] {name} ({count}条){marker}")
        print(f"  [0] 返回")

        while True:
            try:
                choice = input("\n请选择序号: ").strip()
                idx = int(choice)
                if idx == 0:
                    return
                if 1 <= idx <= len(speakers):
                    target = speakers[idx - 1][0]
                    break
            except (ValueError, IndexError):
                pass
            print("无效选择，请重试")

        if target == analyzer.self_name:
            print("注意: 你选择的是自己，画像会基于你在群里的发言生成。")

    # 5. 分析
    print(f"\n[4/4] 正在分析「{target}」的人物画像...")
    print("=" * 55)

    stats = analyzer.full_stats(target)
    len_d = stats["message_length"]
    print(f"\n消息: {len_d.get('total', '?')}条 | "
          f"均值{len_d.get('mean','?')}字 | "
          f"中位数{len_d.get('median','?')}字")

    time_d = stats["time_distribution"]
    peak = time_d.get("peak_hours", [])
    print(f"活跃: {', '.join(f'{h}点' for h in peak[:5])}")

    words = stats["top_words"][:10]
    print(f"关键词: {', '.join(w for w, c in words)}")

    print("\n[LLM 分析中...]")
    print()
    persona = analyzer.generate_persona(target)
    print(persona)

    filepath = analyzer.save_persona(persona, target)
    print(f"\n{'=' * 55}")
    print(f"人设文件已保存: {filepath}")
    print(f"可用 ollama回复.py 测试效果")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n已取消")
    except Exception as e:
        print(f"\n[错误] {e}")
        import traceback
        traceback.print_exc()
