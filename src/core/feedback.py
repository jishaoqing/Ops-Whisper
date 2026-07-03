#!/usr/bin/env python3

class FeedbackGenerator:
    def __init__(self):
        pass
    
    def generate_response(self, result, intent):
        if result['success']:
            response = f"✓ {result['message']}\n"
            
            if 'data' in result and result['data']:
                response += f"\n执行结果:\n{result['data']}\n"
            
            intent_type = intent['type']
            action = intent['action']
            
            if intent_type == 'disk' and action == 'query':
                response += "\n说明: 显示了各文件系统的磁盘使用情况，包括总容量、已用空间、可用空间和使用百分比。"
            elif intent_type == 'file' and action == 'query':
                response += "\n说明: 显示了匹配的文件列表及其详细信息。"
            elif intent_type == 'process' and action == 'query':
                response += "\n说明: 显示了进程或端口的状态信息。"
            elif intent_type == 'user' and action == 'create':
                response += "\n说明: 已创建新用户账号，系统会自动创建用户主目录。"
            elif intent_type == 'user' and action == 'delete':
                response += "\n说明: 已删除用户账号及其主目录。"
            elif intent_type == 'system' and action == 'query':
                response += "\n说明: 显示了系统内核版本、主机名等基本信息。"
            
            return response
        else:
            return f"✗ {result['message']}"
    
    def generate_risk_warning(self, risk_info, intent):
        risk_level = risk_info['level']
        reasons = risk_info['reasons']
        
        if risk_level == 'high':
            warning = "⚠️  高风险操作警告!\n\n"
            warning += "检测到以下风险:\n"
            for reason in reasons:
                warning += f"  - {reason}\n"
            warning += "\n为了系统安全，此操作已被阻止。\n"
            warning += "如需执行此操作，请联系系统管理员。"
            return warning
        elif risk_level == 'medium':
            warning = "⚠️  中风险操作提醒\n\n"
            warning += "检测到以下风险:\n"
            for reason in reasons:
                warning += f"  - {reason}\n"
            warning += "\n请确认您了解此操作的后果后再继续。"
            return warning
        else:
            return "操作安全，可以执行。"
