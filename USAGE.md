# 本地敏感文件脱敏工具 - 使用教程

## 目录
- [项目简介](#项目简介)
- [功能特点](#功能特点)
- [环境要求](#环境要求)
- [安装步骤](#安装步骤)
- [快速开始](#快速开始)
- [详细使用指南](#详细使用指南)
- [配置说明](#配置说明)
- [示例演示](#示例演示)
- [常见问题](#常见问题)

---

## 项目简介

本地敏感文件脱敏工具是一个用于检测和脱敏文件中敏感信息的Python工具。它可以自动扫描指定路径下的文件，识别其中的敏感信息（如手机号、身份证号、银行卡号等），并提供自动脱敏功能。

### 支持的敏感信息类型

| 类型 | 示例 | 脱敏效果 |
|------|------|----------|
| 手机号 | 13812345678 | 138****5678 |
| 身份证号 | 110101199001011234 | 110101********1234 |
| 银行卡号 | 6222021234567890123 | 6222********0123 |
| 邮箱地址 | example@test.com | ex***@test.com |

### 支持的文件格式

- **文本文档**: `.txt`, `.csv`, `.json`, `.xml`, `.html`, `.md`, `.log`, `.ini` 等
- **Office文档**: `.docx`, `.docm`, `.xlsx`, `.xlsm`, `.pptx`, `.pptm`
- **PDF文档**: `.pdf`（只读检测）

---

## 环境要求

- Python 3.7 或更高版本
- pip 包管理器

### 可选依赖

以下依赖为可选，但推荐安装以获得完整功能：

| 依赖包 | 用途 | 必需 |
|--------|------|------|
| python-docx | 处理Word文档 | 否 |
| openpyxl | 处理Excel文档 | 否 |
| python-pptx | 处理PowerPoint文档 | 否 |
| PyPDF2 | 处理PDF文档 | 否 |
| pdfplumber | 更强大的PDF处理 | 否 |
| PyYAML | 读取YAML配置文件 | 否 |
| colorama | 终端彩色输出 | 否 |
| tqdm | 进度条显示 | 否 |
| pandas | 生成Excel报告 | 否 |

---

## 安装步骤

### 步骤1: 检查Python环境

```bash
python --version
# 或
python3 --version
```

确保Python版本 >= 3.7

### 步骤2: 安装依赖

进入项目目录，运行以下命令安装所有依赖：

```bash
pip install -r requirements.txt
```

或者只安装核心依赖：

```bash
pip install PyYAML colorama tqdm
```

如果需要处理Office文档，额外安装：

```bash
pip install python-docx openpyxl python-pptx
```

如果需要处理PDF文档，额外安装：

```bash
pip install PyPDF2 pdfplumber
```

如果需要生成Excel报告，额外安装：

```bash
pip install pandas openpyxl
```

### 步骤3: 验证安装

运行以下命令验证安装是否成功：

```bash
python main.py --help
```

如果显示帮助信息，说明安装成功。

---

## 快速开始

### 示例1: 扫描当前目录（只检测，不脱敏）

```bash
python main.py
```

### 示例2: 扫描指定目录

```bash
python main.py --scan ./my_files
# 或
python main.py ./my_files
```

### 示例3: 扫描并脱敏

```bash
python main.py --scan ./my_files --mask
```

### 示例4: 脱敏并保存到指定目录（不修改原文件）

```bash
python main.py --scan ./my_files --mask --output ./masked_files
```

### 示例5: 生成HTML格式报告

```bash
python main.py --scan ./my_files --report html
```

### 示例6: 使用自定义配置文件

```bash
python main.py --config my_config.yaml
```

---

## 详细使用指南

### 命令行参数说明

```
usage: main.py [-h] [--scan SCAN_PATHS] [--config CONFIG] [--depth DEPTH]
               [--types TYPES] [--mask] [--no-report] [--report REPORT]
               [--output OUTPUT] [--report-dir REPORT_DIR] [--no-backup]
               [--list-rules] [--list-types] [--verbose] [--quiet]
               [paths ...]

本地敏感文件脱敏工具 - 检测并脱敏文件中的敏感信息

位置参数:
  paths                 要扫描的路径（多个路径用空格分隔）

可选参数:
  -h, --help            显示帮助信息
  --scan SCAN_PATHS, -s SCAN_PATHS
                        要扫描的路径（可多次使用）
  --config CONFIG, -c CONFIG
                        配置文件路径（默认: config.yaml）
  --depth DEPTH, -d DEPTH
                        扫描深度（-1表示无限）
  --types TYPES, -t TYPES
                        要扫描的文件类型，逗号分隔
  --mask, -m            执行脱敏处理（默认只检测不脱敏）
  --no-report           不生成检测报告
  --report REPORT, -r REPORT
                        报告格式（txt, json, html, excel）
  --output OUTPUT, -o OUTPUT
                        脱敏文件输出目录
  --report-dir REPORT_DIR
                        报告输出目录
  --no-backup           不备份原文件
  --list-rules          列出当前启用的检测规则
  --list-types          列出支持的文件类型
  --verbose, -v         显示详细输出
  --quiet, -q           安静模式，只显示关键信息
```

### 常用参数组合

#### 1. 基本扫描
```bash
# 扫描当前目录
python main.py

# 扫描指定目录
python main.py /path/to/scan

# 扫描多个目录
python main.py /path/one /path/two
```

#### 2. 控制扫描深度
```bash
# 只扫描当前目录（不递归）
python main.py --depth 0

# 扫描2层深度
python main.py --depth 2

# 无限深度（默认）
python main.py --depth -1
```

#### 3. 指定文件类型
```bash
# 只扫描文本文件
python main.py --types .txt,.md,.csv

# 只扫描Office文档
python main.py --types .docx,.xlsx,.pptx
```

#### 4. 脱敏操作
```bash
# 直接修改原文件（会自动备份）
python main.py --scan ./data --mask

# 保存到新目录（不修改原文件）
python main.py --scan ./data --mask --output ./masked

# 不备份原文件（谨慎使用）
python main.py --scan ./data --mask --no-backup
```

#### 5. 报告生成
```bash
# 生成默认格式报告（txt + json）
python main.py --scan ./data

# 只生成HTML报告
python main.py --scan ./data --report html

# 生成多种格式
python main.py --scan ./data --report txt --report json --report html

# 指定报告目录
python main.py --scan ./data --report-dir ./my_reports

# 不生成报告
python main.py --scan ./data --no-report
```

#### 6. 查看信息
```bash
# 查看启用的检测规则
python main.py --list-rules

# 查看支持的文件类型
python main.py --list-types

# 详细输出模式
python main.py --scan ./data --verbose

# 安静模式
python main.py --scan ./data --quiet
```

---

## 配置说明

### 配置文件结构

配置文件 `config.yaml` 包含以下主要部分：

```yaml
# 扫描配置
scan:
  scan_paths: []           # 默认扫描路径
  scan_depth: -1           # 扫描深度
  file_types: [...]        # 扫描的文件类型
  max_file_size: 50        # 最大文件大小（MB）
  ignore_dirs: [...]       # 忽略的目录

# 敏感信息检测规则
sensitive_rules:
  phone:                   # 手机号规则
    enabled: true
    name: "手机号"
    pattern: '正则表达式'
    mask_method: "mask"    # 脱敏方式
    ...
  
  id_card:                 # 身份证号规则
    ...
  
  bank_card:               # 银行卡号规则
    ...
  
  email:                   # 邮箱地址规则
    ...

# 白名单配置
whitelist:
  files: []                # 白名单文件
  dirs: []                 # 白名单目录
  content: []              # 白名单内容
  patterns: []             # 白名单正则

# 脱敏配置
mask:
  auto_save: true          # 自动保存
  output_dir: ""           # 输出目录
  backup_original: true    # 备份原文件
  backup_suffix: ".backup" # 备份后缀

# 报告配置
report:
  enabled: true            # 启用报告
  formats: ["txt", "json"] # 报告格式
  output_dir: "./reports"  # 报告目录
  ...
```

### 自定义检测规则

你可以在配置文件中添加或修改检测规则。例如，添加一个自定义规则：

```yaml
sensitive_rules:
  # 自定义规则：检测工号
  employee_id:
    enabled: true
    name: "工号"
    # 匹配格式：EMP-00001 或 EMP00001
    pattern: 'EMP[-]?\d{5}'
    mask_method: "mask"
    # 打码规则：保留前3位和后2位
    mask_pattern: "${1}***${2}"
    mask_regex: '(EMP[-]?\d{1})\d{2}(\d{2})'
    replace_text: "[工号已脱敏]"
```

### 白名单配置

#### 文件白名单
```yaml
whitelist:
  files:
    - "/path/to/safe_file.txt"
    - "/path/to/another/file.docx"
```

#### 目录白名单
```yaml
whitelist:
  dirs:
    - "/path/to/safe_directory"
    - "/path/to/backup"
```

#### 内容白名单
```yaml
whitelist:
  content:
    - "测试手机号13800000000"
    - "示例身份证号"
```

#### 正则白名单
```yaml
whitelist:
  patterns:
    - '1380000\d{4}'  # 匹配特定号段
    - 'test.*@example\.com'  # 测试邮箱
```

---

## 示例演示

### 示例1: 创建测试文件

创建一个包含敏感信息的测试文件 `test_data/sample.txt`：

```txt
这是一个测试文件，包含以下敏感信息：

个人信息：
姓名：张三
手机号：13812345678
身份证号：110101199001011234

联系信息：
邮箱：zhangsan@example.com
备用手机：+8613987654321

财务信息：
银行卡号：6222021234567890123
开户行：中国工商银行
```

### 示例2: 检测敏感信息

运行检测命令：

```bash
python main.py --scan test_data
```

预期输出：

```
╔══════════════════════════════════════════════════════════════╗
║           本地敏感文件脱敏工具 v1.0.0                          ║
╚══════════════════════════════════════════════════════════════╝

[INFO] 使用配置文件: config.yaml
[INFO] 开始扫描文件...
扫描文件: 100%|████████████████████| 1/1 [00:00<00:00, 100.00file/s]

[INFO] 扫描完成!
  扫描文件总数: 1
  扫描目录总数: 1
  符合条件的文件: 1
  耗时: 0.01 秒

[INFO] 开始检测敏感信息...
检测文件: 100%|████████████████████| 1/1 [00:00<00:00, 50.00file/s]

发现敏感信息: test_data/sample.txt
  检测到 4 条敏感信息:
    1. [手机号]
       原始: 13812345678
       脱敏: 138****5678
       上下文: ...姓名：张三
手机号：[13812345678]
身份证号：110...
    ...

[INFO] 敏感信息检测完成!
  包含敏感信息的文件数: 1
  检测到的敏感信息总数: 4

[INFO] 未启用脱敏模式，只进行了检测。使用 --mask 参数执行脱敏。

[INFO] 生成检测报告...
[SUCCESS] 报告已生成: reports/scan_report_20260429_143000.txt
[SUCCESS] 报告已生成: reports/scan_report_20260429_143000.json

[SUCCESS] 任务完成!

运行统计:
  总耗时: 2.34 秒
  扫描文件数: 1
  检测文件数: 1
  敏感文件数: 1
  敏感信息数: 4
```

### 示例3: 执行脱敏处理

运行脱敏命令：

```bash
python main.py --scan test_data --mask --output masked_data
```

查看脱敏后的文件 `masked_data/sample.txt`：

```txt
这是一个测试文件，包含以下敏感信息：

个人信息：
姓名：张三
手机号：138****5678
身份证号：110101********1234

联系信息：
邮箱：zh***@example.com
备用手机：+86139****4321

财务信息：
银行卡号：6222********0123
开户行：中国工商银行
```

### 示例4: 查看生成的报告

查看生成的JSON报告 `reports/scan_report_*.json`：

```json
{
  "generated_at": "2026-04-29T14:30:00",
  "summary": {
    "total_files": 1,
    "total_dirs": 1,
    "sensitive_file_count": 1,
    "total_sensitive_count": 4,
    "by_type": {
      "手机号": 2,
      "身份证号": 1,
      "银行卡号": 1,
      "邮箱地址": 1
    }
  },
  "results": [
    {
      "file_path": "test_data/sample.txt",
      "matches_count": 4,
      "matches": [
        {
          "matched_text": "13812345678",
          "rule_name": "手机号",
          "masked_text": "138****5678",
          ...
        }
      ]
    }
  ]
}
```

---

## 常见问题

### Q1: 为什么某些Office文档无法读取？

**A:** 确保已安装对应的依赖包：
```bash
pip install python-docx openpyxl python-pptx
```

注意：旧版Office格式（.doc, .xls, .ppt）不支持，建议转换为新版格式（.docx, .xlsx, .pptx）。

### Q2: 为什么PDF文件无法脱敏？

**A:** PDF文件通常是二进制格式，直接修改可能会破坏文件结构。当前版本只支持PDF文件的敏感信息检测，不支持直接脱敏。建议：
1. 将PDF转换为Word或文本格式
2. 脱敏后再转换回PDF

### Q3: 如何提高扫描速度？

**A:** 可以通过以下方式优化：
1. 限制扫描深度：`--depth 2`
2. 指定文件类型：`--types .txt,.docx`
3. 排除大文件：修改配置中的 `max_file_size`
4. 使用SSD硬盘

### Q4: 如何添加自定义的敏感信息规则？

**A:** 在 `config.yaml` 的 `sensitive_rules` 部分添加新规则，参考 [配置说明](#配置说明) 中的示例。

### Q5: 脱敏后的文件无法打开？

**A:** 可能的原因：
1. Office文档在处理过程中出现格式问题
2. 大文件处理超时

建议：
1. 先在测试文件上验证
2. 使用 `--output` 参数将脱敏文件保存到新目录
3. 启用备份功能（默认启用）

### Q6: 如何恢复被误脱敏的文件？

**A:** 如果启用了备份功能（默认），原文件会被保存为 `.backup` 后缀。恢复方法：
```bash
# 重命名备份文件
mv original.txt.backup original.txt
```

### Q7: 支持哪些编码的文本文件？

**A:** 自动尝试以下编码：
- UTF-8 (含BOM)
- GBK / GB2312 / GB18030
- Latin-1

如果所有编码都失败，会使用 UTF-8 并忽略解码错误。

---

## 技术架构

### 模块结构

```
sensitive_file_scanner/
├── __init__.py          # 模块初始化
├── config_manager.py    # 配置管理
├── sensitive_detector.py # 敏感信息检测
├── file_reader.py       # 文件读取
├── file_scanner.py      # 文件扫描
├── mask_processor.py    # 脱敏处理
└── report_generator.py  # 报告生成
```

### 处理流程

```
1. 扫描文件
   └── file_scanner.py → 遍历目录，过滤文件

2. 读取内容
   └── file_reader.py → 支持多种格式读取

3. 检测敏感信息
   └── sensitive_detector.py → 正则表达式匹配

4. 脱敏处理（可选）
   └── mask_processor.py → 打码/替换/删除

5. 生成报告（可选）
   └── report_generator.py → 多种格式输出
```

---

## 扩展开发

### 添加新的文件格式支持

在 `file_reader.py` 中添加新的读取方法：

```python
def read_my_format_file(self, file_path: str) -> FileContent:
    """
    读取自定义格式文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        FileContent对象
    """
    # 实现读取逻辑
    pass
```

然后在 `SUPPORTED_FORMATS` 中添加映射：

```python
SUPPORTED_FORMATS = {
    # ... 现有格式
    ".myext": "read_my_format_file",
}
```

### 添加新的脱敏方式

在 `mask_processor.py` 的 `mask_text` 方法中添加新的处理逻辑：

```python
# 在敏感信息检测规则配置中
# mask_method: "custom"

# 在代码中处理
if mask_method == "custom":
    # 自定义脱敏逻辑
    pass
```

---

## 许可证

本工具仅供学习和研究使用，请在合法合规的范围内使用。

---

## 联系方式

如有问题或建议，请通过以下方式联系：
- 提交Issue到项目仓库
- 发送邮件咨询

---

**感谢使用本地敏感文件脱敏工具！**
