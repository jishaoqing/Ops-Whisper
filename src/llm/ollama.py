#!/usr/bin/env python3
"""
Ops-Whisper LLM Client
核心职责：让 LLM 理解自然语言，生成对应的 shell 命令
"""

import json
import requests
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class OllamaClient:
    def __init__(self, model='llama3.2', base_url='http://localhost:11434'):
        self.model = model
        self.base_url = base_url
        self.timeout = 30

    def is_available(self):
        try:
            response = requests.get(f'{self.base_url}/api/tags', timeout=5)
            return response.status_code == 200
        except:
            return False

    def chat(self, system_prompt, user_prompt):
        try:
            response = requests.post(
                f'{self.base_url}/api/chat',
                json={
                    'model': self.model,
                    'messages': [
                        {'role': 'system', 'content': system_prompt},
                        {'role': 'user', 'content': user_prompt}
                    ],
                    'stream': False
                },
                timeout=self.timeout
            )
            if response.status_code == 200:
                return response.json().get('message', {}).get('content', '')
            return None
        except Exception:
            return None

    def generate_command(self, user_input, context=None):
        """
        核心方法：将自然语言转换为 shell 命令
        返回: {"command": "...", "description": "..."} 或 None
        """
        context_info = self._build_context(context)

        system_prompt = f"""你是一个 Linux 运维专家。用户输入自然语言，你需要生成对应的单条 shell 命令。

## 规则
1. 只生成一条命令，不要多条
2. 命令必须安全可靠
3. 只使用常见命令：df, ls, ps, cat, grep, find, free, top, uname, wc, du, lsof, ss, netstat, id, whoami, hostname, uptime, arch, head, tail 等
4. 只做查询操作，不要生成删除/修改命令（删除和修改命令风险太高，由安全层处理）
5. 如果无法确定命令，返回 {{"command": null, "description": "无法理解指令"}}

## 上下文信息
{context_info}

## 输出格式（严格JSON，不要任何其他内容）
{{"command": "命令字符串或null", "description": "命令用途描述"}}

示例：
输入: 查看磁盘使用
输出: {{"command": "df -h", "description": "查看磁盘使用情况"}}
输入: 查找python进程
输出: {{"command": "ps aux | grep python", "description": "查找python进程"}}
输入: 查看端口8080
输出: {{"command": "ss -tlnp | grep 8080 || netstat -tlnp | grep 8080", "description": "查看8080端口占用情况"}}
输入: 查看用户列表
输出: {{"command": "cat /etc/passwd", "description": "查看系统用户列表"}}
输入: 你叫什么
输出: {{"command": null, "description": "无法理解指令"}}"""

        result = self.chat(system_prompt, user_input)
        if not result:
            return None

        # 提取 JSON
        return self._extract_json(result)

    def suggest_command(self, user_input):
        """
        建议可用的系统命令，帮助用户更好地表达
        """
        system_prompt = """你是一个 Linux 运维助手。用户可能想表达运维意图，但表达不清晰。
请给出 2-3 个可能的常用命令提示。

输出格式（严格JSON）：
{"suggestions": ["命令1", "命令2", ...]}

常用查询命令：
- 磁盘: df -h, du -sh *
- 内存: free -h
- CPU: top -bn1, lscpu
- 进程: ps aux, top
- 网络: ss -tlnp, netstat -tlnp
- 用户: cat /etc/passwd, who
- 文件: ls -lah, find . -name, cat
- 系统: uname -a, uptime, hostname, arch"""

        result = self.chat(system_prompt, user_input)
        if not result:
            return {"suggestions": []}

        parsed = self._extract_json(result)
        return parsed if parsed else {"suggestions": []}

    def _build_context(self, context):
        """构建上下文信息"""
        if not context:
            return "无上下文"

        parts = []
        
        if context.get('system_info'):
            info = context['system_info']
            parts.append(f"系统信息: {info['os']} | 主机: {info['hostname']} | 用户: {info['user']} | 目录: {info['cwd']}")
        
        if context.get('conversation_history'):
            history = []
            for msg in context['conversation_history'][-5:]:
                role = msg.get('role', 'user')
                if role == 'user':
                    history.append(f"用户: {msg.get('content', '')}")
                else:
                    history.append(f"助手: {msg.get('content', '')} ({msg.get('description', '')})")
            parts.append("最近对话:\n" + '\n'.join(history))
        
        if context.get('last_command'):
            parts.append(f"上次命令: {context['last_command']}")
        if context.get('last_output'):
            output = str(context['last_output'])[:200]
            parts.append(f"上次输出:\n{output}")

        return '\n\n'.join(parts) if parts else "无上下文"

    def _extract_json(self, text):
        """从 LLM 输出中提取 JSON"""
        text = text.strip()

        # 尝试直接解析
        try:
            return json.loads(text)
        except:
            pass

        # 尝试从代码块中提取
        import re
        match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass

        # 尝试更宽松的匹配
        try:
            start = text.find('{')
            end = text.rfind('}')
            if start != -1 and end != -1:
                return json.loads(text[start:end + 1])
        except:
            pass

        return None


# 单例
llm_client = None


def get_client():
    global llm_client
    if llm_client is None:
        llm_client = OllamaClient()
    return llm_client