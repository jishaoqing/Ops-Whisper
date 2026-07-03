#!/usr/bin/env python3
"""Ops-Whisper Entry Point"""
import sys
import os

def main():
    mode = None
    
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
        if mode == '--help' or mode == '-h':
            print("""
Ops-Whisper 智能运维助手

用法: ops-whisper [模式]

模式:
  cli     CLI 模式 (纯文本)
  tui     TUI 模式 (富文本，默认)
  tui 模式需要 rich 库支持
""")
            return
    
    if mode == 'cli':
        from src.ui.cli import main as cli_main
        cli_main()
        return
    
    # 默认 TUI
    try:
        from src.ui.tui import main as tui_main
        tui_main()
    except ImportError as e:
        from src.ui.cli import main as cli_main
        cli_main()

if __name__ == '__main__':
    main()