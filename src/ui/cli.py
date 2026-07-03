#!/usr/bin/env python3
"""Ops-Whisper CLI UI"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core import OpsWhisperAgent

CONFIRM_YES = {'yes', 'y', '是', '确认', 'continue', 'ok'}
CONFIRM_NO = {'no', 'n', '否', '取消', 'cancel'}


def main():
    agent = OpsWhisperAgent()
    
    print("=" * 60)
    print("  Ops-Whisper 智能运维助手")
    print("  LLM 驱动 · 安全审计 · 自然语言交互")
    print("=" * 60)
    print()
    print("输入 exit/quit 退出")
    print("-" * 60)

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
            print(f"\n{response['message']}")
            pending = user_input
            print("\n请输入 yes/是 确认，或 no/否 取消")

        elif response['type'] == 'blocked':
            print(f"\n{response['message']}")
            if response.get('reasons'):
                print(f"原因: {', '.join(response['reasons'])}")

        elif response['type'] == 'unclear':
            print(f"\n⚠️  {response['message']}")
            if response.get('suggestions'):
                print("建议:")
                for s in response['suggestions']:
                    print(f"  - {s}")

        else:
            print(f"\n{response['message']}")


if __name__ == '__main__':
    main()