#!/usr/bin/env python3
"""
Ops-Whisper 命令执行器
执行经过安全审计的 shell 命令
"""

import subprocess
import shlex
import re


class Executor:
    """执行 shell 命令"""

    def __init__(self):
        pass

    def execute(self, command, timeout=30):
        """执行命令，返回结果"""
        try:
            # 使用 shell=False + split 避免命令注入
            # 但允许管道、重定向的命令通过 sh -c
            if '|' in command or '&&' in command or '>' in command or ';' in command:
                result = subprocess.run(
                    ['sh', '-c', command],
                    capture_output=True,
                    text=True,
                    timeout=timeout
                )
            else:
                parts = shlex.split(command)
                if not parts:
                    return self._fail('空命令')
                result = subprocess.run(
                    parts,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    check=False
                )

            if result.returncode == 0:
                return self._ok(result.stdout)
            else:
                stderr = result.stderr.strip()
                if not stderr and not result.stdout.strip():
                    return self._fail(f'命令执行失败 (返回码: {result.returncode})')
                return self._ok(result.stdout, stderr=stderr)

        except subprocess.TimeoutExpired:
            return self._fail('命令执行超时')
        except FileNotFoundError:
            return self._fail('命令不存在')
        except Exception as e:
            return self._fail(f'执行错误: {str(e)}')

    def _ok(self, stdout, stderr=None):
        return {
            'success': True,
            'stdout': stdout,
            'stderr': stderr or '',
            'data': stdout,
        }

    def _fail(self, message):
        return {
            'success': False,
            'stdout': '',
            'stderr': message,
            'data': None,
            'message': message,
        }