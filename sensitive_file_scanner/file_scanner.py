# -*- coding: utf-8 -*-
"""
文件扫描模块
负责遍历目录、过滤文件、应用白名单等。

功能：
- 支持自定义路径扫描
- 支持深度限制扫描
- 支持文件类型过滤
- 支持白名单过滤
- 支持忽略目录设置
- 提供扫描进度回调
"""

import os
from typing import List, Optional, Callable, Dict, Any
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ScanResult:
    """
    扫描结果数据类
    存储文件扫描的结果信息
    """
    # 文件路径
    file_path: str
    # 文件扩展名
    file_extension: str
    # 文件大小（字节）
    file_size: int
    # 修改时间
    modified_time: datetime
    # 是否符合扫描条件
    is_eligible: bool
    # 不符合条件的原因
    ineligible_reason: str = ""
    # 是否在白名单中
    is_whitelisted: bool = False


@dataclass
class ScanSummary:
    """
    扫描摘要数据类
    存储扫描的统计信息
    """
    # 扫描开始时间
    start_time: datetime = field(default_factory=datetime.now)
    # 扫描结束时间
    end_time: datetime = None
    # 扫描的总文件数
    total_files: int = 0
    # 扫描的总目录数
    total_dirs: int = 0
    # 符合条件的文件数
    eligible_files: int = 0
    # 被忽略的文件数
    ignored_files: int = 0
    # 白名单中的文件数
    whitelisted_files: int = 0
    # 按扩展名统计
    by_extension: Dict[str, int] = field(default_factory=dict)
    # 扫描的路径列表
    scanned_paths: List[str] = field(default_factory=list)

    @property
    def duration_seconds(self) -> float:
        """
        扫描持续时间（秒）
        """
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0


class FileScanner:
    """
    文件扫描器类
    负责遍历目录、过滤文件、应用白名单等。
    """

    def __init__(self, config_manager: Any = None):
        """
        初始化文件扫描器

        Args:
            config_manager: 配置管理器实例，如果为None则使用默认配置
        """
        self.config_manager = config_manager
        self._load_config()

    def _load_config(self) -> None:
        """
        从配置管理器加载配置
        使用安全的接口访问方式，避免因缺少方法而崩溃
        """
        # 默认配置
        self.file_types = [
            ".txt", ".csv", ".json", ".xml", ".html", ".md",
            ".docx", ".docm", ".xlsx", ".xlsm", ".pptx", ".pptm", ".pdf"
        ]
        self.ignore_dirs = {
            ".git", ".svn", ".idea", ".vscode", "__pycache__",
            "node_modules", "venv", ".venv", "env", "dist", "build", "target"
        }
        self.max_file_size_mb = 50
        self.scan_depth = -1

        # 安全地从 config_manager 加载配置
        if self.config_manager:
            # 检查并获取文件类型
            if hasattr(self.config_manager, 'get_all_file_types'):
                try:
                    file_types = self.config_manager.get_all_file_types()
                    if isinstance(file_types, list) and file_types:
                        self.file_types = file_types
                except Exception as e:
                    print(f"警告：获取文件类型配置失败，使用默认值: {e}")

            # 检查并获取忽略目录
            if hasattr(self.config_manager, 'get_ignore_dirs'):
                try:
                    ignore_dirs = self.config_manager.get_ignore_dirs()
                    if isinstance(ignore_dirs, list):
                        self.ignore_dirs = set(ignore_dirs)
                except Exception as e:
                    print(f"警告：获取忽略目录配置失败，使用默认值: {e}")

            # 检查并获取最大文件大小
            if hasattr(self.config_manager, 'get_max_file_size'):
                try:
                    max_size = self.config_manager.get_max_file_size()
                    if isinstance(max_size, (int, float)) and max_size > 0:
                        self.max_file_size_mb = max_size
                except Exception as e:
                    print(f"警告：获取最大文件大小配置失败，使用默认值: {e}")

            # 检查并获取扫描深度
            if hasattr(self.config_manager, 'get_scan_depth'):
                try:
                    scan_depth = self.config_manager.get_scan_depth()
                    if isinstance(scan_depth, int):
                        self.scan_depth = scan_depth
                except Exception as e:
                    print(f"警告：获取扫描深度配置失败，使用默认值: {e}")

    def scan(self, 
             scan_paths: List[str] = None,
             file_types: List[str] = None,
             scan_depth: int = None,
             callback: Callable[[ScanResult, int, int], None] = None) -> tuple:
        """
        扫描文件

        Args:
            scan_paths: 要扫描的路径列表，如果为None则使用配置中的路径
            file_types: 要扫描的文件类型列表，如果为None则使用配置中的类型
            scan_depth: 扫描深度，如果为None则使用配置中的深度
            callback: 回调函数，参数为(扫描结果, 当前文件数, 总文件数)

        Returns:
            (符合条件的文件路径列表, 扫描摘要)
        """
        summary = ScanSummary()
        eligible_files: List[str] = []

        # 确定扫描路径
        if scan_paths is None:
            if self.config_manager:
                # 安全获取配置
                if hasattr(self.config_manager, 'get'):
                    try:
                        scan_paths = self.config_manager.get("scan.scan_paths", [])
                    except Exception:
                        scan_paths = []
                else:
                    scan_paths = []
            else:
                scan_paths = []

        # 如果没有指定路径，使用当前目录
        if not scan_paths:
            scan_paths = [os.getcwd()]

        # 确定文件类型
        if file_types is None:
            file_types = self.file_types

        # 转换为集合，方便快速查找
        file_types_set = {ext.lower() for ext in file_types}

        # 确定扫描深度
        if scan_depth is None:
            scan_depth = self.scan_depth

        # 预先估算总文件数（用于进度回调）
        estimated_total = 0
        if callback:
            try:
                estimated_total = self._estimate_file_count(scan_paths, scan_depth)
            except Exception:
                estimated_total = 0

        # 遍历所有扫描路径
        for base_path in scan_paths:
            base_path = str(Path(base_path).resolve())
            summary.scanned_paths.append(base_path)

            # 检查路径是否存在
            if not os.path.exists(base_path):
                continue

            # 如果是文件，直接处理
            if os.path.isfile(base_path):
                result = self._check_file(base_path, file_types_set)
                summary.total_files += 1

                if result.is_eligible:
                    eligible_files.append(base_path)
                    summary.eligible_files += 1
                else:
                    summary.ignored_files += 1

                if result.is_whitelisted:
                    summary.whitelisted_files += 1

                # 更新扩展名统计
                ext = result.file_extension.lower()
                if ext not in summary.by_extension:
                    summary.by_extension[ext] = 0
                summary.by_extension[ext] += 1

                if callback:
                    callback(result, summary.total_files, estimated_total)

                continue

            # 如果是目录，递归遍历
            if os.path.isdir(base_path):
                for root, dirs, files in os.walk(base_path):
                    # 计算当前深度
                    rel_path = os.path.relpath(root, base_path)
                    if rel_path == ".":
                        current_depth = 0
                    else:
                        current_depth = rel_path.count(os.sep) + 1

                    # 检查深度限制
                    if scan_depth >= 0 and current_depth > scan_depth:
                        # 清空目录列表，防止进一步递归
                        dirs[:] = []
                        continue

                    summary.total_dirs += 1

                    # 过滤忽略的目录
                    dirs[:] = [d for d in dirs if d not in self.ignore_dirs]

                    # 处理文件
                    for filename in files:
                        file_path = os.path.join(root, filename)
                        result = self._check_file(file_path, file_types_set)
                        summary.total_files += 1

                        if result.is_eligible:
                            eligible_files.append(file_path)
                            summary.eligible_files += 1
                        else:
                            summary.ignored_files += 1

                        if result.is_whitelisted:
                            summary.whitelisted_files += 1

                        # 更新扩展名统计
                        ext = result.file_extension.lower()
                        if ext not in summary.by_extension:
                            summary.by_extension[ext] = 0
                        summary.by_extension[ext] += 1

                        if callback:
                            callback(result, summary.total_files, estimated_total)

        # 设置结束时间
        summary.end_time = datetime.now()

        return eligible_files, summary

    def _check_file(self, file_path: str, file_types_set: set) -> ScanResult:
        """
        检查文件是否符合扫描条件

        Args:
            file_path: 文件路径
            file_types_set: 允许的文件类型集合

        Returns:
            ScanResult对象
        """
        file_extension = Path(file_path).suffix.lower()
        is_eligible = True
        ineligible_reason = ""
        is_whitelisted = False

        try:
            # 获取文件信息
            file_stat = os.stat(file_path)
            file_size = file_stat.st_size
            modified_time = datetime.fromtimestamp(file_stat.st_mtime)

            # 检查白名单（安全调用）
            if self.config_manager:
                try:
                    # 检查方法是否存在
                    if hasattr(self.config_manager, 'is_file_in_whitelist'):
                        is_whitelisted = self.config_manager.is_file_in_whitelist(file_path)
                        if is_whitelisted:
                            is_eligible = False
                            ineligible_reason = "文件在白名单中"
                except Exception as e:
                    # 白名单检查失败时，默认不标记为白名单，继续扫描
                    # 这样即使白名单逻辑有问题，也不会影响整体扫描
                    print(f"警告：白名单检查失败，将继续扫描该文件: {e}")

            # 检查文件类型
            if is_eligible and file_types_set:
                if file_extension not in file_types_set:
                    is_eligible = False
                    ineligible_reason = f"文件类型不支持: {file_extension}"

            # 检查文件大小
            if is_eligible:
                file_size_mb = file_size / (1024 * 1024)
                if file_size_mb > self.max_file_size_mb:
                    is_eligible = False
                    ineligible_reason = f"文件过大: {file_size_mb:.2f} MB"

            return ScanResult(
                file_path=file_path,
                file_extension=file_extension,
                file_size=file_size,
                modified_time=modified_time,
                is_eligible=is_eligible,
                ineligible_reason=ineligible_reason,
                is_whitelisted=is_whitelisted
            )

        except Exception as e:
            return ScanResult(
                file_path=file_path,
                file_extension=file_extension,
                file_size=0,
                modified_time=datetime.now(),
                is_eligible=False,
                ineligible_reason=f"无法访问文件: {e}",
                is_whitelisted=False
            )

    def scan_with_progress(self,
                           scan_paths: List[str] = None,
                           file_types: List[str] = None,
                           scan_depth: int = None) -> tuple:
        """
        带进度显示的扫描（用于命令行）

        Args:
            scan_paths: 要扫描的路径列表
            file_types: 要扫描的文件类型列表
            scan_depth: 扫描深度

        Returns:
            (符合条件的文件路径列表, 扫描摘要)
        """
        try:
            from tqdm import tqdm
            HAS_TQDM = True
        except ImportError:
            HAS_TQDM = False

        files_scanned = 0
        pbar = None

        def progress_callback(result, current, total):
            nonlocal files_scanned, pbar
            files_scanned = current
            if HAS_TQDM and pbar:
                pbar.update(1)

        # 先估算文件总数（简化处理）
        estimated_total = self._estimate_file_count(scan_paths, scan_depth)

        if HAS_TQDM and estimated_total > 0:
            pbar = tqdm(total=estimated_total, desc="扫描文件", unit="file")

        try:
            result = self.scan(scan_paths, file_types, scan_depth, progress_callback)
            return result
        finally:
            if pbar:
                pbar.close()

    def _estimate_file_count(self, scan_paths: List[str] = None, scan_depth: int = None) -> int:
        """
        估算文件总数（快速遍历，不检查详细条件）

        Args:
            scan_paths: 扫描路径
            scan_depth: 扫描深度，-1表示无限深度

        Returns:
            估算的文件数
        """
        if scan_paths is None:
            scan_paths = [os.getcwd()]

        # 确定扫描深度
        if scan_depth is None:
            scan_depth = self.scan_depth

        count = 0
        for base_path in scan_paths:
            base_path = str(Path(base_path).resolve())

            if not os.path.exists(base_path):
                continue

            if os.path.isfile(base_path):
                count += 1
            elif os.path.isdir(base_path):
                for root, dirs, files in os.walk(base_path):
                    # 计算当前深度
                    rel_path = os.path.relpath(root, base_path)
                    if rel_path == ".":
                        current_depth = 0
                    else:
                        current_depth = rel_path.count(os.sep) + 1

                    # 检查深度限制
                    if scan_depth >= 0 and current_depth > scan_depth:
                        # 清空目录列表，防止进一步递归
                        dirs[:] = []
                        continue

                    # 过滤忽略的目录
                    dirs[:] = [d for d in dirs if d not in self.ignore_dirs]
                    count += len(files)

                    # 限制估算数量，避免太久
                    if count > 10000:
                        return count

        return count

    def get_file_types(self) -> List[str]:
        """
        获取支持的文件类型

        Returns:
            文件扩展名列表
        """
        return self.file_types.copy()

    def set_file_types(self, file_types: List[str]) -> None:
        """
        设置文件类型

        Args:
            file_types: 文件扩展名列表
        """
        self.file_types = [ext.lower() for ext in file_types]

    def add_file_type(self, extension: str) -> None:
        """
        添加文件类型

        Args:
            extension: 文件扩展名（如 ".txt"）
        """
        ext = extension.lower()
        if ext not in self.file_types:
            self.file_types.append(ext)

    def remove_file_type(self, extension: str) -> bool:
        """
        移除文件类型

        Args:
            extension: 文件扩展名

        Returns:
            是否移除成功
        """
        ext = extension.lower()
        if ext in self.file_types:
            self.file_types.remove(ext)
            return True
        return False

    def add_ignore_dir(self, dir_name: str) -> None:
        """
        添加忽略的目录

        Args:
            dir_name: 目录名
        """
        self.ignore_dirs.add(dir_name)

    def remove_ignore_dir(self, dir_name: str) -> bool:
        """
        移除忽略的目录

        Args:
            dir_name: 目录名

        Returns:
            是否移除成功
        """
        if dir_name in self.ignore_dirs:
            self.ignore_dirs.remove(dir_name)
            return True
        return False

    def get_ignore_dirs(self) -> List[str]:
        """
        获取忽略的目录列表

        Returns:
            目录名列表
        """
        return list(self.ignore_dirs)
