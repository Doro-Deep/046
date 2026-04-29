# -*- coding: utf-8 -*-
"""
本地敏感文件脱敏工具 - 主程序入口

功能：
- 扫描指定路径下的文件
- 检测文件中的敏感信息（手机号、身份证号、银行卡号等）
- 对敏感信息进行脱敏处理（打码、替换、删除）
- 生成详细的检测报告

使用方法：
    python main.py [选项] [路径...]

示例：
    python main.py --scan ./data
    python main.py --scan ./data --mask
    python main.py --config my_config.yaml
"""

import os
import sys
import argparse
from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime

# 尝试导入colorama用于彩色输出
try:
    from colorama import init, Fore, Style
    COLORAMA_AVAILABLE = True
except ImportError:
    COLORAMA_AVAILABLE = False

# 尝试导入tqdm用于进度条
try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False

# 添加模块路径
sys.path.insert(0, str(Path(__file__).parent))

from sensitive_file_scanner import (
    ConfigManager,
    SensitiveDetector,
    FileReader,
    FileScanner,
    MaskProcessor,
    ReportGenerator
)
from sensitive_file_scanner.sensitive_detector import SensitiveMatch
from sensitive_file_scanner.file_scanner import ScanResult, ScanSummary


def print_banner():
    """
    打印程序横幅
    """
    banner = """
╔══════════════════════════════════════════════════════════════╗
║           本地敏感文件脱敏工具 v1.0.0                          ║
║           Local Sensitive File Masking Tool                   ║
╠══════════════════════════════════════════════════════════════╣
║  功能: 敏感信息检测 | 自动脱敏 | 报告生成                      ║
║  支持: 手机号 | 身份证号 | 银行卡号 | 邮箱地址                  ║
║  格式: TXT | DOCX | XLSX | PPTX | PDF 等                     ║
╚══════════════════════════════════════════════════════════════╝
"""
    if COLORAMA_AVAILABLE:
        init(autoreset=True)
        print(Fore.CYAN + banner + Style.RESET_ALL)
    else:
        print(banner)


def print_info(message: str):
    """
    打印信息
    """
    if COLORAMA_AVAILABLE:
        print(Fore.BLUE + "[INFO] " + Style.RESET_ALL + message)
    else:
        print("[INFO] " + message)


def print_success(message: str):
    """
    打印成功信息
    """
    if COLORAMA_AVAILABLE:
        print(Fore.GREEN + "[SUCCESS] " + Style.RESET_ALL + message)
    else:
        print("[SUCCESS] " + message)


def print_warning(message: str):
    """
    打印警告信息
    """
    if COLORAMA_AVAILABLE:
        print(Fore.YELLOW + "[WARNING] " + Style.RESET_ALL + message)
    else:
        print("[WARNING] " + message)


def print_error(message: str):
    """
    打印错误信息
    """
    if COLORAMA_AVAILABLE:
        print(Fore.RED + "[ERROR] " + Style.RESET_ALL + message)
    else:
        print("[ERROR] " + message)


def print_match(match: SensitiveMatch, index: int = 1):
    """
    打印敏感信息匹配结果
    """
    if COLORAMA_AVAILABLE:
        print(f"    {index}. {Fore.MAGENTA}[{match.rule_name}]{Style.RESET_ALL}")
        print(f"       原始: {Fore.RED}{match.matched_text}{Style.RESET_ALL}")
        print(f"       脱敏: {Fore.GREEN}{match.masked_text}{Style.RESET_ALL}")
    else:
        print(f"    {index}. [{match.rule_name}]")
        print(f"       原始: {match.matched_text}")
        print(f"       脱敏: {match.masked_text}")
    print(f"       上下文: {match.context}")
    print()


def parse_arguments():
    """
    解析命令行参数
    """
    parser = argparse.ArgumentParser(
        description='本地敏感文件脱敏工具 - 检测并脱敏文件中的敏感信息',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python main.py --scan ./data                    扫描指定目录
  python main.py --scan ./data --mask             扫描并脱敏
  python main.py --config my_config.yaml          使用自定义配置
  python main.py --scan ./data --report html      生成HTML报告
  python main.py --scan ./data --types .txt,.docx 只扫描指定类型文件
        '''
    )

    # 扫描配置
    parser.add_argument('paths', nargs='*', default=[],
                        help='要扫描的路径（多个路径用空格分隔）')
    parser.add_argument('--scan', '-s', action='append', dest='scan_paths',
                        help='要扫描的路径（可多次使用）')
    parser.add_argument('--config', '-c', type=str, default='config.yaml',
                        help='配置文件路径（默认: config.yaml）')
    parser.add_argument('--depth', '-d', type=int, default=None,
                        help='扫描深度（-1表示无限，默认: 配置文件中的设置）')
    parser.add_argument('--types', '-t', type=str, default=None,
                        help='要扫描的文件类型，逗号分隔（如: .txt,.docx,.xlsx）')

    # 功能开关
    parser.add_argument('--mask', '-m', action='store_true',
                        help='执行脱敏处理（默认只检测不脱敏）')
    parser.add_argument('--no-report', action='store_true',
                        help='不生成检测报告')
    parser.add_argument('--report', '-r', type=str, default=None,
                        help='报告格式（txt, json, html, excel），可多次使用',
                        action='append')

    # 输出配置
    parser.add_argument('--output', '-o', type=str, default=None,
                        help='脱敏文件输出目录（默认覆盖原文件）')
    parser.add_argument('--report-dir', type=str, default=None,
                        help='报告输出目录（默认: ./reports）')
    parser.add_argument('--no-backup', action='store_true',
                        help='不备份原文件（默认备份）')

    # 其他选项
    parser.add_argument('--list-rules', action='store_true',
                        help='列出当前启用的检测规则')
    parser.add_argument('--list-types', action='store_true',
                        help='列出支持的文件类型')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='显示详细输出')
    parser.add_argument('--quiet', '-q', action='store_true',
                        help='安静模式，只显示关键信息')

    return parser.parse_args()


def main():
    """
    主函数
    """
    # 打印横幅
    print_banner()

    # 解析命令行参数
    args = parse_arguments()

    # 处理扫描路径
    scan_paths = []
    if args.paths:
        scan_paths.extend(args.paths)
    if args.scan_paths:
        scan_paths.extend(args.scan_paths)

    # 加载配置
    config_path = args.config
    if not os.path.isabs(config_path):
        config_path = str(Path(__file__).parent / config_path)

    if os.path.exists(config_path):
        print_info(f"使用配置文件: {config_path}")
    else:
        print_warning(f"配置文件不存在: {config_path}，将使用默认配置")

    try:
        config_manager = ConfigManager(config_path)
    except Exception as e:
        print_error(f"加载配置文件失败: {e}")
        return 1

    # 列出规则并退出
    if args.list_rules:
        print("\n当前启用的检测规则:")
        rules = config_manager.get_sensitive_rules()
        for rule_key, rule_config in rules.items():
            print(f"  - {rule_config.get('name', rule_key)} ({rule_key})")
        return 0

    # 列出支持的文件类型并退出
    if args.list_types:
        print("\n支持的文件类型:")
        file_types = config_manager.get_all_file_types()
        for ft in sorted(file_types):
            print(f"  {ft}")
        return 0

    # 初始化各个组件
    detector = SensitiveDetector(config_manager)
    file_reader = FileReader(
        max_file_size_mb=config_manager.get_max_file_size()
    )
    file_scanner = FileScanner(config_manager)
    mask_processor = MaskProcessor(config_manager)
    report_generator = ReportGenerator(config_manager)

    # 覆盖配置
    if args.output:
        mask_processor.set_output_dir(args.output)
    if args.no_backup:
        mask_processor.set_backup_enabled(False)
    if args.report_dir:
        report_generator.set_output_dir(args.report_dir)
    if args.report:
        report_generator.set_formats(args.report)

    # 如果没有指定扫描路径，使用当前目录
    if not scan_paths:
        scan_paths = [os.getcwd()]
        print_info(f"未指定扫描路径，将使用当前目录: {scan_paths[0]}")

    # 处理文件类型参数
    if args.types:
        custom_types = [t.strip() for t in args.types.split(',') if t.strip()]
        if custom_types:
            # 确保以点开头
            custom_types = [t if t.startswith('.') else '.' + t for t in custom_types]
            file_scanner.set_file_types(custom_types)
            print_info(f"自定义文件类型: {', '.join(custom_types)}")

    # 处理扫描深度参数
    if args.depth is not None:
        file_scanner.scan_depth = args.depth
        depth_text = "无限深度" if args.depth < 0 else f"{args.depth}层"
        print_info(f"扫描深度: {depth_text}")

    # 步骤1: 扫描文件
    print_info("开始扫描文件...")
    start_time = datetime.now()

    try:
        eligible_files, scan_summary = file_scanner.scan_with_progress(
            scan_paths=scan_paths,
            scan_depth=args.depth
        )
    except Exception as e:
        print_error(f"扫描文件失败: {e}")
        return 1

    scan_duration = (datetime.now() - start_time).total_seconds()

    # 打印扫描结果
    print()
    print_info("扫描完成!")
    print(f"  扫描文件总数: {scan_summary.total_files}")
    print(f"  扫描目录总数: {scan_summary.total_dirs}")
    print(f"  符合条件的文件: {scan_summary.eligible_files}")
    print(f"  被忽略的文件: {scan_summary.ignored_files}")
    print(f"  白名单文件: {scan_summary.whitelisted_files}")
    print(f"  耗时: {scan_duration:.2f} 秒")

    if scan_summary.by_extension and args.verbose:
        print(f"\n  按类型统计:")
        for ext, count in scan_summary.by_extension.items():
            print(f"    {ext}: {count} 个")

    if not eligible_files:
        print_warning("没有找到符合条件的文件，程序退出。")
        return 0

    # 步骤2: 检测敏感信息
    print()
    print_info("开始检测敏感信息...")

    file_results: Dict[str, List[SensitiveMatch]] = {}
    total_sensitive = 0
    sensitive_files = 0

    # 使用进度条
    if TQDM_AVAILABLE and not args.quiet:
        file_iter = tqdm(eligible_files, desc="检测文件", unit="file")
    else:
        file_iter = eligible_files

    for file_path in file_iter:
        try:
            # 读取文件内容
            file_content = file_reader.read_file(file_path)

            if not file_content.success:
                if args.verbose:
                    print_warning(f"无法读取文件: {file_path} - {file_content.error_message}")
                continue

            # 检测敏感信息
            matches = detector.detect(file_content.text)

            if matches:
                file_results[file_path] = matches
                total_sensitive += len(matches)
                sensitive_files += 1

                # 显示检测结果
                if not args.quiet:
                    print()
                    if COLORAMA_AVAILABLE:
                        print(f"{Fore.YELLOW}发现敏感信息: {file_path}{Style.RESET_ALL}")
                    else:
                        print(f"发现敏感信息: {file_path}")
                    print(f"  检测到 {len(matches)} 条敏感信息:")

                    for i, match in enumerate(matches, 1):
                        print_match(match, i)

        except Exception as e:
            if args.verbose:
                print_warning(f"处理文件时出错: {file_path} - {e}")

    # 打印检测结果摘要
    print()
    print_info("敏感信息检测完成!")
    print(f"  包含敏感信息的文件数: {sensitive_files}")
    print(f"  检测到的敏感信息总数: {total_sensitive}")

    if total_sensitive == 0:
        print_success("未检测到任何敏感信息!")
        return 0

    # 步骤3: 脱敏处理（如果启用）
    mask_results = []
    if args.mask:
        print()
        print_info("开始脱敏处理...")

        # 确认是否继续
        if not args.quiet and not args.output:
            print_warning("注意: 未指定输出目录，将直接修改原文件!")
            try:
                response = input("是否继续? (y/n): ").strip().lower()
                if response not in ['y', 'yes', '是']:
                    print_info("用户取消脱敏操作。")
                    # 生成报告后退出
                    if not args.no_report:
                        print()
                        print_info("生成检测报告...")
                        try:
                            report_files = report_generator.generate_report(
                                file_results=file_results,
                                scan_summary=scan_summary
                            )
                            for rf in report_files:
                                print_success(f"报告已生成: {rf}")
                        except Exception as e:
                            print_error(f"生成报告失败: {e}")
                    return 0
            except KeyboardInterrupt:
                print()
                print_info("操作已取消。")
                return 0

        # 执行脱敏
        total_masked = 0
        successful_files = 0

        for file_path, matches in file_results.items():
            result = mask_processor.mask_file(
                file_path=file_path,
                matches=matches,
                output_dir=args.output,
                backup_original=not args.no_backup
            )
            mask_results.append(result)

            if result.success:
                successful_files += 1
                total_masked += result.masked_count

                if args.verbose:
                    print_success(f"脱敏成功: {file_path}")
                    if result.backup_path:
                        print_info(f"  备份文件: {result.backup_path}")
                    if result.output_path != file_path:
                        print_info(f"  输出文件: {result.output_path}")
            else:
                print_error(f"脱敏失败: {file_path} - {result.error_message}")

        # 打印脱敏结果
        print()
        print_info("脱敏处理完成!")
        print(f"  处理文件数: {len(mask_results)}")
        print(f"  成功处理数: {successful_files}")
        print(f"  脱敏敏感信息数: {total_masked}")

    else:
        print_info("未启用脱敏模式，只进行了检测。使用 --mask 参数执行脱敏。")

    # 步骤4: 生成报告
    if not args.no_report:
        print()
        print_info("生成检测报告...")

        try:
            report_files = report_generator.generate_report(
                file_results=file_results,
                scan_summary=scan_summary,
                mask_results=mask_results
            )

            if report_files:
                for rf in report_files:
                    print_success(f"报告已生成: {rf}")
            else:
                print_warning("未生成任何报告。")

        except Exception as e:
            print_error(f"生成报告失败: {e}")

    # 完成
    print()
    print_success("任务完成!")

    # 统计信息
    total_time = (datetime.now() - start_time).total_seconds()
    print(f"\n运行统计:")
    print(f"  总耗时: {total_time:.2f} 秒")
    print(f"  扫描文件数: {scan_summary.total_files}")
    print(f"  检测文件数: {len(eligible_files)}")
    print(f"  敏感文件数: {sensitive_files}")
    print(f"  敏感信息数: {total_sensitive}")
    if args.mask:
        print(f"  已脱敏数量: {sum(r.masked_count for r in mask_results)}")

    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print()
        print_info("程序被用户中断。")
        sys.exit(1)
    except Exception as e:
        print_error(f"程序发生未预期的错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
