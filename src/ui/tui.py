#!/usr/bin/env python3
"""Ops-Whisper TUI - Rich terminal UI"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn
from rich.live import Live
from rich.status import Status
from src.core import OpsWhisperAgent

console = Console()
CONFIRM_YES = {'yes', 'y', '是', '确认', 'continue', 'ok'}
CONFIRM_NO = {'no', 'n', '否', '取消', 'cancel'}


def main():
    agent = OpsWhisperAgent()

    console.clear()
    console.print(Panel(
        "[bold cyan]Ops-Whisper[/bold cyan] 智能运维助手\n"
        "[dim]LLM 驱动 · 安全审计 · 自然语言交互[/dim]",
        border_style="cyan",
        padding=(1, 2)
    ))

    if not agent.llm_client.is_available():
        console.print("[yellow]⚠️  Ollama LLM 服务未连接，部分功能可能受限[/yellow]")
        console.print("[dim]请确保: ollama run llama3.2[/dim]\n")
    else:
        console.print(f"[green]✓[/green] LLM 已连接 ({agent.llm_client.model})\n")

    console.print("[dim]输入 exit/quit 退出 · 输入 help 查看帮助[/dim]\n")

    pending = None

    while True:
        try:
            user_input = console.input("\n[bold green]>[/bold green] ").strip()
        except (KeyboardInterrupt, EOFError):
            import sys
            sys.stderr.write("\n再见!\n")
            break

        if not user_input:
            continue

        lower = user_input.lower()
        if lower in {'exit', 'quit', '退出'}:
            console.print("[yellow]再见![/yellow]")
            break

        if lower in {'help', '帮助'}:
            console.print(Panel(
                "[bold]基础功能[/bold]\n"
                "  磁盘查询 · 进程查看 · 端口扫描 · 用户列表\n"
                "  系统信息 · 硬件信息 · 网络连接\n\n"
                "[bold]示例[/bold]\n"
                "  查看磁盘使用情况\n"
                "  查找 python 进程\n"
                "  查看端口 8080\n"
                "  查看内存\n\n"
                "[bold]安全机制[/bold]\n"
                "  高风险 → 直接拒绝\n"
                "  中风险 → 二次确认\n"
                "  低风险 → 直接执行",
                title="帮助",
                border_style="green"
            ))
            continue

        # 处理待确认
        if pending:
            if lower in CONFIRM_YES:
                with console.status("[bold cyan]执行命令中...", spinner="dots") as status:
                    response = agent.process(pending, confirmed=True)
                pending = None
            elif lower in CONFIRM_NO:
                console.print("[yellow]已取消[/yellow]")
                pending = None
                continue
            else:
                console.print("[yellow]请输入 yes/是 确认，或 no/否 取消[/yellow]")
                continue
        else:
            with console.status("[bold cyan]正在解析指令...", spinner="dots") as status:
                response = agent.process(user_input)

            rtype = response['type']

            if rtype == 'confirmation_required':
                console.print(f"\n[yellow]⚠️  {response['message']}[/yellow]")
                pending = user_input

            elif rtype == 'blocked':
                console.print(Panel(
                    f"[bold red]✗ 命令已拦截[/bold red]\n\n"
                    f"[red]命令: {response.get('command', '')}[/red]\n\n"
                    f"[bold]原因:[/bold]",
                    title=" 安全警告 ",
                    border_style="red",
                    padding=(1, 2)
                ))
                if response.get('reasons'):
                    for reason in response['reasons']:
                        console.print(f"  [red]• {reason}[/red]")

            elif rtype == 'unclear':
                console.print(Panel(
                    f"[yellow]⚠️  {response['message']}[/yellow]\n\n"
                    f"[dim]请尝试更清晰地描述您要执行的操作[/dim]",
                    title=" 需要帮助 ",
                    border_style="yellow",
                    padding=(1, 2)
                ))
                if response.get('suggestions'):
                    console.print("\n[bold]您可能想执行:[/bold]")
                    for s in response['suggestions']:
                        console.print(f"  [cyan]→ {s}[/cyan]")

            else:
                cmd = response.get('command', '')
                desc = response.get('description', '') or cmd
                
                console.print(f"\n[green]✓[/green] [bold green]{desc}[/bold green]")
                console.print(f"[dim]▸ {cmd}[/dim]")
                
                if response.get('stdout'):
                    stdout = response['stdout'].strip()
                    output_len = len(stdout)
                    is_truncated = output_len > 800
                    if is_truncated:
                        stdout = stdout[:800] + '\n... (输出过长，已截断)'
                    
                    console.print(Panel(
                        f"[white]{stdout}[/white]",
                        title=f" 输出 ({output_len} 字符) ",
                        border_style="green",
                        padding=(1, 1)
                    ))
                    if is_truncated:
                        console.print(f"[dim]完整输出约 {output_len} 字符，需重定向查看: {cmd} > ~/output.txt[/dim]")


if __name__ == '__main__':
    main()