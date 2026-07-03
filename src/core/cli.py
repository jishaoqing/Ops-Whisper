#!/usr/bin/env python3
"""
Ops-Whisper Agent
核心流程：LLM 解析意图 → 安全审计 → 执行命令
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.intent_parser import IntentParser
from src.core.executor import Executor
from src.core.risk_detector import RiskDetector
from src.llm import get_client

# 确认关键词
CONFIRM_YES = {'yes', 'y', '是', '确认', 'continue', 'ok', '好的'}
CONFIRM_NO = {'no', 'n', '否', '取消', 'cancel', '放弃'}


class OpsWhisperAgent:
    def __init__(self):
        self.parser = IntentParser()
        self.executor = Executor()
        self.detector = RiskDetector()
        self.llm_client = get_client()
        self.context = {}
        self._init_context()

    def _init_context(self):
        import platform
        import os
        self.context = {
            'system_info': {
                'os': platform.system(),
                'hostname': platform.node(),
                'user': os.environ.get('USER', os.environ.get('USERNAME', 'unknown')),
                'home': os.path.expanduser('~'),
                'cwd': os.getcwd(),
            },
            'conversation_history': [],
            'last_command': None,
            'last_output': None,
        }

    def process(self, user_input, confirmed=False):
        """
        核心处理流程：
        1. LLM 生成命令
        2. 安全审计
        3. 执行或询问确认
        """
        self.context['conversation_history'].append({
            'role': 'user',
            'content': user_input
        })
        if len(self.context['conversation_history']) > 10:
            self.context['conversation_history'] = self.context['conversation_history'][-10:]

        # 1. LLM 解析
        parsed = self.parser.parse(user_input, self.context)
        command = parsed.get('command')
        description = parsed.get('description', '')

        if not command:
            # 无法解析 → 返回建议
            suggestions = self.parser.suggest(user_input)
            return {
                'type': 'unclear',
                'message': parsed.get('description', '无法理解指令'),
                'suggestions': suggestions.get('suggestions', []),
                'raw_input': user_input
            }

        # 2. 安全审计
        audit = self.detector.audit(command)

        # 高风险 → 直接拒绝
        if audit['blocked']:
            return self._block_response(audit, parsed)

        # 中风险 → 询问确认（未确认时）
        if audit['confirm_required'] and not confirmed:
            return self._confirm_response(audit, parsed)

        # 3. 执行命令
        result = self.executor.execute(command)

        # 更新上下文
        self.context['last_command'] = command
        if result.get('stdout'):
            self.context['last_output'] = result['stdout'][:500]

        self.context['conversation_history'].append({
            'role': 'assistant',
            'content': command,
            'description': parsed.get('description', '')
        })
        if len(self.context['conversation_history']) > 10:
            self.context['conversation_history'] = self.context['conversation_history'][-10:]

        return self._success_response(result, parsed, audit)

    def _block_response(self, audit, parsed):
        return {
            'type': 'blocked',
            'level': 'high',
            'command': audit['command'],
            'reasons': audit['reasons'],
            'message': f'⚠️ 高风险命令已拦截: {audit["command"]}',
            'raw_input': parsed.get('raw_input')
        }

    def _confirm_response(self, audit, parsed):
        return {
            'type': 'confirmation_required',
            'level': 'medium',
            'command': audit['command'],
            'reasons': audit['reasons'],
            'message': f'⚠️ 中风险命令，需确认:\n  命令: {audit["command"]}\n  原因: {", ".join(audit["reasons"])}',
            'raw_input': parsed.get('raw_input')
        }

    def _success_response(self, result, parsed, audit):
        output = result.get('stdout', '').strip()
        return {
            'type': 'success',
            'level': audit['level'],
            'command': audit['command'],
            'description': parsed.get('description', ''),
            'stdout': output,
            'stderr': result.get('stderr', ''),
            'success': result['success'],
            'message': f'✓ 执行成功\n{output}' if output else '✓ 执行成功（无输出）',
            'raw_input': parsed.get('raw_input')
        }


def main():
    agent = OpsWhisperAgent()

    # 打印欢迎
    print("=" * 60)
    print("  Ops-Whisper 智能运维助手")
    print("  LLM 驱动 · 安全审计 · 自然语言交互")
    print("=" * 60)
    print()
    print("输入 exit/quit 退出")
    print("-" * 60)

    if not agent.llm_client.is_available():
        print("⚠️  警告: Ollama LLM 服务未连接，意图解析功能受限")
        print("   请确保: ollama run llama3.2")
        print()

    pending = None

    while True:
        try:
            user_input = input("\n> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n再见!")
            break

        if not user_input:
            continue

        lower = user_input.lower()
        if lower in {'exit', 'quit', '退出'}:
            print("再见!")
            break

        # 处理待确认命令
        if pending:
            if lower in CONFIRM_YES:
                response = agent.process(pending, confirmed=True)
                pending = None
            elif lower in CONFIRM_NO:
                print("已取消")
                pending = None
                continue
            else:
                print("请输入 yes/是 确认，或 no/否 取消")
                continue
        else:
            response = agent.process(user_input)

        # 处理响应
        if response['type'] == 'confirmation_required':
            print(f"\n⚠️  {response['message']}")
            pending = user_input
            print("\n请输入 yes/是 确认，或 no/否 取消")

        elif response['type'] == 'blocked':
            print(f"\n✗ 命令已拦截: {response['message']}")
            if response.get('reasons'):
                print("原因:")
                for reason in response['reasons']:
                    print(f"  - {reason}")

        elif response['type'] == 'unclear':
            print(f"\n⚠️  {response['message']}")
            if response.get('suggestions'):
                print("\n您可能想执行:")
                for s in response['suggestions']:
                    print(f"  → {s}")

        else:
            desc = response.get('description', '') or response.get('command', '')
            print(f"\n✓ {desc}")
            print(f"▸ {response.get('command', '')}")
            
            if response.get('stdout'):
                stdout = response['stdout'].strip()
                output_len = len(stdout)
                print(f"\n--- 输出 ({output_len} 字符) ---")
                if output_len > 500:
                    print(stdout[:500])
                    print(f"... (输出过长，已截断. 完整约 {output_len} 字符)")
                    print(f"提示: 使用 {response.get('command', '')} > ~/output.txt 保存完整输出")
                else:
                    print(stdout)


if __name__ == '__main__':
    main()