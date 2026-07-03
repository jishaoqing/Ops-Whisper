#!/usr/bin/env python3
"""
Ops-Whisper 风险检测器
核心职责：审计 LLM 生成的 shell 命令
- 高风险：直接拒绝
- 中风险：返回确认
- 低风险：放行
"""

import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class RiskLevel:
    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'


# 中风险命令模式（需确认）
MEDIUM_RISK_PATTERNS = [
    (r'^rm\s+', '删除文件/目录'),
    (r'^del\s+', '删除操作'),
    (r'^mv\s+', '移动/重命名'),
    (r'^cp\s+', '复制文件'),
    (r'^mkdir\s+', '创建目录'),
    (r'^touch\s+', '创建文件'),
    (r'^tee\s+', '写入文件'),
    (r'^echo\s+.*>', '重定向写入'),
    (r'^sed\s+-i', '直接修改文件'),
    (r'^curl.*-X\s+(POST|PUT|DELETE)', 'HTTP写入操作'),
    (r'^wget.*-O', '下载并写入'),
    (r'^scp\s+', '远程复制'),
    (r'^ssh\s+.*-i', 'SSH密钥登录'),
    (r'^chmod\s+777', '777权限'),
    (r'^chmod\s+000', '移除所有权限'),
    (r'^chown\s+', '修改所有者'),
    (r'^pkill\s+', '终止进程'),
    (r'^killall\s+', '批量终止进程'),
    (r'^systemctl\s+(start|restart|enable|disable)', '服务管理'),
    (r'^reboot', '重启系统'),
    (r'^shutdown', '关机'),
    (r'^sudo\s+rm', 'sudo删除'),
    (r'^sudo\s+.*--no-preserve-root', '危险sudo操作'),
]

# 安全只读命令白名单
SAFE_READ_BASES = [
    'df', 'free', 'ps', 'ls', 'cat', 'head', 'tail', 'less',
    'more', 'find', 'grep', 'egrep', 'fgrep', 'wc', 'du',
    'uname', 'hostname', 'arch', 'uptime', 'ss', 'netstat',
    'lsof', 'id', 'whoami', 'who', 'w', 'date', 'cal',
    'dmesg', 'lsblk', 'blkid', 'mount', 'getent', 'sort',
    'uniq', 'cut', 'tr', 'rev', 'tree',
]


class RiskDetector:
    """安全审计器：审计 shell 命令，返回风险等级"""

    def __init__(self):
        self.medium_risk = MEDIUM_RISK_PATTERNS
        self.safe_bases = SAFE_READ_BASES

    def audit(self, command, user_input=None):
        """审计 shell 命令"""
        if not command:
            return self._result(RiskLevel.LOW, [], False, False, command)

        command = str(command).strip()
        reasons = []
        level = RiskLevel.LOW

        # 0. 白名单：安全只读命令直接放行
        if self._is_safe(command):
            return self._result(RiskLevel.LOW, ['安全只读命令'], False, False, command)

        # 1. 高危命令检查
        # rm -rf / 或 rm -rf /* （递归删除根目录）
        if re.match(r'^rm\s+-rf\s+/\s*$', command) or \
           re.match(r'^rm\s+-rf\s+/\*', command) or \
           re.match(r'^rm\s+-rf\s+/\.[^/]', command):
            level = RiskLevel.HIGH
            reasons.append('高危命令: 递归删除根目录')

        # 其他危险前缀
        elif command.startswith('dd if=') or command.startswith('mkfs') or \
             command.startswith('fdisk') or command.startswith('parted'):
            level = RiskLevel.HIGH
            reasons.append('高危命令: 危险磁盘操作')

        elif command.startswith('iptables -F') or command.startswith('iptables -X') or \
             command.startswith('iptables -Z'):
            level = RiskLevel.HIGH
            reasons.append('高危命令: 清除防火墙规则')

        elif command.startswith('ufw disable') or command.startswith('reboot') or \
             command.startswith('shutdown') or command.startswith('init 0') or \
             command.startswith('init 6') or command.startswith('poweroff'):
            level = RiskLevel.HIGH
            reasons.append('高危命令: 系统控制命令')

        elif command.startswith('userdel') or command.startswith('deluser'):
            level = RiskLevel.HIGH
            reasons.append('高危命令: 删除系统用户')

        # 2. 中风险检查
        if level != RiskLevel.HIGH:
            for pattern, desc in self.medium_risk:
                if re.search(pattern, command):
                    level = RiskLevel.MEDIUM
                    reasons.append(f'中风险操作: {desc}')
                    break

        # 3. rm -rf 具体路径 = 中风险
        if level != RiskLevel.HIGH and re.search(r'rm\s+-rf?\s+', command):
            level = RiskLevel.MEDIUM
            reasons.append('递归删除操作')

        return self._result(level, reasons, level == RiskLevel.HIGH,
                           level == RiskLevel.MEDIUM, command)

    def _result(self, level, reasons, blocked, confirm_required, command):
        return {
            'level': level, 'reasons': reasons,
            'blocked': blocked, 'confirm_required': confirm_required,
            'command': command
        }

    def _is_safe(self, command):
        """检查是否为安全只读命令"""
        if not command:
            return False
        parts = command.split()
        if not parts:
            return False
        base = parts[0]

        # 完整安全命令白名单
        safe_full = {
            'df -h', 'df -T', 'df', 'free -h', 'free', 'top', 'htop',
            'ps aux', 'ps -ef', 'ps', 'ls', 'ls -lah', 'ls -la', 'ls -l',
            'cat /etc/passwd', 'cat /etc/hosts', 'cat /etc/fstab',
            'head', 'tail', 'less', 'more',
            'find .', 'find /', 'locate',
            'grep', 'egrep', 'fgrep', 'wc -l', 'wc',
            'du -sh', 'du -h', 'du -sh *',
            'uname -a', 'uname', 'hostname', 'arch', 'uptime',
            'ss -tlnp', 'ss -ulnp', 'netstat -tlnp', 'netstat',
            'lsof -i', 'lsof', 'id', 'whoami', 'who', 'w',
            'date', 'cal', 'dmesg | head', 'lsblk', 'blkid',
            'mount', 'df -i', 'cat /proc/meminfo', 'cat /proc/cpuinfo',
            'getent passwd', 'getent group',
        }
        if command in safe_full:
            return True

        # 安全基础命令
        if base in self.safe_bases:
            return True

        # sed 无 -i（模式匹配）
        if base == 'sed' and '-i' not in command:
            return True

        # awk 简单用法
        if base == 'awk' and not re.search(r'(print\s+["\']|\bprint\s+>|")', command):
            return True

        # 管道安全
        if '|' in command:
            return all(self._is_safe(p.strip()) for p in command.split('|'))

        # && 安全
        if '&&' in command:
            return all(self._is_safe(p.strip()) for p in command.split('&&'))

        return False

    def quick_check(self, command):
        """快速检查：True=安全可执行，False=危险"""
        r = self.audit(command)
        return not r['blocked']