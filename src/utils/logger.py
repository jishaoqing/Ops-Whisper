#!/usr/bin/env python3
import logging
import os
from datetime import datetime

class Logger:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        log_dir = os.path.expanduser('~/.ops-whisper/logs')
        os.makedirs(log_dir, exist_ok=True)
        
        log_file = os.path.join(log_dir, f'ops-whisper-{datetime.now().strftime("%Y%m%d")}.log')
        
        self.logger = logging.getLogger('ops-whisper')
        self.logger.setLevel(logging.INFO)
        
        if not self.logger.handlers:
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(logging.INFO)
            
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.WARNING)
            
            formatter = logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            
            self.logger.addHandler(file_handler)
            self.logger.addHandler(console_handler)
        
        self._initialized = True
    
    def log_operation(self, user_input, intent, result, risk_level='low'):
        self.logger.info(f"操作: {user_input}")
        self.logger.info(f"意图类型: {intent.get('type')}, 动作: {intent.get('action')}")
        self.logger.info(f"风险级别: {risk_level}")
        self.logger.info(f"执行结果: {'成功' if result.get('success') else '失败'}")
        if not result.get('success'):
            self.logger.warning(f"错误信息: {result.get('message')}")
    
    def log_risk_blocked(self, user_input, risk_info):
        self.logger.warning(f"高风险操作被拦截: {user_input}")
        self.logger.warning(f"风险原因: {risk_info.get('reasons')}")
    
    def log_error(self, error_message):
        self.logger.error(f"系统错误: {error_message}")

logger = Logger()