#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QQ 聊天记录人物画像分析器
读取 qq-chat-exporter 导出的 JSON 文件，进行统计分析和 LLM 画像生成
"""

import json
import re
import random
import statistics
from datetime import datetime, timedelta
from collections import Counter, defaultdict
from pathlib import Path

import jieba

try:
    import emoji as _emoji_lib
    def _is_emoji_char(c: str) -> bool:
        return _emoji_lib.is_emoji(c)
except ImportError:
    def _is_emoji_char(c: str) -> bool:
        return False


# ========== QQ 消息文本清洗 ==========

# qq-chat-exporter 在 content.text 中注入的占位符
_RE_QQ_PLACEHOLDER = re.compile(
    r'\[图片[:：]\s*\S*\]'        # [图片: hash.jpg] 或 [图片]
    r'|\[表情\d+\]'               # [表情13] [表情76]
    r'|\[回复\s+u_\S+[,:：][^\]]*\]'  # [回复 u_xxx: 内容]
    r'|\[文件[:：]\s*\S*\]'        # [文件: xxx.pdf]
    r'|\[视频[:：]\s*\S*\]'        # [视频: xxx]
    r'|\[语音[:：]\s*\S*\]'        # [语音]
    r'|\[分享[:：]\s*\S*\]'        # [分享: xxx]
    r'|\b[A-Fa-f0-9]{32,}\b'      # MD5 / 文件 hash
    r'|\.(jpg|png|gif|bmp|webp|mp4|mp3|wav|pdf|docx?)\b'  # 文件扩展名
)

def _clean_text(text: str) -> str:
    """去除 QQ 消息中的占位符和元数据，返回干净的聊天文本"""
    text = _RE_QQ_PLACEHOLDER.sub(' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


# ========== 停用词表（常见中文停用词） ==========
STOP_WORDS = set([
    "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一",
    "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着",
    "没有", "看", "好", "自己", "这", "他", "她", "它", "们", "那", "些",
    "什么", "怎么", "哪个", "为什么", "可以", "这个", "那个", "还", "但",
    "被", "把", "让", "从", "与", "或", "而", "且", "如果", "因为",
    "所以", "然后", "之后", "之前", "已经", "正在", "将", "能", "可能",
    "应该", "需要", "想", "觉得", "知道", "没", "过", "吧", "吗", "呢",
    "啊", "哦", "嗯", "哈", "嘛", "呀", "啦", "哇", "唉", "嘿", "哼",
    "的", "地", "得", "着", "了", "过", "不", "都", "很", "太", "真",
    "挺", "有点", "比较", "稍微", "其实", "反正", "难道", "居然",
    "就是", "的话", "还是", "只是", "不过", "但是", "可", "虽然",
    "刚才", "刚才", "刚刚", "一直", "总是", "老是", "经常", "偶尔",
    "反正", "也许", "大概", "应该", "可能", "一定", "必须", "绝对",
    "http", "https", "www", "com", "cn", "org", "html", "htm",
])


class PersonaAnalyzer:
    def __init__(self, json_path: str):
        self.json_path = Path(json_path)
        self.data: dict = None
        self.messages: list[dict] = []
        self.chat_info: dict = {}
        self.self_name: str = ""

    # ==================== 加载 ====================

    def load(self):
        with open(self.json_path, "r", encoding="utf-8") as f:
            self.data = json.load(f)

        if "messages" not in self.data:
            raise ValueError("JSON 中没有找到 messages 字段，请确认文件是 qq-chat-exporter 导出的 JSON")

        self.messages = self.data.get("messages", [])
        self.chat_info = self.data.get("chatInfo", {})
        self.self_name = self.chat_info.get("selfName", "")

        if not self.messages:
            chat_name = self.chat_info.get("name") or self.json_path.name
            raise ValueError(
                f"「{chat_name}」这份聊天记录里没有任何消息，无法生成画像。"
                "请换一个有聊天记录的对象，或先在 QQ 中打开该会话并同步/加载历史记录后再导出。"
            )

        return self

    # ==================== 基础查询 ====================

    def list_speakers(self) -> list[tuple[str, int]]:
        counter = Counter()
        for m in self.messages:
            name = m.get("sender", {}).get("name", "未知")
            counter[name] += 1
        return counter.most_common()

    def get_messages_by_speaker(self, name: str) -> list[dict]:
        return [m for m in self.messages
                if m.get("sender", {}).get("name", "") == name and not m.get("system", False)]

    def _get_display_name(self, sender: dict) -> str:
        return sender.get("remark") or sender.get("groupCard") or sender.get("nickname") or sender.get("name", "未知")

    # ==================== 统计层 ====================

    def time_distribution(self, target_name: str = None) -> dict:
        msgs = self.get_messages_by_speaker(target_name) if target_name else self.messages

        hour_counter = Counter()
        weekday_counter = Counter()
        for m in msgs:
            try:
                ts = m.get("timestamp")
                if ts:
                    dt = datetime.fromtimestamp(ts / 1000)
                    hour_counter[dt.hour] += 1
                    weekday_counter[dt.weekday()] += 1
            except (ValueError, OSError):
                continue

        weekday_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

        return {
            "by_hour": [(h, hour_counter.get(h, 0)) for h in range(24)],
            "by_weekday": [(weekday_names[i], weekday_counter.get(i, 0)) for i in range(7)],
            "peak_hours": [h for h, c in hour_counter.most_common(5)],
            "night_owl_ratio": sum(
                hour_counter.get(h, 0) for h in range(0, 6)
            ) / max(sum(hour_counter.values()), 1),
        }

    def message_length_stats(self, target_name: str = None) -> dict:
        msgs = self.get_messages_by_speaker(target_name) if target_name else self.messages
        lengths = [len(m.get("content", {}).get("text", "")) for m in msgs if not m.get("system", False)]
        if not lengths:
            return {}

        return {
            "total": len(lengths),
            "mean": round(statistics.mean(lengths), 1),
            "median": round(statistics.median(lengths), 1),
            "stdev": round(statistics.stdev(lengths), 1) if len(lengths) > 1 else 0,
            "min": min(lengths),
            "max": max(lengths),
            "distribution": {
                "0-5字": sum(1 for l in lengths if l <= 5),
                "6-15字": sum(1 for l in lengths if 6 <= l <= 15),
                "16-30字": sum(1 for l in lengths if 16 <= l <= 30),
                "31-60字": sum(1 for l in lengths if 31 <= l <= 60),
                "60字以上": sum(1 for l in lengths if l > 60),
            },
        }

    def top_words(self, target_name: str = None, n: int = 30) -> list[tuple[str, int]]:
        msgs = self.get_messages_by_speaker(target_name) if target_name else self.messages
        all_text = " ".join(
            _clean_text(m.get("content", {}).get("text", "")) for m in msgs
            if not m.get("system", False)
        )

        words = jieba.cut(all_text)
        filtered = []
        for w in words:
            w = w.strip()
            if (len(w) >= 2
                    and w not in STOP_WORDS
                    and not w.isdigit()
                    and not re.match(r'^[^\w]+$', w)
                    and not re.match(r'^[A-Fa-f0-9]{8,}$', w)):  # 残留 hash
                filtered.append(w)

        return Counter(filtered).most_common(n)

    def emoji_stats(self, target_name: str = None) -> dict:
        msgs = self.get_messages_by_speaker(target_name) if target_name else self.messages

        emoji_counter = Counter()
        face_counter = Counter()
        total_emoji = 0
        total_face = 0
        messages_with_emoji = 0
        messages_with_face = 0

        for m in msgs:
            if m.get("system", False):
                continue
            elements = m.get("content", {}).get("elements", [])
            has_emoji = False
            has_face = False
            for el in elements:
                if el.get("type") == "text":
                    text = el.get("data", {}).get("text", "")
                    for ch in text:
                        if _is_emoji_char(ch):
                            emoji_counter[ch] += 1
                            total_emoji += 1
                            has_emoji = True
                elif el.get("type") == "face":
                    face_name = el.get("data", {}).get("name", "未知表情")
                    face_counter[face_name] += 1
                    total_face += 1
                    has_face = True
                elif el.get("type") == "market_face":
                    face_name = el.get("data", {}).get("name", "未知表情")
                    face_counter[face_name] += 1
                    total_face += 1
                    has_face = True

            if has_emoji:
                messages_with_emoji += 1
            if has_face:
                messages_with_face += 1

        return {
            "unicode_emoji": emoji_counter.most_common(20),
            "qq_face": face_counter.most_common(20),
            "total_emoji_count": total_emoji,
            "total_face_count": total_face,
            "messages_with_emoji": messages_with_emoji,
            "messages_with_face": messages_with_face,
        }

    def reply_pattern(self, target_name: str = None) -> dict:
        msgs = self.get_messages_by_speaker(target_name) if target_name else self.messages

        if len(msgs) < 2:
            return {"avg_reply_gap_seconds": None, "topic_initiation_ratio": None}

        gaps = []
        topic_starts = 0
        GAP_THRESHOLD = timedelta(minutes=30)

        sorted_msgs = sorted(msgs, key=lambda m: m.get("timestamp", 0))

        for i in range(1, len(sorted_msgs)):
            t1 = sorted_msgs[i - 1].get("timestamp", 0)
            t2 = sorted_msgs[i].get("timestamp", 0)
            if t1 and t2:
                gap = (t2 - t1) / 1000.0
                gaps.append(gap)
                if gap > GAP_THRESHOLD.total_seconds():
                    topic_starts += 1

        msg_count = len(sorted_msgs)
        total_topics = topic_starts + 1  # first message always starts a topic

        return {
            "avg_reply_gap_seconds": round(statistics.mean(gaps), 1) if gaps else None,
            "median_reply_gap_seconds": round(statistics.median(gaps), 1) if gaps else None,
            "topic_initiation_ratio": round(total_topics / msg_count, 3) if msg_count else None,
            "long_pause_ratio": round(
                sum(1 for g in gaps if g > 3600) / len(gaps), 3
            ) if gaps else None,
        }

    def message_type_distribution(self, target_name: str = None) -> dict:
        msgs = self.get_messages_by_speaker(target_name) if target_name else self.messages
        type_counter = Counter()
        for m in msgs:
            t = m.get("type", "unknown")
            type_counter[t] += 1
        return dict(type_counter.most_common())

    def full_stats(self, target_name: str = None) -> dict:
        return {
            "message_length": self.message_length_stats(target_name),
            "time_distribution": self.time_distribution(target_name),
            "top_words": self.top_words(target_name),
            "emoji": self.emoji_stats(target_name),
            "reply_pattern": self.reply_pattern(target_name),
            "message_types": self.message_type_distribution(target_name),
        }

    # ==================== 抽样 ====================

    def sample_messages(self, target_name: str = None, n: int = 200) -> list[dict]:
        msgs = self.get_messages_by_speaker(target_name) if target_name else self.messages
        msgs = [m for m in msgs if not m.get("system", False)]

        if len(msgs) <= n:
            return msgs

        # 按月份分桶均匀采样
        buckets = defaultdict(list)
        for m in msgs:
            ts = m.get("timestamp", 0)
            if ts:
                dt = datetime.fromtimestamp(ts / 1000)
                key = dt.strftime("%Y-%m")
                buckets[key].append(m)

        sampled = []
        per_bucket = max(1, n // len(buckets))
        for bucket_msgs in buckets.values():
            sampled.extend(random.sample(bucket_msgs, min(per_bucket, len(bucket_msgs))))

        # 如果不够 n 条，补充
        if len(sampled) < n:
            remaining = [m for m in msgs if m not in sampled]
            sampled.extend(random.sample(remaining, min(n - len(sampled), len(remaining))))

        random.shuffle(sampled)
        return sampled[:n]

    def sample_to_text(self, target_name: str = None, n: int = 200) -> str:
        sampled = self.sample_messages(target_name, n)
        lines = []
        for m in sampled:
            ts = m.get("time", "")
            text = _clean_text(m.get("content", {}).get("text", ""))
            if len(text) > 200:
                text = text[:200] + "..."
            if text.strip():
                lines.append(f"[{ts}] {text}")
        return "\n".join(lines)

    # ==================== LLM 层 ====================

    def _ask_llm(self, system_prompt: str, user_content: str, model: str = None) -> str:
        from llm_client import chat
        return chat([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ], model=model)

    def analyze_interests(self, target_name: str = None) -> str:
        sample_text = self.sample_to_text(target_name, n=200)
        top_words = self.top_words(target_name, 50)
        word_list = ", ".join(w for w, c in top_words)

        prompt = f"""你是一位善于发现细节的分析师。请根据以下QQ聊天记录，分析这个人的兴趣爱好。

## 高频词
{word_list}

## 抽样聊天记录
{sample_text}

请直接列出这个人的 5-10 个兴趣爱好，每个一行，格式：- 兴趣名称：简要说明（引用对话中的依据）
不要输出其他无关内容。"""
        return self._ask_llm("你是一位善于从对话中发现人物兴趣的分析师。", prompt)

    def analyze_sentiment(self, target_name: str = None) -> str:
        sample_text = self.sample_to_text(target_name, n=200)

        prompt = f"""请分析以下聊天记录中体现出的情绪特征：

## 抽样聊天记录
{sample_text}

请从以下维度简要评价：
1. 整体情绪基调（积极/消极/中性，及比例估算）
2. 常见情绪表达方式（直白/含蓄/幽默调侃/阴阳怪气等）
3. 情绪波动程度（平稳/偶尔激动/容易激动）
4. 负面情绪触发点（如果有的话）

请简洁输出，不超过 300 字。"""
        return self._ask_llm("你是一位情绪分析专家，请简洁分析人物的情绪特征。", prompt)

    def analyze_style(self, target_name: str = None) -> str:
        sample_text = self.sample_to_text(target_name, n=200)
        stats = self.message_length_stats(target_name)
        emoji_s = self.emoji_stats(target_name)

        prompt = f"""请分析以下QQ聊天记录中的语言风格特征：

## 统计数据
- 平均消息长度：{stats.get('mean', '?')} 字
- 消息长度分布：{stats.get('distribution', {})}
- 常用emoji：{emoji_s.get('unicode_emoji', [])[:10]}

## 抽样聊天记录
{sample_text}

请从以下维度分析：
1. 语气风格（正式/随意/幽默/严肃/毒舌/温柔等）
2. 常用句式特点（短句为主/长句为主/喜欢分段/喜欢一句一行的碎碎念）
3. 标点符号习惯（规范使用/喜欢用空格/不用标点/爱用感叹号/省略号爱好者）
4. 网络用语程度（重度/适度/几乎不用）
5. 表达的直接程度（直来直去/委婉含蓄/阴阳怪气）

请简洁输出，不超过 300 字。"""
        return self._ask_llm("你是一位语言风格分析专家，请简洁分析人物的语言特征。", prompt)

    def generate_persona(self, target_name: str = None) -> str:
        display_name = target_name or self.chat_info.get("name", "未知")
        stats = self.full_stats(target_name)
        sample_text = self.sample_to_text(target_name, n=200)

        top_words_str = ", ".join(w for w, c in stats["top_words"][:30])

        time_d = stats["time_distribution"]
        peak_hours = time_d.get("peak_hours", [])
        peak_str = ", ".join(f"{h}点" for h in peak_hours) if peak_hours else "分布均匀"

        len_d = stats["message_length"]
        len_dist = len_d.get("distribution", {})
        len_dist_str = " / ".join(f"{k}:{v}条" for k, v in len_dist.items())

        reply_p = stats["reply_pattern"]
        avg_gap = reply_p.get("median_reply_gap_seconds", 0) or 0
        gap_str = f"{avg_gap / 60:.1f} 分钟" if avg_gap else "无法计算（群聊）"

        emoji_s = stats["emoji"]
        top_emoji = [f"{e}({c}次)" for e, c in emoji_s.get("unicode_emoji", [])[:8]]
        top_face = [f"{e}({c}次)" for e, c in emoji_s.get("qq_face", [])[:8]]

        prompt = f"""你是一位专业的心理学和行为分析专家。根据以下QQ聊天记录的真实统计数据和抽样对话，生成一份人物画像，用作 AI 角色扮演的 system prompt。

## 硬数据（基于统计，不可更改）
- 人物昵称：{display_name}
- 分析消息数：{len_d.get('total', '?')} 条
- 消息长度：均值 {len_d.get('mean', '?')} 字，中位数 {len_d.get('median', '?')} 字
- 消息长度分布：{len_dist_str}
  → 大多数消息属于短消息，这反映真实聊天习惯，请不要在画像中写成"长篇大论"
- 活跃时段：{peak_str}
- 高频词汇：{top_words_str}
- 常用 emoji：{', '.join(top_emoji) if top_emoji else '极少使用 emoji'}
- 常用 QQ 表情：{', '.join(top_face) if top_face else '极少使用 QQ 表情'}
- 消息中间隔：{gap_str}
- 话题发起率：{reply_p.get('topic_initiation_ratio', '?')}

## 抽样聊天记录（已清洗，去除了图片/表情占位符）
{sample_text}

## 输出要求

请按以下结构写一段可直接用作 AI 角色扮演 system prompt 的文本：

1. **性格特征**：基于对话中表现出的言行，描述大五人格特征（外向/宜人/尽责/神经质/开放）
2. **语言风格**：句式长短、用词特点、语气、标点习惯、网络用语程度 — 必须与上述消息长度统计数据一致
3. **兴趣爱好**：从对话话题中总结的具体兴趣
4. **聊天习惯**：消息长度偏好（必须引用上面的统计数据）、回复习惯、表情使用
5. **情绪表达**：情绪基调与表达方式

**关键规则**：
- 上面的硬数据是事实，画像中的所有量化描述必须与之一致
- 如果统计显示均值 {len_d.get('mean', '?')} 字、中位数 {len_d.get('median', '?')} 字，就如实写，不要写成"喜欢写长篇消息"
- 用中文、具体、可操作，避免"看起来"、"似乎"等模糊措辞
- 保留人物特有的口头禅和语言习惯"""

        return self._ask_llm(
            "你是一位专业的心理学和行为分析专家。请严格基于提供的统计数据生成人物画像，切勿编造与数据矛盾的描述。",
            prompt,
        )

    def save_persona(self, persona_text: str, target_name: str, output_dir: str = "role"):
        out_dir = Path(output_dir)
        out_dir.mkdir(exist_ok=True)

        safe_name = re.sub(r'[<>:"/\\|?*]', '_', target_name)
        filename = f"人设_{safe_name}.txt"
        filepath = out_dir / filename

        header = f"# {target_name} 的人物画像\n"
        header += f"# 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        header += f"# 数据来源：{self.json_path.name}\n"
        header += "#" + "=" * 48 + "\n\n"

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(header + persona_text)

        return str(filepath)

