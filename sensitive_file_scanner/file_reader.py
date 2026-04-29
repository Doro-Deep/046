# -*- coding: utf-8 -*-
"""
文件读取模块
负责读取各种格式的文件内容，包括文本文档、Office文档、PDF等。

功能：
- 支持多种文件格式读取
- 统一的读取接口
- 错误处理和异常捕获
- 大文件分块读取支持
"""

import os
import io
from typing import Optional, List, Tuple, Dict, Any, Callable
from pathlib import Path
from dataclasses import dataclass


@dataclass
class FileContent:
    """
    文件内容数据类
    存储读取到的文件内容和元信息
    """
    # 文件路径
    file_path: str
    # 文件扩展名
    file_extension: str
    # 原始文本内容
    text: str
    # 是否读取成功
    success: bool
    # 错误信息（如果读取失败）
    error_message: str = ""
    # 文件编码（对于文本文件）
    encoding: str = ""
    # 分段内容（对于大文件）
    segments: List[str] = None
    # 元数据（如Office文档的标题、作者等）
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.segments is None:
            self.segments = []
        if self.metadata is None:
            self.metadata = {}


class FileReader:
    """
    文件读取器类
    负责读取各种格式的文件内容，提供统一的读取接口。
    """

    # 支持的文件格式和对应的读取方法
    SUPPORTED_FORMATS = {
        # 文本文档
        ".txt": "read_text_file",
        ".csv": "read_text_file",
        ".json": "read_text_file",
        ".xml": "read_text_file",
        ".html": "read_text_file",
        ".htm": "read_text_file",
        ".md": "read_text_file",
        ".log": "read_text_file",
        ".ini": "read_text_file",
        ".cfg": "read_text_file",
        ".conf": "read_text_file",
        ".properties": "read_text_file",
        # Office文档 - Word
        ".docx": "read_docx_file",
        ".docm": "read_docx_file",
        # Office文档 - Excel
        ".xlsx": "read_xlsx_file",
        ".xlsm": "read_xlsx_file",
        # Office文档 - PowerPoint
        ".pptx": "read_pptx_file",
        ".pptm": "read_pptx_file",
        # PDF文档
        ".pdf": "read_pdf_file",
    }

    # 尝试的编码列表
    TRY_ENCODINGS = ["utf-8", "gbk", "gb2312", "gb18030", "utf-8-sig", "latin-1"]

    def __init__(self, max_file_size_mb: int = 50, chunk_size: int = 1024 * 1024):
        """
        初始化文件读取器

        Args:
            max_file_size_mb: 最大文件大小（MB），超过则跳过
            chunk_size: 大文件分块读取的块大小（字节）
        """
        self.max_file_size_mb = max_file_size_mb
        self.chunk_size = chunk_size

    def read_file(self, file_path: str) -> FileContent:
        """
        读取文件内容（统一接口）

        Args:
            file_path: 文件路径

        Returns:
            FileContent对象，包含文件内容和元信息
        """
        file_path = str(Path(file_path).resolve())
        file_extension = Path(file_path).suffix.lower()

        # 检查文件是否存在
        if not os.path.exists(file_path):
            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="",
                success=False,
                error_message=f"文件不存在: {file_path}"
            )

        # 检查文件大小
        file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
        if file_size_mb > self.max_file_size_mb:
            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="",
                success=False,
                error_message=f"文件过大 ({file_size_mb:.2f} MB)，超过限制 {self.max_file_size_mb} MB"
            )

        # 根据文件扩展名选择读取方法
        read_method = self.SUPPORTED_FORMATS.get(file_extension)

        if read_method:
            method = getattr(self, read_method, None)
            if method:
                return method(file_path)

        # 对于不支持的格式，尝试作为文本文件读取
        return self.read_text_file(file_path)

    def read_text_file(self, file_path: str) -> FileContent:
        """
        读取文本文件

        Args:
            file_path: 文件路径

        Returns:
            FileContent对象
        """
        file_extension = Path(file_path).suffix.lower()

        try:
            # 尝试多种编码
            content = ""
            used_encoding = ""

            for encoding in self.TRY_ENCODINGS:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        content = f.read()
                        used_encoding = encoding
                        break
                except (UnicodeDecodeError, UnicodeError):
                    continue
                except Exception:
                    continue

            # 如果所有编码都失败，尝试二进制读取并忽略错误
            if not content:
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        used_encoding = "utf-8 (ignore errors)"
                except Exception as e:
                    return FileContent(
                        file_path=file_path,
                        file_extension=file_extension,
                        text="",
                        success=False,
                        error_message=f"读取文本文件失败: {e}"
                    )

            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text=content,
                success=True,
                encoding=used_encoding
            )

        except Exception as e:
            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="",
                success=False,
                error_message=f"读取文件失败: {e}"
            )

    def read_docx_file(self, file_path: str) -> FileContent:
        """
        读取Word文档 (.docx, .docm)

        Args:
            file_path: 文件路径

        Returns:
            FileContent对象
        """
        file_extension = Path(file_path).suffix.lower()

        try:
            # 尝试导入python-docx库
            try:
                from docx import Document
            except ImportError:
                return FileContent(
                    file_path=file_path,
                    file_extension=file_extension,
                    text="",
                    success=False,
                    error_message="缺少python-docx库，请运行: pip install python-docx"
                )

            # 读取文档
            doc = Document(file_path)
            full_text = []
            metadata = {}

            # 提取文档属性
            try:
                core_props = doc.core_properties
                metadata = {
                    "title": core_props.title or "",
                    "author": core_props.author or "",
                    "subject": core_props.subject or "",
                    "keywords": core_props.keywords or "",
                    "created": str(core_props.created) if core_props.created else "",
                    "modified": str(core_props.modified) if core_props.modified else "",
                }
            except Exception:
                pass

            # 提取段落
            for para in doc.paragraphs:
                if para.text.strip():
                    full_text.append(para.text)

            # 提取表格
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        full_text.append(" | ".join(row_text))

            # 提取页眉页脚
            try:
                for section in doc.sections:
                    # 页眉
                    header = section.header
                    for para in header.paragraphs:
                        if para.text.strip():
                            full_text.append(para.text)
                    # 页脚
                    footer = section.footer
                    for para in footer.paragraphs:
                        if para.text.strip():
                            full_text.append(para.text)
            except Exception:
                pass

            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="\n".join(full_text),
                success=True,
                metadata=metadata
            )

        except Exception as e:
            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="",
                success=False,
                error_message=f"读取Word文档失败: {e}"
            )

    def read_xlsx_file(self, file_path: str) -> FileContent:
        """
        读取Excel文档 (.xlsx, .xlsm)

        Args:
            file_path: 文件路径

        Returns:
            FileContent对象
        """
        file_extension = Path(file_path).suffix.lower()

        try:
            # 尝试导入openpyxl库
            try:
                from openpyxl import load_workbook
            except ImportError:
                return FileContent(
                    file_path=file_path,
                    file_extension=file_extension,
                    text="",
                    success=False,
                    error_message="缺少openpyxl库，请运行: pip install openpyxl"
                )

            # 读取工作簿
            wb = load_workbook(file_path, read_only=True, data_only=True)
            full_text = []
            metadata = {}

            # 提取文档属性
            try:
                props = wb.properties
                metadata = {
                    "title": props.title or "",
                    "author": props.creator or "",
                    "description": props.description or "",
                    "keywords": props.keywords or "",
                    "created": str(props.created) if props.created else "",
                    "modified": str(props.modified) if props.modified else "",
                }
            except Exception:
                pass

            # 遍历所有工作表
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                full_text.append(f"=== 工作表: {sheet_name} ===")

                # 读取单元格
                for row in ws.iter_rows(values_only=True):
                    row_text = []
                    for cell in row:
                        if cell is not None:
                            cell_str = str(cell).strip()
                            if cell_str:
                                row_text.append(cell_str)
                    if row_text:
                        full_text.append(" | ".join(row_text))

            wb.close()

            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="\n".join(full_text),
                success=True,
                metadata=metadata
            )

        except Exception as e:
            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="",
                success=False,
                error_message=f"读取Excel文档失败: {e}"
            )

    def read_pptx_file(self, file_path: str) -> FileContent:
        """
        读取PowerPoint文档 (.pptx, .pptm)

        Args:
            file_path: 文件路径

        Returns:
            FileContent对象
        """
        file_extension = Path(file_path).suffix.lower()

        try:
            # 尝试导入python-pptx库
            try:
                from pptx import Presentation
            except ImportError:
                return FileContent(
                    file_path=file_path,
                    file_extension=file_extension,
                    text="",
                    success=False,
                    error_message="缺少python-pptx库，请运行: pip install python-pptx"
                )

            # 读取演示文稿
            prs = Presentation(file_path)
            full_text = []
            metadata = {}

            # 提取文档属性
            try:
                core_props = prs.core_properties
                metadata = {
                    "title": core_props.title or "",
                    "author": core_props.author or "",
                    "subject": core_props.subject or "",
                    "keywords": core_props.keywords or "",
                    "created": str(core_props.created) if core_props.created else "",
                    "modified": str(core_props.modified) if core_props.modified else "",
                }
            except Exception:
                pass

            # 遍历所有幻灯片
            for slide_num, slide in enumerate(prs.slides, 1):
                full_text.append(f"=== 第 {slide_num} 页 ===")

                # 提取形状中的文本
                for shape in slide.shapes:
                    # 文本框
                    if hasattr(shape, "text") and shape.text.strip():
                        full_text.append(shape.text.strip())

                    # 表格
                    if hasattr(shape, "table"):
                        table = shape.table
                        for row in table.rows:
                            row_text = []
                            for cell in row.cells:
                                if cell.text.strip():
                                    row_text.append(cell.text.strip())
                            if row_text:
                                full_text.append(" | ".join(row_text))

            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="\n".join(full_text),
                success=True,
                metadata=metadata
            )

        except Exception as e:
            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="",
                success=False,
                error_message=f"读取PowerPoint文档失败: {e}"
            )

    def read_pdf_file(self, file_path: str) -> FileContent:
        """
        读取PDF文档

        Args:
            file_path: 文件路径

        Returns:
            FileContent对象
        """
        file_extension = Path(file_path).suffix.lower()

        try:
            # 首先尝试使用pdfplumber（更强大）
            pdfplumber_available = False
            try:
                import pdfplumber
                pdfplumber_available = True
            except ImportError:
                pass

            # 然后尝试PyPDF2
            pypdf2_available = False
            try:
                import PyPDF2
                pypdf2_available = True
            except ImportError:
                pass

            if not pdfplumber_available and not pypdf2_available:
                return FileContent(
                    file_path=file_path,
                    file_extension=file_extension,
                    text="",
                    success=False,
                    error_message="缺少PDF处理库，请运行: pip install pdfplumber PyPDF2"
                )

            full_text = []
            metadata = {}

            # 优先使用pdfplumber
            if pdfplumber_available:
                try:
                    with pdfplumber.open(file_path) as pdf:
                        # 提取元数据
                        try:
                            info = pdf.metadata
                            if info:
                                metadata = {
                                    "title": info.get("Title", "") or "",
                                    "author": info.get("Author", "") or "",
                                    "subject": info.get("Subject", "") or "",
                                    "keywords": info.get("Keywords", "") or "",
                                    "creator": info.get("Creator", "") or "",
                                    "producer": info.get("Producer", "") or "",
                                }
                        except Exception:
                            pass

                        # 提取文本
                        for page_num, page in enumerate(pdf.pages, 1):
                            page_text = page.extract_text()
                            if page_text and page_text.strip():
                                full_text.append(f"=== 第 {page_num} 页 ===")
                                full_text.append(page_text.strip())
                except Exception as e:
                    # 如果pdfplumber失败，尝试PyPDF2
                    if pypdf2_available:
                        pass
                    else:
                        return FileContent(
                            file_path=file_path,
                            file_extension=file_extension,
                            text="",
                            success=False,
                            error_message=f"读取PDF文档失败: {e}"
                        )

            # 如果pdfplumber没有成功提取文本，或者不可用，使用PyPDF2
            if not full_text and pypdf2_available:
                try:
                    with open(file_path, 'rb') as f:
                        reader = PyPDF2.PdfReader(f)

                        # 提取元数据
                        try:
                            info = reader.metadata
                            if info:
                                metadata = {
                                    "title": info.get("/Title", "") or "",
                                    "author": info.get("/Author", "") or "",
                                    "subject": info.get("/Subject", "") or "",
                                    "creator": info.get("/Creator", "") or "",
                                    "producer": info.get("/Producer", "") or "",
                                }
                        except Exception:
                            pass

                        # 提取文本
                        for page_num in range(len(reader.pages)):
                            page = reader.pages[page_num]
                            page_text = page.extract_text()
                            if page_text and page_text.strip():
                                full_text.append(f"=== 第 {page_num + 1} 页 ===")
                                full_text.append(page_text.strip())
                except Exception as e:
                    return FileContent(
                        file_path=file_path,
                        file_extension=file_extension,
                        text="",
                        success=False,
                        error_message=f"读取PDF文档失败: {e}"
                    )

            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="\n".join(full_text),
                success=True,
                metadata=metadata
            )

        except Exception as e:
            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="",
                success=False,
                error_message=f"读取PDF文档失败: {e}"
            )

    def is_supported_format(self, file_extension: str) -> bool:
        """
        检查是否支持指定的文件格式

        Args:
            file_extension: 文件扩展名（如 ".txt"）

        Returns:
            是否支持
        """
        return file_extension.lower() in self.SUPPORTED_FORMATS

    def get_supported_formats(self) -> List[str]:
        """
        获取所有支持的文件格式

        Returns:
            文件扩展名列表
        """
        return list(self.SUPPORTED_FORMATS.keys())

    def read_file_in_chunks(self, file_path: str, callback: Callable[[str, int], None] = None) -> FileContent:
        """
        分块读取大文件

        Args:
            file_path: 文件路径
            callback: 回调函数，参数为(文本块, 块序号)

        Returns:
            FileContent对象
        """
        file_extension = Path(file_path).suffix.lower()

        try:
            # 检查文件大小
            file_size = os.path.getsize(file_path)
            segments = []
            total_text = []

            # 对于文本文件，分块读取
            if self.is_supported_format(file_extension) and file_extension in [
                ".txt", ".csv", ".json", ".xml", ".html", ".md", ".log"
            ]:
                # 尝试多种编码
                used_encoding = "utf-8"
                for encoding in self.TRY_ENCODINGS:
                    try:
                        with open(file_path, 'r', encoding=encoding) as f:
                            # 测试读取
                            f.read(100)
                            f.seek(0)
                            used_encoding = encoding
                            break
                    except Exception:
                        continue

                # 分块读取
                chunk_num = 0
                with open(file_path, 'r', encoding=used_encoding, errors='ignore') as f:
                    while True:
                        chunk = f.read(self.chunk_size)
                        if not chunk:
                            break

                        segments.append(chunk)
                        total_text.append(chunk)

                        if callback:
                            callback(chunk, chunk_num)

                        chunk_num += 1

                return FileContent(
                    file_path=file_path,
                    file_extension=file_extension,
                    text="".join(total_text),
                    success=True,
                    encoding=used_encoding,
                    segments=segments
                )
            else:
                # 对于其他格式，使用普通读取
                return self.read_file(file_path)

        except Exception as e:
            return FileContent(
                file_path=file_path,
                file_extension=file_extension,
                text="",
                success=False,
                error_message=f"分块读取文件失败: {e}"
            )
