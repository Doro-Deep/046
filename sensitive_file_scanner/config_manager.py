# -*- coding: utf-8 -*-
"""
配置管理模块
负责读取、解析和管理配置文件，提供统一的配置访问接口。

功能：
- 加载YAML配置文件
- 提供默认配置
- 验证配置项的有效性
- 支持配置项的动态访问
"""

import os
import re
from typing import Any, Dict, List, Optional
from pathlib import Path

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


class ConfigManager:
    """
    配置管理器类
    负责加载、解析和管理配置文件，提供统一的配置访问接口。
    """

    # 默认配置
    DEFAULT_CONFIG = {
        "scan": {
            "scan_paths": [],
            "scan_depth": -1,
            "file_types": [
                ".txt", ".csv", ".json", ".xml", ".html", ".md",
                ".docx", ".docm", ".xlsx", ".xlsm", ".pptx", ".pptm", ".pdf"
            ],
            "max_file_size": 50,  # MB
            "ignore_dirs": [
                ".git", ".svn", ".idea", ".vscode", "__pycache__",
                "node_modules", "venv", ".venv", "env", "dist", "build", "target"
            ]
        },
        "sensitive_rules": {
            "phone": {
                "enabled": True,
                "name": "手机号",
                "pattern": r'(?:\+?86)?1[3-9]\d{9}',
                "mask_method": "mask",
                "mask_pattern": "${1}****${2}",
                "mask_regex": r'(\d{3})\d{4}(\d{4})',
                "replace_text": "[手机号已脱敏]"
            },
            "id_card": {
                "enabled": True,
                "name": "身份证号",
                "pattern": r'\b[1-9]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx]\b',
                "mask_method": "mask",
                "mask_pattern": "${1}********${2}",
                "mask_regex": r'(\d{6})\d{8}(\d{3}[\dXx])',
                "replace_text": "[身份证号已脱敏]"
            },
            "bank_card": {
                "enabled": True,
                "name": "银行卡号",
                "pattern": r'\b\d{16,19}\b',
                "mask_method": "mask",
                "mask_pattern": "${1}********${2}",
                "mask_regex": r'(\d{4})\d{8,11}(\d{4})',
                "replace_text": "[银行卡号已脱敏]"
            },
            "email": {
                "enabled": True,
                "name": "邮箱地址",
                "pattern": r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
                "mask_method": "mask",
                "mask_pattern": "${1}***@${2}",
                "mask_regex": r'([a-zA-Z0-9._%+-]{2})[a-zA-Z0-9._%+-]*@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
                "replace_text": "[邮箱地址已脱敏]"
            }
        },
        "whitelist": {
            "files": [],
            "dirs": [],
            "content": [],
            "patterns": []
        },
        "mask": {
            "auto_save": True,
            "output_dir": "",
            "backup_original": True,
            "backup_suffix": ".backup"
        },
        "report": {
            "enabled": True,
            "formats": ["txt", "json"],
            "output_dir": "./reports",
            "filename_prefix": "scan_report",
            "include_details": True
        }
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路径，如果为None则使用默认配置
        """
        self.config_path = config_path
        self.config = self._load_config()
        self._validate_config()

    def _load_config(self) -> Dict[str, Any]:
        """
        加载配置文件

        Returns:
            配置字典
        """
        # 从默认配置开始
        config = self._deep_copy(self.DEFAULT_CONFIG)

        # 如果指定了配置文件路径，则加载并合并
        if self.config_path and os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    if YAML_AVAILABLE:
                        user_config = yaml.safe_load(f)
                        if user_config:
                            self._merge_config(config, user_config)
                    else:
                        print("警告：PyYAML库未安装，无法读取YAML配置文件，将使用默认配置。")
            except Exception as e:
                print(f"警告：读取配置文件失败: {e}，将使用默认配置。")

        return config

    def _merge_config(self, base: Dict[str, Any], override: Dict[str, Any]) -> None:
        """
        合并两个配置字典，override会覆盖base中的值

        Args:
            base: 基础配置字典
            override: 覆盖配置字典
        """
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value

    def _deep_copy(self, obj: Any) -> Any:
        """
        深拷贝对象

        Args:
            obj: 要拷贝的对象

        Returns:
            拷贝后的对象
        """
        import copy
        return copy.deepcopy(obj)

    def _validate_config(self) -> None:
        """
        验证配置项的有效性
        """
        # 验证扫描配置
        scan_config = self.config.get("scan", {})
        max_file_size = scan_config.get("max_file_size", 50)
        if not isinstance(max_file_size, (int, float)) or max_file_size <= 0:
            scan_config["max_file_size"] = 50

        scan_depth = scan_config.get("scan_depth", -1)
        if not isinstance(scan_depth, int):
            scan_config["scan_depth"] = -1

        # 验证敏感规则配置
        rules_config = self.config.get("sensitive_rules", {})
        for rule_name, rule_config in rules_config.items():
            if not isinstance(rule_config, dict):
                continue

            # 验证正则表达式
            pattern = rule_config.get("pattern")
            if pattern:
                try:
                    re.compile(pattern)
                except re.error:
                    print(f"警告：规则 '{rule_name}' 的正则表达式无效，将禁用此规则。")
                    rule_config["enabled"] = False

            # 验证打码正则
            mask_regex = rule_config.get("mask_regex")
            if mask_regex:
                try:
                    re.compile(mask_regex)
                except re.error:
                    print(f"警告：规则 '{rule_name}' 的打码正则表达式无效。")

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置项

        Args:
            key: 配置项路径，使用点分隔，如 "scan.scan_depth"
            default: 默认值，如果配置项不存在则返回此值

        Returns:
            配置项的值
        """
        keys = key.split(".")
        value = self.config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def get_scan_config(self) -> Dict[str, Any]:
        """
        获取扫描配置

        Returns:
            扫描配置字典
        """
        return self.config.get("scan", {})

    def get_sensitive_rules(self) -> Dict[str, Dict[str, Any]]:
        """
        获取敏感信息检测规则

        Returns:
            敏感规则字典，只包含启用的规则
        """
        all_rules = self.config.get("sensitive_rules", {})
        enabled_rules = {}

        for rule_name, rule_config in all_rules.items():
            if rule_config.get("enabled", False):
                enabled_rules[rule_name] = rule_config

        return enabled_rules

    def get_whitelist_config(self) -> Dict[str, Any]:
        """
        获取白名单配置

        Returns:
            白名单配置字典
        """
        return self.config.get("whitelist", {})

    def get_mask_config(self) -> Dict[str, Any]:
        """
        获取脱敏配置

        Returns:
            脱敏配置字典
        """
        return self.config.get("mask", {})

    def get_report_config(self) -> Dict[str, Any]:
        """
        获取报告配置

        Returns:
            报告配置字典
        """
        return self.config.get("report", {})

    def is_file_in_whitelist(self, file_path: str) -> bool:
        """
        检查文件是否在白名单中

        Args:
            file_path: 文件路径

        Returns:
            是否在白名单中
        """
        whitelist = self.get_whitelist_config()
        file_path = str(Path(file_path).resolve())

        # 检查文件白名单
        for whitelist_file in whitelist.get("files", []):
            whitelist_file = str(Path(whitelist_file).resolve())
            if file_path == whitelist_file:
                return True

        # 检查目录白名单
        for whitelist_dir in whitelist.get("dirs", []):
            whitelist_dir = str(Path(whitelist_dir).resolve())
            if file_path.startswith(whitelist_dir + os.sep) or file_path == whitelist_dir:
                return True

        return False

    def is_content_in_whitelist(self, content: str) -> bool:
        """
        检查内容是否在白名单中

        Args:
            content: 内容字符串

        Returns:
            是否在白名单中
        """
        whitelist = self.get_whitelist_config()

        # 检查内容白名单
        for whitelist_content in whitelist.get("content", []):
            if whitelist_content in content:
                return True

        # 检查正则白名单
        for pattern in whitelist.get("patterns", []):
            try:
                if re.search(pattern, content):
                    return True
            except re.error:
                continue

        return False

    def get_all_file_types(self) -> List[str]:
        """
        获取所有支持的文件类型

        Returns:
            文件扩展名列表
        """
        return self.get("scan.file_types", [])

    def get_ignore_dirs(self) -> List[str]:
        """
        获取忽略的目录列表

        Returns:
            目录名列表
        """
        return self.get("scan.ignore_dirs", [])

    def get_max_file_size(self) -> int:
        """
        获取最大文件大小（MB）

        Returns:
            最大文件大小
        """
        return self.get("scan.max_file_size", 50)

    def get_scan_depth(self) -> int:
        """
        获取扫描深度

        Returns:
            扫描深度，-1表示无限深度
        """
        return self.get("scan.scan_depth", -1)
