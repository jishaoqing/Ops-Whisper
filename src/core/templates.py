#!/usr/bin/env python3

class TaskTemplates:
    """常用运维任务模板"""

    templates = {
        '系统健康检查': {
            'steps': [
                {'type': 'disk', 'action': 'query'},
                {'type': 'process', 'action': 'query'},
                {'type': 'system', 'action': 'query'},
                {'type': 'hardware', 'action': 'query'},
            ],
            'description': '检查系统磁盘、进程、硬件状态'
        },
        '安全扫描': {
            'steps': [
                {'type': 'process', 'action': 'query', 'params': {}},
                {'type': 'user', 'action': 'query'},
            ],
            'description': '检查异常进程和用户'
        },
        '资源监控': {
            'steps': [
                {'type': 'disk', 'action': 'query'},
                {'type': 'hardware', 'action': 'query'},
            ],
            'description': '监控磁盘和内存使用'
        },
    }

    @classmethod
    def get_templates(cls):
        return list(cls.templates.keys())

    @classmethod
    def get_template(cls, name):
        return cls.templates.get(name)

    @classmethod
    def match(cls, user_input):
        for name, template in cls.templates.items():
            if name in user_input or template['description'] in user_input:
                return template
        return None