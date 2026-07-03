#!/usr/bin/env python3
"""
Ops-Whisper 意图解析器
LLM 将自然语言转换为 shell 命令
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from src.llm import get_client
    llm_client = get_client()
    LLM_AVAILABLE = llm_client.is_available()
except:
    llm_client = None
    LLM_AVAILABLE = False


class IntentParser:
    """LLM 驱动的意图解析器：自然语言 → shell 命令"""

    def __init__(self):
        self.client = llm_client
        self.available = LLM_AVAILABLE

    def parse(self, user_input, context=None):
        """
        返回: {
            'command': 'df -h',
            'description': '查看磁盘使用情况',
            'raw_input': '...'
        }
        或 None（无法解析）
        """
        if self.available and self.client:
            result = self.client.generate_command(user_input, context)
            if result:
                return {
                    'command': result.get('command'),
                    'description': result.get('description', ''),
                    'raw_input': user_input,
                    'llm_generated': True
                }

        return {
            'command': None,
            'description': '无法解析指令，请尝试更清晰的描述',
            'raw_input': user_input,
            'llm_generated': False
        }

    def suggest(self, user_input):
        """建议可能的命令"""
        if self.available and self.client:
            return self.client.suggest_command(user_input)
        return {"suggestions": []}