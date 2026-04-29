# -*- coding: utf-8 -*-
"""
脱敏处理模块
负责对检测到的敏感信息进行打码、替换或删除处理。

功能：
- 支持多种脱敏方式：打码、替换、删除
- 支持文本文件脱敏
- 支持Office文档脱敏（Word、Excel、PowerPoint）
- 支持备份原文件
- 支持自定义输出目录
"""

import os
import shutil
import re
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime

from .sensitive_detector import SensitiveMatch


@dataclass
class MaskResult:
    """
    脱敏结果数据类
    存储文件脱敏的结果信息
    """
    # 源文件路径
    source_path: str
    # 输出文件路径
    output_path: str = ""
    # 备份文件路径
    backup_path: str = ""
    # 是否脱敏成功
    success: bool = False
    # 错误信息
    error_message: str = ""
    # 检测到的敏感信息数量
    sensitive_count: int = 0
    # 已脱敏的数量
    masked_count: int = 0
    # 按类型统计的脱敏数量
    by_type: Dict[str, int] = field(default_factory=dict)
    # 脱敏时间
    mask_time: datetime = field(default_factory=datetime.now)


class MaskProcessor:
    """
    脱敏处理器类
    负责对检测到的敏感信息进行打码、替换或删除处理。
    """

    def __init__(self, config_manager: Any = None):
        """
        初始化脱敏处理器

        Args:
            config_manager: 配置管理器实例
        """
        self.config_manager = config_manager
        self._load_config()

    def _load_config(self) -> None:
        """
        从配置管理器加载配置
        """
        if self.config_manager:
            mask_config = self.config_manager.get_mask_config()
            self.auto_save = mask_config.get("auto_save", True)
            self.output_dir = mask_config.get("output_dir", "")
            self.backup_original = mask_config.get("backup_original", True)
            self.backup_suffix = mask_config.get("backup_suffix", ".backup")
        else:
            # 默认配置
            self.auto_save = True
            self.output_dir = ""
            self.backup_original = True
            self.backup_suffix = ".backup"

    def mask_text(self, text: str, matches: List[SensitiveMatch]) -> Tuple[str, int, Dict[str, int]]:
        """
        对文本进行脱敏处理

        Args:
            text: 原始文本
            matches: 敏感信息匹配结果列表

        Returns:
            (脱敏后的文本, 脱敏数量, 按类型统计)
        """
        if not matches:
            return text, 0, {}

        # 按位置排序，从后往前替换，避免位置偏移
        sorted_matches = sorted(matches, key=lambda x: x.end_pos, reverse=True)

        masked_count = 0
        by_type: Dict[str, int] = {}
        result = text

        for match in sorted_matches:
            # 检查白名单内容
            if self.config_manager and self.config_manager.is_content_in_whitelist(match.matched_text):
                continue

            # 执行脱敏
            if match.masked_text != match.matched_text:
                # 替换文本
                result = result[:match.start_pos] + match.masked_text + result[match.end_pos:]
                masked_count += 1

                # 统计
                rule_name = match.rule_name
                if rule_name not in by_type:
                    by_type[rule_name] = 0
                by_type[rule_name] += 1

        return result, masked_count, by_type

    def mask_file(self, 
                  file_path: str,
                  matches: List[SensitiveMatch],
                  output_dir: str = None,
                  backup_original: bool = None) -> MaskResult:
        """
        对文件进行脱敏处理

        Args:
            file_path: 文件路径
            matches: 敏感信息匹配结果列表
            output_dir: 输出目录（覆盖配置）
            backup_original: 是否备份原文件（覆盖配置）

        Returns:
            MaskResult对象
        """
        result = MaskResult(
            source_path=file_path,
            sensitive_count=len(matches)
        )

        # 使用参数覆盖配置
        if output_dir is None:
            output_dir = self.output_dir
        if backup_original is None:
            backup_original = self.backup_original

        file_path = str(Path(file_path).resolve())
        file_extension = Path(file_path).suffix.lower()

        try:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                result.error_message = f"文件不存在: {file_path}"
                return result

            # 根据文件类型选择处理方式
            if file_extension in [".txt", ".csv", ".json", ".xml", ".html", ".htm", ".md", ".log", 
                                   ".ini", ".cfg", ".conf", ".properties"]:
                return self._mask_text_file(file_path, matches, output_dir, backup_original)
            elif file_extension in [".docx", ".docm"]:
                return self._mask_docx_file(file_path, matches, output_dir, backup_original)
            elif file_extension in [".xlsx", ".xlsm"]:
                return self._mask_xlsx_file(file_path, matches, output_dir, backup_original)
            elif file_extension in [".pptx", ".pptm"]:
                return self._mask_pptx_file(file_path, matches, output_dir, backup_original)
            elif file_extension == ".pdf":
                # PDF文件通常是只读的，我们可以提取文本并生成报告，但不建议直接修改
                result.error_message = "PDF文件不支持直接脱敏，建议转换为其他格式后处理"
                return result
            else:
                # 尝试作为文本文件处理
                return self._mask_text_file(file_path, matches, output_dir, backup_original)

        except Exception as e:
            result.error_message = f"脱敏处理失败: {e}"
            return result

    def _mask_text_file(self,
                         file_path: str,
                         matches: List[SensitiveMatch],
                         output_dir: str,
                         backup_original: bool) -> MaskResult:
        """
        脱敏文本文件

        Args:
            file_path: 文件路径
            matches: 敏感信息匹配结果列表
            output_dir: 输出目录
            backup_original: 是否备份原文件

        Returns:
            MaskResult对象
        """
        result = MaskResult(
            source_path=file_path,
            sensitive_count=len(matches)
        )

        try:
            # 读取文件内容
            encoding = None
            content = ""

            # 尝试多种编码
            try_encodings = ["utf-8", "gbk", "gb2312", "gb18030", "utf-8-sig"]
            for enc in try_encodings:
                try:
                    with open(file_path, 'r', encoding=enc) as f:
                        content = f.read()
                        encoding = enc
                        break
                except (UnicodeDecodeError, UnicodeError):
                    continue

            if encoding is None:
                # 最后尝试忽略错误
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    encoding = "utf-8"

            # 对文本进行脱敏
            masked_content, masked_count, by_type = self.mask_text(content, matches)

            result.masked_count = masked_count
            result.by_type = by_type

            # 如果没有需要脱敏的内容
            if masked_count == 0:
                result.success = True
                return result

            # 确定输出路径
            if output_dir:
                # 创建输出目录
                output_path = Path(output_dir)
                output_path.mkdir(parents=True, exist_ok=True)
                result.output_path = str(output_path / Path(file_path).name)
            else:
                # 覆盖原文件
                result.output_path = file_path

            # 备份原文件
            if backup_original and result.output_path == file_path:
                backup_path = file_path + self.backup_suffix
                shutil.copy2(file_path, backup_path)
                result.backup_path = backup_path

            # 写入脱敏后的内容
            with open(result.output_path, 'w', encoding=encoding, errors='ignore') as f:
                f.write(masked_content)

            result.success = True
            return result

        except Exception as e:
            result.error_message = f"脱敏文本文件失败: {e}"
            return result

    def _mask_docx_file(self,
                         file_path: str,
                         matches: List[SensitiveMatch],
                         output_dir: str,
                         backup_original: bool) -> MaskResult:
        """
        脱敏Word文档

        Args:
            file_path: 文件路径
            matches: 敏感信息匹配结果列表
            output_dir: 输出目录
            backup_original: 是否备份原文件

        Returns:
            MaskResult对象
        """
        result = MaskResult(
            source_path=file_path,
            sensitive_count=len(matches)
        )

        try:
            # 尝试导入python-docx库
            try:
                from docx import Document
            except ImportError:
                result.error_message = "缺少python-docx库，请运行: pip install python-docx"
                return result

            # 读取文档
            doc = Document(file_path)
            total_masked = 0
            by_type: Dict[str, int] = {}

            # 创建匹配文本到脱敏后文本的映射
            mask_map: Dict[str, str] = {}
            for match in matches:
                if match.matched_text not in mask_map:
                    mask_map[match.matched_text] = match.masked_text
                    # 统计
                    rule_name = match.rule_name
                    if rule_name not in by_type:
                        by_type[rule_name] = 0
                    by_type[rule_name] += 1

            # 处理段落
            for para in doc.paragraphs:
                for run in para.runs:
                    if run.text:
                        original_text = run.text
                        masked_text = original_text

                        # 替换所有匹配的敏感信息
                        for matched, masked in mask_map.items():
                            if matched in masked_text:
                                count = masked_text.count(matched)
                                masked_text = masked_text.replace(matched, masked)
                                total_masked += count

                        if masked_text != original_text:
                            run.text = masked_text

            # 处理表格
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for para in cell.paragraphs:
                            for run in para.runs:
                                if run.text:
                                    original_text = run.text
                                    masked_text = original_text

                                    for matched, masked in mask_map.items():
                                        if matched in masked_text:
                                            count = masked_text.count(matched)
                                            masked_text = masked_text.replace(matched, masked)
                                            total_masked += count

                                    if masked_text != original_text:
                                        run.text = masked_text

            result.masked_count = total_masked
            result.by_type = by_type

            # 如果没有需要脱敏的内容
            if total_masked == 0:
                result.success = True
                return result

            # 确定输出路径
            if output_dir:
                output_path = Path(output_dir)
                output_path.mkdir(parents=True, exist_ok=True)
                result.output_path = str(output_path / Path(file_path).name)
            else:
                result.output_path = file_path

            # 备份原文件
            if backup_original and result.output_path == file_path:
                backup_path = file_path + self.backup_suffix
                shutil.copy2(file_path, backup_path)
                result.backup_path = backup_path

            # 保存文档
            doc.save(result.output_path)

            result.success = True
            return result

        except Exception as e:
            result.error_message = f"脱敏Word文档失败: {e}"
            return result

    def _mask_xlsx_file(self,
                         file_path: str,
                         matches: List[SensitiveMatch],
                         output_dir: str,
                         backup_original: bool) -> MaskResult:
        """
        脱敏Excel文档

        Args:
            file_path: 文件路径
            matches: 敏感信息匹配结果列表
            output_dir: 输出目录
            backup_original: 是否备份原文件

        Returns:
            MaskResult对象
        """
        result = MaskResult(
            source_path=file_path,
            sensitive_count=len(matches)
        )

        try:
            # 尝试导入openpyxl库
            try:
                from openpyxl import load_workbook
            except ImportError:
                result.error_message = "缺少openpyxl库，请运行: pip install openpyxl"
                return result

            # 读取工作簿（注意：需要可写模式，不能用read_only）
            wb = load_workbook(file_path, data_only=False)
            total_masked = 0
            by_type: Dict[str, int] = {}

            # 创建匹配文本到脱敏后文本的映射
            mask_map: Dict[str, str] = {}
            for match in matches:
                if match.matched_text not in mask_map:
                    mask_map[match.matched_text] = match.masked_text
                    rule_name = match.rule_name
                    if rule_name not in by_type:
                        by_type[rule_name] = 0
                    by_type[rule_name] += 1

            # 遍历所有工作表
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]

                # 遍历所有单元格
                for row in ws.iter_rows():
                    for cell in row:
                        if cell.value is not None:
                            cell_value = str(cell.value)
                            masked_value = cell_value

                            # 替换所有匹配的敏感信息
                            for matched, masked in mask_map.items():
                                if matched in masked_value:
                                    count = masked_value.count(matched)
                                    masked_value = masked_value.replace(matched, masked)
                                    total_masked += count

                            if masked_value != cell_value:
                                # 尝试保持原类型
                                if isinstance(cell.value, int):
                                    try:
                                        cell.value = int(masked_value)
                                    except ValueError:
                                        cell.value = masked_value
                                elif isinstance(cell.value, float):
                                    try:
                                        cell.value = float(masked_value)
                                    except ValueError:
                                        cell.value = masked_value
                                else:
                                    cell.value = masked_value

            result.masked_count = total_masked
            result.by_type = by_type

            # 如果没有需要脱敏的内容
            if total_masked == 0:
                wb.close()
                result.success = True
                return result

            # 确定输出路径
            if output_dir:
                output_path = Path(output_dir)
                output_path.mkdir(parents=True, exist_ok=True)
                result.output_path = str(output_path / Path(file_path).name)
            else:
                result.output_path = file_path

            # 备份原文件
            if backup_original and result.output_path == file_path:
                backup_path = file_path + self.backup_suffix
                shutil.copy2(file_path, backup_path)
                result.backup_path = backup_path

            # 保存工作簿
            wb.save(result.output_path)
            wb.close()

            result.success = True
            return result

        except Exception as e:
            result.error_message = f"脱敏Excel文档失败: {e}"
            return result

    def _mask_pptx_file(self,
                         file_path: str,
                         matches: List[SensitiveMatch],
                         output_dir: str,
                         backup_original: bool) -> MaskResult:
        """
        脱敏PowerPoint文档

        Args:
            file_path: 文件路径
            matches: 敏感信息匹配结果列表
            output_dir: 输出目录
            backup_original: 是否备份原文件

        Returns:
            MaskResult对象
        """
        result = MaskResult(
            source_path=file_path,
            sensitive_count=len(matches)
        )

        try:
            # 尝试导入python-pptx库
            try:
                from pptx import Presentation
            except ImportError:
                result.error_message = "缺少python-pptx库，请运行: pip install python-pptx"
                return result

            # 读取演示文稿
            prs = Presentation(file_path)
            total_masked = 0
            by_type: Dict[str, int] = {}

            # 创建匹配文本到脱敏后文本的映射
            mask_map: Dict[str, str] = {}
            for match in matches:
                if match.matched_text not in mask_map:
                    mask_map[match.matched_text] = match.masked_text
                    rule_name = match.rule_name
                    if rule_name not in by_type:
                        by_type[rule_name] = 0
                    by_type[rule_name] += 1

            # 遍历所有幻灯片
            for slide in prs.slides:
                # 处理形状
                for shape in slide.shapes:
                    # 文本框
                    if hasattr(shape, "text_frame"):
                        text_frame = shape.text_frame
                        for para in text_frame.paragraphs:
                            for run in para.runs:
                                if run.text:
                                    original_text = run.text
                                    masked_text = original_text

                                    for matched, masked in mask_map.items():
                                        if matched in masked_text:
                                            count = masked_text.count(matched)
                                            masked_text = masked_text.replace(matched, masked)
                                            total_masked += count

                                    if masked_text != original_text:
                                        run.text = masked_text

                    # 表格
                    if hasattr(shape, "table"):
                        table = shape.table
                        for row in table.rows:
                            for cell in row.cells:
                                for para in cell.text_frame.paragraphs:
                                    for run in para.runs:
                                        if run.text:
                                            original_text = run.text
                                            masked_text = original_text

                                            for matched, masked in mask_map.items():
                                                if matched in masked_text:
                                                    count = masked_text.count(matched)
                                                    masked_text = masked_text.replace(matched, masked)
                                                    total_masked += count

                                            if masked_text != original_text:
                                                run.text = masked_text

            result.masked_count = total_masked
            result.by_type = by_type

            # 如果没有需要脱敏的内容
            if total_masked == 0:
                result.success = True
                return result

            # 确定输出路径
            if output_dir:
                output_path = Path(output_dir)
                output_path.mkdir(parents=True, exist_ok=True)
                result.output_path = str(output_path / Path(file_path).name)
            else:
                result.output_path = file_path

            # 备份原文件
            if backup_original and result.output_path == file_path:
                backup_path = file_path + self.backup_suffix
                shutil.copy2(file_path, backup_path)
                result.backup_path = backup_path

            # 保存演示文稿
            prs.save(result.output_path)

            result.success = True
            return result

        except Exception as e:
            result.error_message = f"脱敏PowerPoint文档失败: {e}"
            return result

    def batch_mask(self,
                    file_matches: Dict[str, List[SensitiveMatch]],
                    output_dir: str = None,
                    backup_original: bool = None) -> List[MaskResult]:
        """
        批量脱敏处理

        Args:
            file_matches: 字典，key为文件路径，value为该文件的敏感信息匹配列表
            output_dir: 输出目录
            backup_original: 是否备份原文件

        Returns:
            脱敏结果列表
        """
        results: List[MaskResult] = []

        for file_path, matches in file_matches.items():
            result = self.mask_file(file_path, matches, output_dir, backup_original)
            results.append(result)

        return results

    def get_mask_config(self) -> Dict[str, Any]:
        """
        获取脱敏配置

        Returns:
            配置字典
        """
        return {
            "auto_save": self.auto_save,
            "output_dir": self.output_dir,
            "backup_original": self.backup_original,
            "backup_suffix": self.backup_suffix
        }

    def set_output_dir(self, output_dir: str) -> None:
        """
        设置输出目录

        Args:
            output_dir: 输出目录路径
        """
        self.output_dir = output_dir

    def set_backup_enabled(self, enabled: bool) -> None:
        """
        设置是否启用备份

        Args:
            enabled: 是否启用
        """
        self.backup_original = enabled
