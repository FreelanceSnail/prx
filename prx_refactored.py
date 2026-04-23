#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
PRX (Paired Ratio eXplorer) - 重构版本

金融分析工具，用于统计套利研究，分析两个时间序列的比值变化
基于均值回归理论，生成交互式HTML报告

作者: Claude Code
版本: 2.0 (重构版本)
"""

import argparse
import sys
from typing import Optional, Dict, Any
from pathlib import Path

# 导入模块
from data_loader import DataLoader
from algorithms import TechnicalIndicators
from visualization import ChartBuilder, ReportGenerator


class PRXAnalyzer:
    """PRX分析器主类"""
    
    def __init__(self):
        self.data_loader = DataLoader()
        self.indicators = TechnicalIndicators()
        self.chart_builder = ChartBuilder()
        self.report_generator = ReportGenerator()
    
    def analyze(
        self,
        input_csv: str,
        output_html: str,
        date_col: Optional[str] = None,
        col1: Optional[str] = None,
        col2: Optional[str] = None,
        date_format: str = "%Y%m%d",
        window: int = 20,
        bb_k: float = 2.0,
        table_rows: int = 20,
        verbose: bool = False
    ) -> bool:
        """
        执行完整的PRX分析流程
        
        Args:
            input_csv: 输入CSV文件路径
            output_html: 输出HTML文件路径
            date_col: 日期列名（可选）
            col1: 标的1列名（可选）
            col2: 标的2列名（可选）
            date_format: 日期解析格式
            window: 滚动窗口长度
            bb_k: 布林带倍数
            table_rows: 表格显示行数
            verbose: 是否显示详细信息
            
        Returns:
            bool: 分析是否成功
        """
        try:
            if verbose:
                print(f"🚀 开始PRX分析...")
                print(f"📁 输入文件: {input_csv}")
                print(f"📊 参数: window={window}, bb_k={bb_k}")
            
            # 1. 数据加载阶段
            if verbose:
                print("📥 正在加载数据...")
            
            df, date_col, col1, col2 = self.data_loader.load_csv(
                input_csv, date_col, col1, col2, date_format
            )
            
            # 验证数据
            if not self.data_loader.validate_data(df, date_col, col1, col2):
                print("❌ 数据验证失败")
                return False
            
            if verbose:
                summary = self.data_loader.get_data_summary(df, date_col, col1, col2)
                print(f"✅ 数据加载完成: {summary['total_rows']} 行")
                print(f"📅 日期范围: {summary['date_range']['start']} 至 {summary['date_range']['end']}")
            
            # 2. 技术指标计算阶段
            if verbose:
                print("🔢 正在计算技术指标...")
            
            df_with_indicators = self.indicators.compute_all_indicators(
                df, date_col, col1, col2, window, bb_k
            )
            
            # 生成交易信号
            df_with_signals = self.indicators.generate_trading_signals(df_with_indicators)
            
            # 均值回归分析
            mean_reversion_analysis = self.indicators.analyze_mean_reversion(df_with_signals)
            
            # 性能指标计算
            performance_metrics = self.indicators.calculate_performance_metrics(df_with_signals)
            
            if verbose:
                print("✅ 技术指标计算完成")
                if 'z_score' in mean_reversion_analysis:
                    print(f"📊 当前Z-Score: {mean_reversion_analysis['z_score']:.2f}")
            
            # 3. 可视化阶段
            if verbose:
                print("📈 正在生成图表...")
            
            # 构建主图表
            main_fig = self.chart_builder.build_main_chart(
                df_with_signals, date_col, col1, col2, table_rows
            )
            
            if verbose:
                print("✅ 图表生成完成")
            
            # 4. 报告生成阶段
            if verbose:
                print("📝 正在生成报告...")
            
            # 准备分析结果
            analysis_results = {
                'mean_reversion': mean_reversion_analysis,
                'performance': performance_metrics
            }
            
            # 生成HTML报告
            self.report_generator.generate_enhanced_html(
                main_fig, output_html, col1, col2, window, bb_k, analysis_results
            )
            
            if verbose:
                print(f"✅ 报告生成完成: {output_html}")
            
            return True
            
        except Exception as e:
            print(f"❌ 分析过程中出错: {str(e)}")
            if verbose:
                import traceback
                traceback.print_exc()
            return False


def create_sample_config() -> Dict[str, Any]:
    """创建示例配置"""
    return {
        'window': 20,
        'bb_k': 2.0,
        'table_rows': 20,
        'date_format': '%Y%m%d',
        'verbose': True
    }


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="PRX: 分析两个时间序列比值并生成交互式HTML报告 (重构版本)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    python prx_refactored.py input.csv output.html
    python prx_refactored.py input.csv output.html --window 30 --bb-k 2.5
    python prx_refactored.py input.csv output.html --date-col 日期 --col1 股票A --col2 股票B
        """
    )
    
    # 必需参数
    parser.add_argument("input_csv", help="输入CSV文件路径，包含日期、标的1、标的2三列（默认前3列）")
    parser.add_argument("output_html", help="输出HTML文件路径")
    
    # 可选参数 - 列配置
    parser.add_argument("--date-col", dest="date_col", default=None, help="日期列名（默认第1列）")
    parser.add_argument("--col1", dest="col1", default=None, help="标的1列名（默认第2列）")
    parser.add_argument("--col2", dest="col2", default=None, help="标的2列名（默认第3列）")
    
    # 可选参数 - 算法配置
    parser.add_argument("--date-format", dest="date_format", default="%Y%m%d", help="日期解析格式，默认 %%Y%%m%%d")
    parser.add_argument("--window", dest="window", type=int, default=20, help="滚动窗口长度，默认20")
    parser.add_argument("--bb-k", dest="bb_k", type=float, default=2.0, help="布林带倍数k，默认2.0")
    parser.add_argument("--table-rows", dest="table_rows", type=int, default=20, help="表格显示最近N行，默认20")
    
    # 可选参数 - 其他配置
    parser.add_argument("--verbose", action="store_true", help="显示详细处理信息")
    parser.add_argument("--quiet", "-q", action="store_true", help="静默模式，只显示错误信息")
    
    args = parser.parse_args()

    if args.window <= 0:
        print("❌ 错误: --window 必须大于 0")
        sys.exit(1)
    if args.table_rows <= 0:
        print("❌ 错误: --table-rows 必须大于 0")
        sys.exit(1)
    
    # 检查输入文件是否存在
    if not Path(args.input_csv).exists():
        print(f"❌ 错误: 输入文件 '{args.input_csv}' 不存在")
        sys.exit(1)
    
    # 创建分析器实例
    analyzer = PRXAnalyzer()
    
    # 执行分析
    success = analyzer.analyze(
        input_csv=args.input_csv,
        output_html=args.output_html,
        date_col=args.date_col,
        col1=args.col1,
        col2=args.col2,
        date_format=args.date_format,
        window=args.window,
        bb_k=args.bb_k,
        table_rows=args.table_rows,
        verbose=args.verbose and not args.quiet
    )
    
    if success:
        if not args.quiet:
            print(f"🎉 PRX分析完成！")
            print(f"📊 报告已生成: {args.output_html}")
            print(f"🌐 请在浏览器中打开查看结果")
    else:
        print(f"❌ PRX分析失败")
        sys.exit(1)


if __name__ == "__main__":
    main()
