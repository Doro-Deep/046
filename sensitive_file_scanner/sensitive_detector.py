# -*- coding: utf-8 -*-
"""
敏感信息识别模块
负责检测文本中的敏感信息，如手机号、身份证号、银行卡号等。

功能：
- 基于正则表达式检测多种类型的敏感信息
- 支持自定义检测规则
- 返回详细的检测结果，包括匹配位置和上下文
"""

import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class SensitiveMatch:
    """
    敏感信息匹配结果数据类
    存储单个敏感信息匹配的详细信息
    """
    # 匹配到的原始文本
    matched_text: str
    # 敏感信息类型名称
    rule_name: str
    # 规则标识
    rule_key: str
    # 匹配的起始位置
    start_pos: int
    # 匹配的结束位置
    end_pos: int
    # 匹配上下文（前后各50个字符）
    context: str = ""
    # 脱敏后的文本
    masked_text: str = ""
    # 发现时间
    found_time: datetime = field(default_factory=datetime.now)


class SensitiveDetector:
    """
    敏感信息检测器类
    负责检测文本中的敏感信息，基于配置的正则表达式规则。
    """

    def __init__(self, config_manager: Any = None):
        """
        初始化敏感信息检测器

        Args:
            config_manager: 配置管理器实例，如果为None则使用默认规则
        """
        self.config_manager = config_manager
        self.rules = self._load_rules()
        self.compiled_patterns = self._compile_patterns()

    def _load_rules(self) -> Dict[str, Dict[str, Any]]:
        """
        从配置管理器加载敏感规则

        Returns:
            敏感规则字典
        """
        if self.config_manager:
            return self.config_manager.get_sensitive_rules()
        
        # 默认规则
        return {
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
        }

    def _compile_patterns(self) -> Dict[str, re.Pattern]:
        """
        编译正则表达式模式
        只编译启用的规则

        Returns:
            编译后的正则表达式字典
        """
        compiled = {}
        for rule_key, rule_config in self.rules.items():
            # 检查规则是否启用
            if not rule_config.get("enabled", True):
                continue

            pattern = rule_config.get("pattern")
            if pattern:
                try:
                    compiled[rule_key] = re.compile(pattern, re.UNICODE)
                except re.error as e:
                    print(f"警告：规则 '{rule_key}' 的正则表达式编译失败: {e}")
        return compiled

    def detect(self, text: str) -> List[SensitiveMatch]:
        """
        检测文本中的敏感信息

        Args:
            text: 要检测的文本

        Returns:
            敏感信息匹配结果列表
        """
        matches = []

        if not text or not isinstance(text, str):
            return matches

        for rule_key, pattern in self.compiled_patterns.items():
            rule_config = self.rules.get(rule_key, {})
            rule_name = rule_config.get("name", rule_key)

            # 查找所有匹配
            for match in pattern.finditer(text):
                matched_text = match.group()
                start_pos = match.start()
                end_pos = match.end()

                # 提取上下文
                context = self._extract_context(text, start_pos, end_pos)

                # 计算脱敏后的文本
                masked_text = self._calculate_masked_text(matched_text, rule_config)

                # 创建匹配结果
                sensitive_match = SensitiveMatch(
                    matched_text=matched_text,
                    rule_name=rule_name,
                    rule_key=rule_key,
                    start_pos=start_pos,
                    end_pos=end_pos,
                    context=context,
                    masked_text=masked_text
                )

                matches.append(sensitive_match)

        # 按位置排序，避免重叠处理问题
        matches.sort(key=lambda x: x.start_pos)

        return matches

    def _extract_context(self, text: str, start: int, end: int, context_length: int = 50) -> str:
        """
        提取匹配内容的上下文

        Args:
            text: 原始文本
            start: 匹配起始位置
            end: 匹配结束位置
            context_length: 上下文长度（前后各取多少字符）

        Returns:
            包含上下文的字符串
        """
        # 计算上下文的起始和结束位置
        context_start = max(0, start - context_length)
        context_end = min(len(text), end + context_length)

        # 提取上下文
        before = text[context_start:start]
        matched = text[start:end]
        after = text[end:context_end]

        # 格式化上下文，用[...]标记截断位置
        if context_start > 0:
            before = "..." + before
        if context_end < len(text):
            after = after + "..."

        return f"{before}[{matched}]{after}"

    def _calculate_masked_text(self, matched_text: str, rule_config: Dict[str, Any]) -> str:
        """
        计算脱敏后的文本

        Args:
            matched_text: 匹配到的原始文本
            rule_config: 规则配置

        Returns:
            脱敏后的文本
        """
        mask_method = rule_config.get("mask_method", "mask")

        if mask_method == "replace":
            return rule_config.get("replace_text", "[已脱敏]")
        elif mask_method == "remove":
            return ""
        elif mask_method == "mask":
            # 使用打码规则
            mask_regex = rule_config.get("mask_regex")
            mask_pattern = rule_config.get("mask_pattern")

            if mask_regex and mask_pattern:
                try:
                    # 转换 ${1} 为 \g<1> 格式（Python re 支持的反向引用格式）
                    # 解释：\g<\1> 中的 \1 引用外层捕获组（即数字），生成 \g<1>, \g<2> 等
                    python_pattern = re.sub(r'\$\{(\d+)\}', r'\\g<\1>', mask_pattern)
                    result = re.sub(mask_regex, python_pattern, matched_text)
                    return result
                except re.error:
                    pass

            # 默认打码：根据内容特征选择合适的打码方式
            text_length = len(matched_text)
            
            # 邮箱地址：包含 @
            if '@' in matched_text:
                # 邮箱格式：name@domain.com
                # 保留前2位和域名
                at_index = matched_text.find('@')
                if at_index > 0:
                    name_part = matched_text[:at_index]
                    domain_part = matched_text[at_index:]
                    if len(name_part) <= 2:
                        # 用户名太短，全部打码
                        return "***" + domain_part
                    else:
                        # 保留前2位
                        return name_part[:2] + "***" + domain_part
            
            # 短文本：全部打码
            if text_length <= 4:
                return "*" * text_length
            
            # 中等长度文本：保留首尾各1位
            if text_length <= 8:
                return matched_text[0] + "*" * (text_length - 2) + matched_text[-1]
            
            # 长文本：根据长度判断类型
            # 手机号：11位 → 前3后4
            if text_length == 11:
                return matched_text[:3] + "*" * 4 + matched_text[-4:]
            
            # 身份证号：18位 → 前6后4（地区码完整显示）
            if text_length == 18:
                return matched_text[:6] + "*" * 8 + matched_text[-4:]
            
            # 银行卡号：16-19位 → 前4后4
            if 16 <= text_length <= 19:
                return matched_text[:4] + "*" * (text_length - 8) + matched_text[-4:]
            
            # 其他长文本：前3后4（通用打码）
            return matched_text[:3] + "*" * (text_length - 7) + matched_text[-4:]

        return matched_text

    def detect_and_classify(self, text: str) -> Dict[str, List[SensitiveMatch]]:
        """
        检测文本中的敏感信息并按类型分类

        Args:
            text: 要检测的文本

        Returns:
            按规则类型分类的匹配结果字典
        """
        matches = self.detect(text)
        classified: Dict[str, List[SensitiveMatch]] = {}

        for match in matches:
            rule_key = match.rule_key
            if rule_key not in classified:
                classified[rule_key] = []
            classified[rule_key].append(match)

        return classified

    def get_statistics(self, matches: List[SensitiveMatch]) -> Dict[str, Any]:
        """
        统计匹配结果

        Args:
            matches: 匹配结果列表

        Returns:
            统计信息字典
        """
        stats = {
            "total_count": len(matches),
            "by_type": {},
            "by_rule": {}
        }

        for match in matches:
            rule_key = match.rule_key
            rule_name = match.rule_name

            # 按规则类型统计
            if rule_key not in stats["by_rule"]:
                stats["by_rule"][rule_key] = {
                    "name": rule_name,
                    "count": 0,
                    "examples": []
                }
            stats["by_rule"][rule_key]["count"] += 1
            if len(stats["by_rule"][rule_key]["examples"]) < 5:
                stats["by_rule"][rule_key]["examples"].append(match.matched_text)

            # 按名称统计（方便阅读）
            if rule_name not in stats["by_type"]:
                stats["by_type"][rule_name] = 0
            stats["by_type"][rule_name] += 1

        return stats

    def has_sensitive_info(self, text: str) -> bool:
        """
        检查文本是否包含敏感信息

        Args:
            text: 要检查的文本

        Returns:
            是否包含敏感信息
        """
        return len(self.detect(text)) > 0

    def get_enabled_rules(self) -> Dict[str, Dict[str, Any]]:
        """
        获取所有启用的规则

        Returns:
            启用的规则字典
        """
        return self.rules.copy()

    def add_custom_rule(self, rule_key: str, rule_config: Dict[str, Any]) -> bool:
        """
        添加自定义规则

        Args:
            rule_key: 规则标识
            rule_config: 规则配置

        Returns:
            是否添加成功
        """
        if not rule_config.get("pattern"):
            return False

        try:
            # 测试编译正则表达式
            re.compile(rule_config["pattern"])
        except re.error:
            return False

        # 添加规则
        self.rules[rule_key] = rule_config
        self.compiled_patterns[rule_key] = re.compile(rule_config["pattern"], re.UNICODE)

        return True

    def remove_rule(self, rule_key: str) -> bool:
        """
        移除规则

        Args:
            rule_key: 规则标识

        Returns:
            是否移除成功
        """
        if rule_key in self.rules:
            del self.rules[rule_key]
            if rule_key in self.compiled_patterns:
                del self.compiled_patterns[rule_key]
            return True
        return False
