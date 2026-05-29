# -*- coding: utf-8 -*-
"""统一 LLM 客户端 — 支持 Ollama 本地模型 / DeepSeek API"""

import os
import ollama
from openai import OpenAI

# 默认配置
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"

# 当前使用的 provider: "ollama" 或 "deepseek"
# 有 API key 就默认用 deepseek，否则 ollama
PROVIDER = "deepseek" if DEEPSEEK_API_KEY else "ollama"

# 各 provider 的模型名
MODEL_MAP = {
    "ollama": "llama3.2:3b",
    "deepseek": "deepseek-chat",
}


def get_provider() -> str:
    return PROVIDER


def set_provider(provider: str):
    global PROVIDER
    if provider in ("ollama", "deepseek"):
        PROVIDER = provider


def set_api_key(key: str):
    global DEEPSEEK_API_KEY
    DEEPSEEK_API_KEY = key


def get_model() -> str:
    return MODEL_MAP[PROVIDER]


def chat(messages: list, model: str = None) -> str:
    """发送消息列表，返回 LLM 回复文本。自动根据 provider 选择后端。"""
    if model is None:
        model = MODEL_MAP[PROVIDER]

    if PROVIDER == "deepseek":
        if not DEEPSEEK_API_KEY:
            raise RuntimeError("DeepSeek API Key 未设置，请在首页填入或设置环境变量 DEEPSEEK_API_KEY")
        client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,
            max_tokens=2048,
        )
        return response.choices[0].message.content.strip()
    else:
        response = ollama.chat(model=model, messages=messages)
        return response.message.content.strip()
