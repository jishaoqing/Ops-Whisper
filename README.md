# Ops-Whisper 设计说明文档

> LLM 驱动的 Linux 智能运维助手 - 将自然语言转换为安全的 shell 命令

## 概述

Ops-Whisper 是一个智能运维代理，能够理解用户的自然语言指令，将其转换为安全的 shell 命令并执行。核心设计理念是**让运维更简单、更安全**。

---

## 架构设计



### 整体架构

```mermaid
flowchart TD
    A["用户输入<br/>'查看磁盘使用情况'"] --> B["ops_whisper.py<br/>入口与模式选择"]
    B --> C["CLI 模式<br/>纯文本交互"]
    B --> D["TUI 模式<br/>Rich富文本"]
    C --> E["OpsWhisperAgent<br/>核心协调器"]
    D --> E
    E --> F1["IntentParser<br/>意图解析"]
    E --> F2["RiskDetector<br/>风险检测"]
    E --> F3["Executor<br/>命令执行"]
    E --> F4["FeedbackGenerator<br/>响应生成"]
    F1 -.-> G["LLM (Ollama)<br/>意图理解与命令生成"]
```

### 模块职责

| 模块       | 文件                        | 职责                          |
| ---------- | --------------------------- | ----------------------------- |
| 入口       | `ops_whisper.py`            | CLI/TUI 模式选择，程序入口    |
| 核心协调   | `src/core/cli.py`           | 串联各组件，流程控制          |
| 意图解析   | `src/core/intent_parser.py` | LLM 解析自然语言 → shell 命令 |
| 风险检测   | `src/core/risk_detector.py` | 三级安全审计                  |
| 命令执行   | `src/core/executor.py`      | Shell 命令执行，超时控制      |
| 响应生成   | `src/core/feedback.py`      | 自然语言反馈                  |
| LLM 客户端 | `src/llm/ollama.py`         | Ollama API 封装               |
| CLI 界面   | `src/ui/cli.py`             | 纯文本交互                    |
| TUI 界面   | `src/ui/tui.py`             | Rich 富文本界面               |

---

## 能力实现进度

### 已实现功能

| 能力         | 状态   | 说明                       |
| ------------ | ------ | -------------------------- |
| 自然语言理解 | ✅ 完整 | LLM 驱动，支持各类运维指令 |
| 意图解析     | ✅ 完整 | 上下文感知，支持对话历史   |
| 安全审计     | ✅ 完整 | 三级风险评估 (低/中/高)    |
| 命令执行     | ✅ 完整 | 超时控制，错误处理         |
| 进度显示     | ✅ 完整 | Rich 状态动画              |
| 人性化输出   | ✅ 完整 | 彩色面板，智能截断         |
| 对话历史     | ✅ 完整 | 保留最近 10 轮对话         |
| 系统上下文   | ✅ 完整 | 主机名、用户、目录等信息   |

---

## 行为设计逻辑

### 意图解析算法

```mermaid
flowchart TD
    A[用户自然语言] --> B[构建上下文信息<br/>系统信息 + 对话历史 + 上次命令]
    B --> C[LLM 生成命令<br/>System Prompt]

    C --> D{JSON 解析成功}
    D -->|是| E[返回命令 + 描述]
    D -->|否| F[返回建议命令]
```

#### System Prompt 设计要点

1. **明确角色**: Linux 运维专家
2. **限制命令范围**: 安全只读命令为主
3. **严格输出格式**: 强制 JSON
4. **示例引导**: 3-5 个典型示例

### 风险检测算法

```mermaid
flowchart TD
    A[shell 命令] --> B{白名单检查}
    B -->|安全只读命令| C[LOW 直接执行]
    B -->|否| D{高危检查<br/>rm -rf /}
    D -->|是| E[HIGH 直接拦截]
    D -->|否| F{中风险检查<br/>rm, chmod}
    F -->|是| G[MEDIUM 确认后执行]
    F -->|否| H[LOW 直接执行]
```

### 设计取舍

#### 1. 为什么选择 Ollama 本地 LLM？

| 方案        | 优点                       | 缺点           |
| ----------- | -------------------------- | -------------- |
| Ollama 本地 | 隐私安全，无需网络，响应快 | 需要本地部署   |
| OpenAI API  | 能力强，模型多             | 隐私问题，成本 |
| 规则引擎    | 简单可控                   | 能力有限       |

**取舍**: 隐私安全优先，选择 Ollama 本地部署

#### 2. 为什么三级风险评估而非二级？

| 方案             | 优点           | 缺点               |
| ---------------- | -------------- | ------------------ |
| 二级 (安全/危险) | 简单           | 过于严格，容易误伤 |
| 三级 (低/中/高)  | 平衡安全与便利 | 实现稍复杂         |

**取舍**: 安全与便利平衡，三级评估

#### 3. 为什么截断输出？

- 防止刷屏
- 节约 token
- 减少 LLM 幻觉

**默认**: 截断至 800 字符，提供重定向提示

---

## 安全机制

### 风险等级

| 等级   | 行为     | 命令示例                               |
| ------ | -------- | -------------------------------------- |
| LOW    | 直接执行 | `df -h`, `ps aux`, `free -h`           |
| MEDIUM | 二次确认 | `rm`, `chmod 777`, `systemctl restart` |
| HIGH   | 直接拒绝 | `rm -rf /`, `dd if=`, `iptables -F`    |

### 白名单机制

- 安全只读命令白名单：`df`, `free`, `ps`, `ls`, `cat`, `grep` 等
- 模式匹配：正则表达式识别危险操作

---

## 使用方法

### 安装依赖

```bash
pip install -r requirements.txt
```

### 启动 Ollama

```bash
ollama run llama3.2
```

### 运行程序

```bash
# TUI 模式 (默认)
python ops_whisper.py

# CLI 模式
python ops_whisper.py cli

# 帮助
python ops_whisper.py --help
```

### 测试用例

```bash
python test_cases.py
```

---

## 示例对话

```
> 查看磁盘使用情况
✓ 查看磁盘使用情况
▸ df -h

输出:
Filesystem      Size  Used Avail Use% Mounted on
/dev/sda       100G   45G   55G  45% /
none            4G      0    4G   0% /tmp
...

> 查找 python 进程
✓ 查找 python 进程
▸ ps aux | grep python

输出:
root     12345  0.2%   2.1G     0.1%  python3 main.py
```

---

## 项目结构

```
ops-whisper/
├── ops_whisper.py          # 主入口
├── requirements.txt     # 依赖
├── build.spec            # 构建配置
├── build.sh              # 构建脚本
│
├── src/
│   ├── core/             # 核心业务
│   │   ├── __init__.py
│   │   ├── cli.py        # Agent 协调器
│   │   ├── executor.py   # 命令执行器
│   │   ├── intent_parser.py  # 意图解析
│   │   ├── risk_detector.py   # 风险检测
│   │   ├── feedback.py  # 响应生成
│   │   └── templates.py # 任务模板
│   │
│   ├── llm/             # LLM 集成
│   │   ├── __init__.py
│   │   └── ollama.py    # Ollama 客户端
│   │
│   ├── ui/              # 用户界面
│   │   ├── __init__.py
│   │   ├── cli.py       # CLI 模式
│   │   └── tui.py       # TUI 模式
│   │
│   └── utils/           # 工具
│       ├── __init__.py
│       └── logger.py    # 日志
```

---

## 性能指标

| 指标         | 数值     |
| ------------ | -------- |
| 测试通过率   | 100%     |
| 命令执行超时 | 30s      |
| 输出截断     | 800 字符 |
| 对话历史     | 10 轮    |