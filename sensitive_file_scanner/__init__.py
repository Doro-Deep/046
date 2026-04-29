# -*- coding: utf-8 -*-
"""
本地敏感文件脱敏工具
用于扫描和脱敏文件中的敏感信息，如手机号、身份证号、银行卡号等。

功能特点：
- 支持多种文件格式：txt、csv、json、xml、html、md、docx、xlsx、pptx、pdf等
- 支持多种敏感信息识别：手机号、身份证号、银行卡号、邮箱地址等
- 支持多种脱敏方式：打码、替换、删除
- 支持自定义扫描规则和白名单
- 支持生成详细的检测报告

作者：Trae IDE Assistant
版本：1.0.0
日期：2026-04-29
"""

__version__ = "1.0.0"
__author__ = "Trae IDE Assistant"

# 导入核心模块，方便外部使用
from .config_manager import ConfigManager
from .sensitive_detector import SensitiveDetector
from .file_reader import FileReader
from .file_scanner import FileScanner
from .mask_processor import MaskProcessor
from .report_generator import ReportGenerator
