# -*- coding: utf-8 -*-
"""
报告生成模块
负责生成和保存检测报告，支持多种格式。

功能：
- 支持多种报告格式：txt、json、html、excel
- 包含详细的检测结果
- 包含统计信息
- 支持自定义输出目录
"""

import os
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field, asdict

from .sensitive_detector import SensitiveMatch
from .file_scanner import ScanSummary
from .mask_processor import MaskResult


@dataclass
class ReportData:
    """
    报告数据类
    存储生成报告所需的所有数据
    """
    # 报告生成时间
    generated_at: datetime = field(default_factory=datetime.now)
    # 扫描摘要
    scan_summary: ScanSummary = None
    # 按文件分组的检测结果
    file_results: Dict[str, List[SensitiveMatch]] = field(default_factory=dict)
    # 脱敏结果列表
    mask_results: List[MaskResult] = field(default_factory=list)
    # 检测到的敏感信息总数
    total_sensitive_count: int = 0
    # 包含敏感信息的文件数
    sensitive_file_count: int = 0
    # 按类型统计的敏感信息数量
    by_type: Dict[str, int] = field(default_factory=dict)
    # 配置信息
    config_info: Dict[str, Any] = field(default_factory=dict)


class ReportGenerator:
    """
    报告生成器类
    负责生成和保存检测报告，支持多种格式。
    """

    # 支持的报告格式
    SUPPORTED_FORMATS = ["txt", "json", "html", "excel"]

    def __init__(self, config_manager: Any = None):
        """
        初始化报告生成器

        Args:
            config_manager: 配置管理器实例
        """
        self.config_manager = config_manager
        self._load_config()

    def _load_config(self) -> None:
        """
        从配置管理器加载配置
        使用安全的接口访问方式，避免因缺少方法而崩溃
        """
        # 默认配置
        self.enabled = True
        self.formats = ["txt", "json"]
        self.output_dir = "./reports"
        self.filename_prefix = "scan_report"
        self.include_details = True

        # 安全地从 config_manager 加载配置
        if self.config_manager:
            try:
                # 尝试获取报告配置
                report_config = None

                # 优先使用 get_report_config 方法（如果存在）
                if hasattr(self.config_manager, 'get_report_config'):
                    try:
                        report_config = self.config_manager.get_report_config()
                    except Exception:
                        report_config = None

                # 如果 get_report_config 不存在或失败，尝试通过 get 方法获取
                if report_config is None and hasattr(self.config_manager, 'get'):
                    try:
                        report_config = self.config_manager.get("report", {})
                    except Exception:
                        report_config = {}

                # 如果获取到了配置，应用它
                if report_config and isinstance(report_config, dict):
                    self.enabled = report_config.get("enabled", True)
                    self.formats = report_config.get("formats", ["txt", "json"])
                    self.output_dir = report_config.get("output_dir", "./reports")
                    self.filename_prefix = report_config.get("filename_prefix", "scan_report")
                    self.include_details = report_config.get("include_details", True)
            except Exception as e:
                # 任何异常都使用默认配置
                print(f"警告：加载报告配置失败，使用默认值: {e}")

    def generate_report(self,
                        file_results: Dict[str, List[SensitiveMatch]],
                        scan_summary: ScanSummary = None,
                        mask_results: List[MaskResult] = None,
                        output_dir: str = None,
                        formats: List[str] = None) -> List[str]:
        """
        生成报告

        Args:
            file_results: 按文件分组的检测结果
            scan_summary: 扫描摘要
            mask_results: 脱敏结果列表
            output_dir: 输出目录（覆盖配置）
            formats: 报告格式列表（覆盖配置）

        Returns:
            生成的报告文件路径列表
        """
        if not self.enabled:
            return []

        # 使用参数覆盖配置
        if output_dir is None:
            output_dir = self.output_dir
        if formats is None:
            formats = self.formats

        # 过滤不支持的格式
        formats = [f.lower() for f in formats if f.lower() in self.SUPPORTED_FORMATS]
        if not formats:
            return []

        # 提前检查 Excel 依赖（如果需要）
        if "excel" in formats:
            try:
                import pandas as pd
                # 检查 openpyxl（pandas 的 Excel 写入引擎）
                try:
                    import openpyxl
                except ImportError:
                    print("警告：缺少 openpyxl 库，无法生成 Excel 报告。请运行: pip install openpyxl")
                    formats = [f for f in formats if f != "excel"]
            except ImportError:
                print("警告：缺少 pandas 库，无法生成 Excel 报告。请运行: pip install pandas openpyxl")
                formats = [f for f in formats if f != "excel"]

        # 再次检查格式列表
        if not formats:
            return []

        # 创建输出目录
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # 准备报告数据
        report_data = self._prepare_report_data(file_results, scan_summary, mask_results)

        # 生成文件名前缀
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_filename = f"{self.filename_prefix}_{timestamp}"

        generated_files: List[str] = []

        # 生成各种格式的报告
        for fmt in formats:
            filepath = str(output_path / f"{base_filename}.{fmt}")

            try:
                if fmt == "txt":
                    self._generate_txt_report(filepath, report_data)
                elif fmt == "json":
                    self._generate_json_report(filepath, report_data)
                elif fmt == "html":
                    self._generate_html_report(filepath, report_data)
                elif fmt == "excel":
                    self._generate_excel_report(filepath, report_data)

                generated_files.append(filepath)
            except Exception as e:
                print(f"警告：生成 {fmt} 格式报告失败: {e}")

        return generated_files

    def _prepare_report_data(self,
                              file_results: Dict[str, List[SensitiveMatch]],
                              scan_summary: ScanSummary = None,
                              mask_results: List[MaskResult] = None) -> ReportData:
        """
        准备报告数据

        Args:
            file_results: 按文件分组的检测结果
            scan_summary: 扫描摘要
            mask_results: 脱敏结果列表

        Returns:
            ReportData对象
        """
        report_data = ReportData()
        report_data.scan_summary = scan_summary
        report_data.file_results = file_results
        report_data.mask_results = mask_results or []

        # 统计敏感信息
        total_count = 0
        sensitive_files = 0
        by_type: Dict[str, int] = {}

        for file_path, matches in file_results.items():
            if matches:
                sensitive_files += 1
                total_count += len(matches)

                for match in matches:
                    rule_name = match.rule_name
                    if rule_name not in by_type:
                        by_type[rule_name] = 0
                    by_type[rule_name] += 1

        report_data.total_sensitive_count = total_count
        report_data.sensitive_file_count = sensitive_files
        report_data.by_type = by_type

        # 添加配置信息（安全访问）
        if self.config_manager:
            config_info = {}

            # 安全获取扫描路径
            if hasattr(self.config_manager, 'get'):
                try:
                    scan_paths = self.config_manager.get("scan.scan_paths", [])
                    config_info["scan_paths"] = scan_paths if isinstance(scan_paths, list) else []
                except Exception:
                    config_info["scan_paths"] = []
            else:
                config_info["scan_paths"] = []

            # 安全获取文件类型
            if hasattr(self.config_manager, 'get_all_file_types'):
                try:
                    file_types = self.config_manager.get_all_file_types()
                    config_info["file_types"] = file_types if isinstance(file_types, list) else []
                except Exception:
                    config_info["file_types"] = []
            elif hasattr(self.config_manager, 'get'):
                try:
                    file_types = self.config_manager.get("scan.file_types", [])
                    config_info["file_types"] = file_types if isinstance(file_types, list) else []
                except Exception:
                    config_info["file_types"] = []
            else:
                config_info["file_types"] = []

            # 安全获取扫描深度
            if hasattr(self.config_manager, 'get_scan_depth'):
                try:
                    scan_depth = self.config_manager.get_scan_depth()
                    config_info["scan_depth"] = scan_depth if isinstance(scan_depth, int) else -1
                except Exception:
                    config_info["scan_depth"] = -1
            elif hasattr(self.config_manager, 'get'):
                try:
                    scan_depth = self.config_manager.get("scan.scan_depth", -1)
                    config_info["scan_depth"] = scan_depth if isinstance(scan_depth, int) else -1
                except Exception:
                    config_info["scan_depth"] = -1
            else:
                config_info["scan_depth"] = -1

            # 安全获取最大文件大小
            if hasattr(self.config_manager, 'get_max_file_size'):
                try:
                    max_size = self.config_manager.get_max_file_size()
                    config_info["max_file_size_mb"] = max_size if isinstance(max_size, (int, float)) else 50
                except Exception:
                    config_info["max_file_size_mb"] = 50
            elif hasattr(self.config_manager, 'get'):
                try:
                    max_size = self.config_manager.get("scan.max_file_size", 50)
                    config_info["max_file_size_mb"] = max_size if isinstance(max_size, (int, float)) else 50
                except Exception:
                    config_info["max_file_size_mb"] = 50
            else:
                config_info["max_file_size_mb"] = 50

            # 安全获取启用的规则
            enabled_rules = []
            if hasattr(self.config_manager, 'get_sensitive_rules'):
                try:
                    rules = self.config_manager.get_sensitive_rules()
                    if isinstance(rules, dict):
                        enabled_rules = list(rules.keys())
                except Exception:
                    enabled_rules = []
            elif hasattr(self.config_manager, 'get'):
                try:
                    rules = self.config_manager.get("sensitive_rules", {})
                    if isinstance(rules, dict):
                        # 只包含启用的规则
                        enabled_rules = [k for k, v in rules.items() 
                                        if isinstance(v, dict) and v.get("enabled", False)]
                except Exception:
                    enabled_rules = []

            config_info["enabled_rules"] = enabled_rules

            report_data.config_info = config_info

        return report_data

    def _generate_txt_report(self, filepath: str, report_data: ReportData) -> None:
        """
        生成文本格式报告

        Args:
            filepath: 输出文件路径
            report_data: 报告数据
        """
        lines = []

        # 报告标题
        lines.append("=" * 70)
        lines.append("                    敏感信息检测报告")
        lines.append("=" * 70)
        lines.append("")
        lines.append(f"生成时间: {report_data.generated_at.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")

        # 摘要信息
        lines.append("-" * 70)
        lines.append("一、检测摘要")
        lines.append("-" * 70)
        lines.append("")

        # 安全获取扫描摘要信息
        total_files = getattr(report_data.scan_summary, 'total_files', None)
        total_dirs = getattr(report_data.scan_summary, 'total_dirs', None)

        lines.append(f"  检测文件总数: {total_files if total_files is not None else 'N/A'}")
        lines.append(f"  检测目录总数: {total_dirs if total_dirs is not None else 'N/A'}")
        lines.append(f"  包含敏感信息的文件数: {report_data.sensitive_file_count}")
        lines.append(f"  检测到的敏感信息总数: {report_data.total_sensitive_count}")
        lines.append("")

        # 按类型统计
        if report_data.by_type:
            lines.append("  敏感信息类型统计:")
            for type_name, count in report_data.by_type.items():
                lines.append(f"    - {type_name}: {count} 条")
            lines.append("")

        # 脱敏统计
        if report_data.mask_results:
            total_masked = sum(r.masked_count for r in report_data.mask_results)
            successful = sum(1 for r in report_data.mask_results if r.success)
            lines.append(f"  脱敏处理结果:")
            lines.append(f"    - 处理文件数: {len(report_data.mask_results)}")
            lines.append(f"    - 成功处理数: {successful}")
            lines.append(f"    - 脱敏敏感信息数: {total_masked}")
            lines.append("")

        # 详细结果
        if self.include_details and report_data.file_results:
            lines.append("-" * 70)
            lines.append("二、详细检测结果")
            lines.append("-" * 70)
            lines.append("")

            file_num = 1
            for file_path, matches in report_data.file_results.items():
                if not matches:
                    continue

                lines.append(f"  [{file_num}] 文件: {file_path}")
                lines.append(f"      检测到 {len(matches)} 条敏感信息")
                lines.append("")

                for i, match in enumerate(matches, 1):
                    lines.append(f"        {i}. [{match.rule_name}]")
                    lines.append(f"           原始内容: {match.matched_text}")
                    lines.append(f"           脱敏内容: {match.masked_text}")
                    lines.append(f"           上下文: {match.context}")
                    lines.append("")

                file_num += 1

        # 配置信息
        if report_data.config_info:
            lines.append("-" * 70)
            lines.append("三、配置信息")
            lines.append("-" * 70)
            lines.append("")
            lines.append(f"  扫描路径: {report_data.config_info.get('scan_paths', [])}")
            lines.append(f"  文件类型: {report_data.config_info.get('file_types', [])}")
            lines.append(f"  扫描深度: {report_data.config_info.get('scan_depth', '无限')}")
            lines.append(f"  最大文件大小: {report_data.config_info.get('max_file_size_mb', 50)} MB")
            lines.append(f"  启用的规则: {report_data.config_info.get('enabled_rules', [])}")
            lines.append("")

        # 页脚
        lines.append("=" * 70)
        lines.append("报告生成完毕")
        lines.append("=" * 70)

        # 写入文件
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

    def _generate_json_report(self, filepath: str, report_data: ReportData) -> None:
        """
        生成JSON格式报告

        Args:
            filepath: 输出文件路径
            report_data: 报告数据
        """
        # 转换为可序列化的字典
        # 安全获取扫描摘要信息
        total_files = getattr(report_data.scan_summary, 'total_files', None)
        total_dirs = getattr(report_data.scan_summary, 'total_dirs', None)

        report_dict = {
            "generated_at": report_data.generated_at.isoformat(),
            "summary": {
                "total_files": total_files,
                "total_dirs": total_dirs,
                "sensitive_file_count": report_data.sensitive_file_count,
                "total_sensitive_count": report_data.total_sensitive_count,
                "by_type": report_data.by_type
            },
            "config": report_data.config_info,
            "results": []
        }

        # 添加详细结果
        if self.include_details:
            for file_path, matches in report_data.file_results.items():
                if not matches:
                    continue

                file_result = {
                    "file_path": file_path,
                    "matches_count": len(matches),
                    "matches": []
                }

                for match in matches:
                    file_result["matches"].append({
                        "matched_text": match.matched_text,
                        "rule_name": match.rule_name,
                        "rule_key": match.rule_key,
                        "start_pos": match.start_pos,
                        "end_pos": match.end_pos,
                        "context": match.context,
                        "masked_text": match.masked_text,
                        "found_time": match.found_time.isoformat() if match.found_time else None
                    })

                report_dict["results"].append(file_result)

        # 添加脱敏结果
        if report_data.mask_results:
            report_dict["mask_results"] = []
            for mask_result in report_data.mask_results:
                report_dict["mask_results"].append({
                    "source_path": mask_result.source_path,
                    "output_path": mask_result.output_path,
                    "backup_path": mask_result.backup_path,
                    "success": mask_result.success,
                    "error_message": mask_result.error_message,
                    "sensitive_count": mask_result.sensitive_count,
                    "masked_count": mask_result.masked_count,
                    "by_type": mask_result.by_type,
                    "mask_time": mask_result.mask_time.isoformat() if mask_result.mask_time else None
                })

        # 写入文件
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report_dict, f, ensure_ascii=False, indent=2)

    def _generate_html_report(self, filepath: str, report_data: ReportData) -> None:
        """
        生成HTML格式报告

        Args:
            filepath: 输出文件路径
            report_data: 报告数据
        """
        html_parts = []

        # HTML头部
        html_parts.append('''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>敏感信息检测报告</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            background-color: #f5f5f5;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 30px;
        }
        h1 {
            color: #333;
            text-align: center;
            margin-bottom: 30px;
            padding-bottom: 15px;
            border-bottom: 2px solid #4CAF50;
        }
        .meta-info {
            color: #666;
            text-align: center;
            margin-bottom: 30px;
            font-size: 14px;
        }
        h2 {
            color: #4CAF50;
            margin: 30px 0 15px 0;
            padding-left: 10px;
            border-left: 4px solid #4CAF50;
        }
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        .summary-card {
            background-color: #f8f9fa;
            border-radius: 8px;
            padding: 20px;
            text-align: center;
        }
        .summary-card .value {
            font-size: 32px;
            font-weight: bold;
            color: #4CAF50;
        }
        .summary-card .label {
            font-size: 14px;
            color: #666;
            margin-top: 5px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 15px 0;
        }
        th, td {
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background-color: #4CAF50;
            color: white;
        }
        tr:hover {
            background-color: #f5f5f5;
        }
        .file-result {
            background-color: #fffaf0;
            border-left: 4px solid #ff9800;
            margin: 15px 0;
            padding: 15px;
            border-radius: 4px;
        }
        .file-path {
            font-weight: bold;
            color: #333;
            margin-bottom: 10px;
        }
        .match-item {
            background-color: white;
            border: 1px solid #e0e0e0;
            border-radius: 4px;
            padding: 10px;
            margin: 8px 0;
        }
        .match-header {
            font-weight: bold;
            color: #e91e63;
            margin-bottom: 5px;
        }
        .match-detail {
            font-size: 13px;
            color: #666;
            margin: 3px 0;
        }
        .highlight {
            background-color: #fff3cd;
            padding: 2px 4px;
            border-radius: 3px;
            font-family: monospace;
        }
        .status-success { color: #4CAF50; }
        .status-error { color: #f44336; }
        .footer {
            text-align: center;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            color: #999;
            font-size: 12px;
        }
    </style>
</head>
<body>
    <div class="container">
''')

        # 标题
        html_parts.append(f'''
        <h1>敏感信息检测报告</h1>
        <div class="meta-info">
            生成时间: {report_data.generated_at.strftime('%Y-%m-%d %H:%M:%S')}
        </div>
''')

        # 摘要卡片
        html_parts.append('''
        <h2>检测摘要</h2>
        <div class="summary-grid">
''')

        # 安全获取扫描摘要信息
        total_files = getattr(report_data.scan_summary, 'total_files', None)
        total_dirs = getattr(report_data.scan_summary, 'total_dirs', None)

        stats = [
            ("检测文件总数", total_files if total_files is not None else "N/A"),
            ("检测目录总数", total_dirs if total_dirs is not None else "N/A"),
            ("敏感文件数", report_data.sensitive_file_count),
            ("敏感信息总数", report_data.total_sensitive_count),
        ]

        for label, value in stats:
            html_parts.append(f'''
            <div class="summary-card">
                <div class="value">{value}</div>
                <div class="label">{label}</div>
            </div>
''')

        html_parts.append('        </div>')

        # 类型统计表格
        if report_data.by_type:
            html_parts.append('''
        <h2>敏感信息类型统计</h2>
        <table>
            <tr>
                <th>类型</th>
                <th>数量</th>
                <th>占比</th>
            </tr>
''')
            total = report_data.total_sensitive_count or 1
            for type_name, count in report_data.by_type.items():
                percentage = (count / total * 100) if total > 0 else 0
                html_parts.append(f'''
            <tr>
                <td>{type_name}</td>
                <td>{count}</td>
                <td>{percentage:.1f}%</td>
            </tr>
''')
            html_parts.append('        </table>')

        # 详细结果
        if self.include_details and report_data.file_results:
            html_parts.append('''
        <h2>详细检测结果</h2>
''')

            file_num = 1
            for file_path, matches in report_data.file_results.items():
                if not matches:
                    continue

                html_parts.append(f'''
        <div class="file-result">
            <div class="file-path">[{file_num}] {file_path} ({len(matches)} 条敏感信息)</div>
''')

                for i, match in enumerate(matches, 1):
                    html_parts.append(f'''
            <div class="match-item">
                <div class="match-header">{i}. {match.rule_name}</div>
                <div class="match-detail">原始内容: <span class="highlight">{match.matched_text}</span></div>
                <div class="match-detail">脱敏内容: <span class="highlight">{match.masked_text}</span></div>
                <div class="match-detail">上下文: {match.context}</div>
            </div>
''')

                html_parts.append('        </div>')
                file_num += 1

        # 页脚
        html_parts.append('''
        <div class="footer">
            报告生成完毕 | 本地敏感文件脱敏工具
        </div>
    </div>
</body>
</html>
''')

        # 写入文件
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(''.join(html_parts))

    def _generate_excel_report(self, filepath: str, report_data: ReportData) -> None:
        """
        生成Excel格式报告

        Args:
            filepath: 输出文件路径
            report_data: 报告数据
        """
        # 检查依赖
        try:
            import pandas as pd
        except ImportError:
            raise ImportError("缺少pandas库，请运行: pip install pandas openpyxl")

        # 安全获取扫描摘要信息
        total_files = getattr(report_data.scan_summary, 'total_files', None)
        total_dirs = getattr(report_data.scan_summary, 'total_dirs', None)

        # 创建数据列表
        data = []

        # 添加摘要信息
        summary_data = [
            {"项目": "生成时间", "值": report_data.generated_at.strftime('%Y-%m-%d %H:%M:%S')},
            {"项目": "检测文件总数", "值": total_files if total_files is not None else "N/A"},
            {"项目": "检测目录总数", "值": total_dirs if total_dirs is not None else "N/A"},
            {"项目": "包含敏感信息的文件数", "值": report_data.sensitive_file_count},
            {"项目": "检测到的敏感信息总数", "值": report_data.total_sensitive_count},
        ]

        for type_name, count in report_data.by_type.items():
            summary_data.append({"项目": f"{type_name}数量", "值": count})

        # 创建摘要Sheet
        df_summary = pd.DataFrame(summary_data)

        # 创建详细结果Sheet
        detail_data = []
        for file_path, matches in report_data.file_results.items():
            for match in matches:
                detail_data.append({
                    "文件路径": file_path,
                    "敏感类型": match.rule_name,
                    "原始内容": match.matched_text,
                    "脱敏内容": match.masked_text,
                    "上下文": match.context,
                    "发现时间": match.found_time.strftime('%Y-%m-%d %H:%M:%S') if match.found_time else ""
                })

        df_detail = pd.DataFrame(detail_data) if detail_data else pd.DataFrame()

        # 写入Excel文件
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            df_summary.to_excel(writer, sheet_name='检测摘要', index=False)
            if not df_detail.empty:
                df_detail.to_excel(writer, sheet_name='详细结果', index=False)

    def get_supported_formats(self) -> List[str]:
        """
        获取支持的报告格式

        Returns:
            格式列表
        """
        return self.SUPPORTED_FORMATS.copy()

    def set_output_dir(self, output_dir: str) -> None:
        """
        设置输出目录

        Args:
            output_dir: 输出目录路径
        """
        self.output_dir = output_dir

    def set_formats(self, formats: List[str]) -> None:
        """
        设置报告格式

        Args:
            formats: 格式列表
        """
        self.formats = [f.lower() for f in formats if f.lower() in self.SUPPORTED_FORMATS]
