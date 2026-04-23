#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
可视化模块
负责图表生成和HTML报告输出
"""

import html
import json
import os
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, Any, List, Optional
from datetime import datetime


class ChartBuilder:
    """图表构建器类"""
    
    def __init__(self):
        pass
    
    def build_main_chart(
        self,
        df: pd.DataFrame,
        date_col: str,
        col1: str,
        col2: str,
        table_rows: int = 20,
        title: str = "PRX 配对比率分析",
    ) -> go.Figure:
        """
        构建主图表，包含比率分析和数据表格
        
        Args:
            df: 包含技术指标的DataFrame
            date_col: 日期列名
            col1: 标的1列名
            col2: 标的2列名
            table_rows: 表格显示行数
            title: 图表标题
            
        Returns:
            go.Figure: Plotly图表对象
        """
        fig = make_subplots(
            rows=2,
            cols=1,
            shared_xaxes=False,
            row_heights=[0.75, 0.25],
            specs=[[{"type": "xy"}], [{"type": "table"}]],
            vertical_spacing=0.06,
            subplot_titles=("配对比率分析与技术指标", "最新数据概览")
        )

        # 时间序列轨迹
        x = df[date_col]
        
        # 主比率线
        fig.add_trace(
            go.Scatter(
                x=x, 
                y=df["ratio"], 
                mode="lines", 
                name="价格比率",
                line=dict(
                    color="#2563eb", 
                    width=2.5,
                    shape="spline"
                ),
                hovertemplate="<b>%{y:.4f}</b><br>日期: %{x|%Y-%m-%d}<extra></extra>"
            ),
            row=1, col=1
        )
        
        # 移动平均线
        fig.add_trace(
            go.Scatter(
                x=x, 
                y=df["ma"], 
                mode="lines", 
                name="移动平均线",
                line=dict(
                    color="#f59e0b", 
                    width=2,
                    dash="dot"
                ),
                hovertemplate="<b>移动平均: %{y:.4f}</b><br>日期: %{x|%Y-%m-%d}<extra></extra>"
            ),
            row=1, col=1
        )

        # 布林带
        fig.add_trace(
            go.Scatter(
                x=x, 
                y=df["upper"], 
                mode="lines", 
                name="上轨",
                line=dict(
                    color="#10b981", 
                    width=1.5,
                    dash="dash"
                ),
                hovertemplate="<b>上轨: %{y:.4f}</b><br>日期: %{x|%Y-%m-%d}<extra></extra>",
                showlegend=False
            ),
            row=1, col=1
        )
        
        fig.add_trace(
            go.Scatter(
                x=x, 
                y=df["lower"], 
                mode="lines", 
                name="下轨",
                line=dict(
                    color="#10b981", 
                    width=1.5,
                    dash="dash"
                ),
                fill="tonexty",
                fillcolor="rgba(16, 185, 129, 0.1)",
                hovertemplate="<b>下轨: %{y:.4f}</b><br>日期: %{x|%Y-%m-%d}<extra></extra>"
            ),
            row=1, col=1
        )

        # 添加买入/卖出信号
        self._add_trading_signals(fig, df, x, date_col)

        # 更新图表轴标签
        fig.update_yaxes(
            title_text="比率值",
            row=1, col=1,
            gridcolor="#e5e7eb",
            gridwidth=1,
            zerolinecolor="#9ca3af",
            zerolinewidth=1
        )
        fig.update_xaxes(
            title_text="日期",
            row=1, col=1,
            gridcolor="#e5e7eb",
            gridwidth=1
        )

        # 添加数据表格
        self._add_data_table(fig, df, date_col, col1, col2, table_rows)

        # 更新整体布局
        fig.update_layout(
            title=dict(
                text=title,
                font=dict(size=24, family="Arial", color="#1f2937"),
                x=0.5,
                xanchor="center"
            ),
            template="plotly_white",
            hovermode="x unified",
            font=dict(family="'Noto Sans SC','PingFang SC','Microsoft YaHei','Arial',sans-serif"),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                bgcolor="rgba(255,255,255,0.8)",
                bordercolor="#e5e7eb",
                borderwidth=1
            ),
            margin=dict(l=50, r=30, t=80, b=50),
            height=900,
            showlegend=True,
            paper_bgcolor="white",
            plot_bgcolor="white",
            annotations=[
                dict(
                    text="🔴 超买信号 | 🟢 超卖信号",
                    x=0.5,
                    y=-0.15,
                    xref="paper",
                    yref="paper",
                    showarrow=False,
                    font=dict(size=12, color="#666")
                )
            ]
        )

        # 添加网格线样式
        fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor="#f3f4f6")
        fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor="#f3f4f6")

        return fig
    
    def _add_trading_signals(self, fig: go.Figure, df: pd.DataFrame, x: pd.Series, date_col: str):
        """添加交易信号到图表"""
        ratio_values = df["ratio"].values
        upper_values = df["upper"].values
        lower_values = df["lower"].values
        
        # 识别超买超卖区域
        overbought = ratio_values > upper_values
        oversold = ratio_values < lower_values
        
        if overbought.any():
            fig.add_trace(
                go.Scatter(
                    x=x[overbought],
                    y=ratio_values[overbought],
                    mode="markers",
                    name="超买信号",
                    marker=dict(
                        color="#ef4444",
                        size=8,
                        symbol="triangle-down"
                    ),
                    hovertemplate="<b>超买信号</b><br>比率: %{y:.4f}<extra></extra>"
                ),
                row=1, col=1
            )
        
        if oversold.any():
            fig.add_trace(
                go.Scatter(
                    x=x[oversold],
                    y=ratio_values[oversold],
                    mode="markers",
                    name="超卖信号",
                    marker=dict(
                        color="#22c55e",
                        size=8,
                        symbol="triangle-up"
                    ),
                    hovertemplate="<b>超卖信号</b><br>比率: %{y:.4f}<extra></extra>"
                ),
                row=1, col=1
            )
    
    def _add_data_table(self, fig: go.Figure, df: pd.DataFrame, date_col: str, col1: str, col2: str, table_rows: int):
        """添加数据表格到图表"""
        last_df = df.tail(table_rows).copy()
        display_cols = [date_col, col1, col2, "ratio", "ma", "upper", "lower"]
        # 中文列头
        header_map = {
            date_col: "日期",
            "ratio": "比率",
            "ma": "移动平均",
            "upper": "上轨",
            "lower": "下轨",
        }
        table_header = [header_map.get(c, str(c)) for c in display_cols]
        body_cols: List[List[str]] = []
        for c in display_cols:
            if c == date_col:
                body_cols.append(last_df[c].dt.strftime("%Y-%m-%d").tolist())
            else:
                body_cols.append([None if pd.isna(v) else f"{v:.6g}" for v in last_df[c].tolist()])

        fig.add_trace(
            go.Table(
                header=dict(
                    values=table_header,
                    fill_color="#1f2937",
                    align="left",
                    font=dict(color="white", size=12, family="Arial"),
                    height=40
                ),
                cells=dict(
                    values=body_cols,
                    align="left",
                    font=dict(color="#374151", size=11, family="Arial"),
                    height=30,
                    fill_color=[
                        ["#f9fafb" if i % 2 == 0 else "#f3f4f6" for i in range(len(last_df))]
                        for _ in display_cols
                    ]
                )
            ),
            row=2, col=1
        )
    
    def build_rsi_chart(self, df: pd.DataFrame, date_col: str) -> go.Figure:
        """
        构建RSI图表
        
        Args:
            df: 包含RSI数据的DataFrame
            date_col: 日期列名
            
        Returns:
            go.Figure: RSI图表
        """
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=df[date_col],
            y=df['rsi'],
            mode='lines',
            name='RSI',
            line=dict(color='#2563eb', width=2)
        ))
        
        # 添加超买超卖线
        fig.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="超买线(70)")
        fig.add_hline(y=30, line_dash="dash", line_color="green", annotation_text="超卖线(30)")
        
        fig.update_layout(
            title="RSI相对强弱指标",
            xaxis_title="日期",
            yaxis_title="RSI值",
            template="plotly_white",
            height=400
        )
        
        return fig


class ReportGenerator:
    """报告生成器类"""
    
    def __init__(self):
        pass
    
    def generate_enhanced_html(
        self,
        fig: go.Figure,
        output_path: str,
        col1: str,
        col2: str,
        window: int,
        bb_k: float,
        analysis_results: Optional[Dict[str, Any]] = None
    ):
        """
        生成增强的HTML报告
        
        Args:
            fig: Plotly图表对象
            output_path: 输出HTML文件路径
            col1: 标的1名称
            col2: 标的2名称
            window: 窗口大小
            bb_k: 布林带K值
            analysis_results: 分析结果字典
        """
        # 从图表数据中提取统计信息
        chart_data = fig.data
        ratio_data = chart_data[0].y if chart_data and len(chart_data) > 0 else []
        
        current_ratio = max_ratio = min_ratio = change_ratio = 0
        
        if len(ratio_data) > 0:
            current_ratio = ratio_data[-1]
            valid_ratios = [r for r in ratio_data if r is not None and not np.isnan(r)]
            max_ratio = max(valid_ratios) if valid_ratios else 0
            min_ratio = min(valid_ratios) if valid_ratios else 0
            
            # 计算变化率
            if len(ratio_data) > 1:
                prev_ratio = ratio_data[-2]
                if prev_ratio is not None and not np.isnan(prev_ratio) and prev_ratio != 0:
                    change_ratio = ((current_ratio - prev_ratio) / prev_ratio) * 100
        
        # 获取当前交易信号
        current_signal = self._get_current_signal(analysis_results)
        plotlyjs_src = self._local_plotlyjs_src(output_path)
        
        html_content = self._build_html_template(
            fig, col1, col2, window, bb_k, current_ratio, max_ratio, min_ratio, 
            change_ratio, current_signal, analysis_results, plotlyjs_src
        )
        
        # 写入文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
    
    def _get_current_signal(self, analysis_results: Optional[Dict[str, Any]]) -> str:
        """获取当前交易信号"""
        if analysis_results and 'mean_reversion' in analysis_results:
            mr_result = analysis_results['mean_reversion']
            if mr_result.get('is_overbought'):
                return 'sell'
            elif mr_result.get('is_oversold'):
                return 'buy'
        return 'neutral'
    
    def _build_html_template(
        self,
        fig: go.Figure,
        col1: str,
        col2: str,
        window: int,
        bb_k: float,
        current_ratio: float,
        max_ratio: float,
        min_ratio: float,
        change_ratio: float,
        current_signal: str,
        analysis_results: Optional[Dict[str, Any]],
        plotlyjs_src: str = "assets/plotly.min.js"
    ) -> str:
        """构建HTML模板"""
        col1_html = html.escape(str(col1))
        col2_html = html.escape(str(col2))
        generated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 自定义CSS样式
        custom_css = self._get_css_styles()
        
        # 自定义JavaScript
        custom_js = self._get_javascript()
        
        # 获取Plotly HTML（设置中文本地化与工具栏）
        plotly_html = fig.to_html(
            include_plotlyjs=plotlyjs_src,
            div_id="prx-chart",
            full_html=False,
            config={
                "responsive": True,
                "displaylogo": False,
                "locale": "zh-CN",
                "modeBarButtonsToRemove": [
                    "autoScale2d",
                    "resetScale2d",
                    "pan2d",
                    "select2d",
                    "lasso2d",
                    "toggleSpikelines",
                ],
            },
        )
        
        # 构建分析概览
        analysis_summary = self._build_analysis_summary(analysis_results)
        export_data_json = json.dumps(
            {
                "report_type": "PRX Analysis",
                "assets": [str(col1), str(col2)],
                "window_size": window,
                "bollinger_k": bb_k,
                "generated_at": generated_at,
                "current_ratio": round(float(current_ratio), 4),
                "max_ratio": round(float(max_ratio), 4),
                "min_ratio": round(float(min_ratio), 4),
                "change_ratio": round(float(change_ratio), 2),
            },
            ensure_ascii=False,
        )
        
        # 创建HTML模板
        html_template = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>PRX 分析报告 - {col1_html} 对 {col2_html}</title>
            {custom_css}
        </head>
        <body>
            <div class="report-container">
                <div class="report-header">
                    <h1>PRX配对比率分析报告</h1>
                    <p>专业配对比率分析与技术指标</p>
                </div>
                
                <div class="report-stats">
                    <div class="stat-item">
                        <div class="stat-value" id="current-ratio">{current_ratio:.4f}</div>
                        <div class="stat-label">当前比率</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value" id="max-ratio">{max_ratio:.4f}</div>
                        <div class="stat-label">最高比率</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value" id="min-ratio">{min_ratio:.4f}</div>
                        <div class="stat-label">最低比率</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value" id="change-ratio" style="color: {'#10b981' if change_ratio >= 0 else '#ef4444'}">{change_ratio:+.2f}%</div>
                        <div class="stat-label">日涨跌幅</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value">{window}</div>
                        <div class="stat-label">窗口大小</div>
                    </div>
                    <div class="stat-item" id="trading-signal">
                        <div class="stat-value">
                            <span class="signal-indicator signal-{current_signal}"></span>
                            <span class="signal-text">{self._get_signal_text(current_signal)}</span>
                        </div>
                        <div class="stat-label">交易信号</div>
                    </div>
                </div>
                
                <div class="analysis-grid">
                    <div class="chart-container">
                        <!-- Plotly chart will be inserted here -->
                        {plotly_html}
                    </div>
                    
                    <div class="side-panel">
                        <div class="panel-card">
                            <h3>📊 分析概览</h3>
                            <ul>
                                <li><strong>标的物:</strong> {col1_html} 对 {col2_html}</li>
                                <li><strong>策略:</strong> 均值回归交易</li>
                                <li><strong>窗口:</strong> {window} 周期</li>
                                <li><strong>布林带K值:</strong> {bb_k}</li>
                                {analysis_summary}
                            </ul>
                        </div>
                        
                        <div class="panel-card">
                            <h3>🎯 交易信号</h3>
                            <ul>
                                <li><span class="signal-indicator signal-buy"></span><strong>买入信号:</strong> 比率低于下轨</li>
                                <li><span class="signal-indicator signal-sell"></span><strong>卖出信号:</strong> 比率高于上轨</li>
                                <li><span class="signal-indicator signal-neutral"></span><strong>持有:</strong> 比率在轨道内</li>
                            </ul>
                        </div>
                        
                        <div class="panel-card">
                            <h3>📈 关键洞察</h3>
                            <ul>
                                <li>寻找均值回归机会</li>
                                <li>监控布林带突破</li>
                                <li>考虑市场波动性</li>
                                <li>使用风险管理策略</li>
                            </ul>
                        </div>
                    </div>
                </div>
                
                <div class="footer">
                    <p>由PRX(配对比率分析器)生成 | {generated_at} | 
                    <a href="#" onclick="window.print()" style="color: #93c5fd;">打印报告</a> | 
                    <a href="#" onclick="exportData()" style="color: #93c5fd;">导出数据</a></p>
                </div>
            </div>
            
            {custom_js}
            <script>
            function exportData() {{
                const data = {export_data_json};
                
                const blob = new Blob([JSON.stringify(data, null, 2)], {{type: 'application/json'}});
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = 'prx-analysis-data.json';
                a.click();
                URL.revokeObjectURL(url);
            }}
            </script>
        </body>
        </html>
        """
        
        return html_template

    def _local_plotlyjs_src(self, output_path: str) -> str:
        """Return a relative URL from the report file to the vendored Plotly bundle."""
        asset_path = Path(__file__).resolve().parent / "assets" / "plotly.min.js"
        if not asset_path.exists():
            raise FileNotFoundError(f"缺少本地 Plotly 资源文件: {asset_path}")

        output_dir = Path(output_path).resolve().parent
        return os.path.relpath(asset_path, output_dir).replace(os.sep, "/")
    
    def _get_signal_text(self, signal: str) -> str:
        """获取信号文本"""
        signal_map = {
            'buy': '超卖',
            'sell': '超买',
            'neutral': '中性'
        }
        return signal_map.get(signal, '中性')
    
    def _build_analysis_summary(self, analysis_results: Optional[Dict[str, Any]]) -> str:
        """构建分析摘要HTML"""
        if not analysis_results:
            return ""
        
        html_parts = []
        
        if 'mean_reversion' in analysis_results:
            mr = analysis_results['mean_reversion']
            if 'z_score' in mr:
                html_parts.append(f"<li><strong>Z-Score:</strong> {mr['z_score']:.2f}</li>")
            if 'mean_reversion_speed' in mr:
                html_parts.append(f"<li><strong>回归速度:</strong> {mr['mean_reversion_speed']:.4f}</li>")
        
        if 'performance' in analysis_results:
            perf = analysis_results['performance']
            if 'buy_ratio' in perf:
                html_parts.append(f"<li><strong>买入信号比例:</strong> {perf['buy_ratio']:.1f}%</li>")
        
        return "".join(html_parts)
    
    def _get_css_styles(self) -> str:
        """获取CSS样式"""
        return """
        <style>
            * {
                box-sizing: border-box;
            }
            
            body {
                font-family: 'Noto Sans SC','PingFang SC','Microsoft YaHei','Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                margin: 0;
                padding: 20px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
            }
            
            .report-container {
                max-width: 1400px;
                margin: 0 auto;
                background: white;
                border-radius: 20px;
                box-shadow: 0 25px 50px rgba(0,0,0,0.15);
                overflow: hidden;
            }
            
            .report-header {
                background: linear-gradient(135deg, #1e3a8a 0%, #3730a3 50%, #581c87 100%);
                color: white;
                padding: 40px 30px;
                text-align: center;
                position: relative;
                overflow: hidden;
            }
            
            .report-header::before {
                content: '';
                position: absolute;
                top: -50%;
                left: -50%;
                width: 200%;
                height: 200%;
                background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 70%);
                animation: shimmer 3s infinite;
            }
            
            @keyframes shimmer {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }
            
            .report-header h1 {
                margin: 0;
                font-size: 3em;
                font-weight: 300;
                letter-spacing: 3px;
                position: relative;
                z-index: 1;
            }
            
            .report-header p {
                margin: 15px 0 0 0;
                opacity: 0.9;
                font-size: 1.2em;
                position: relative;
                z-index: 1;
            }
            
            .report-stats {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
                padding: 30px;
                border-bottom: 1px solid #dee2e6;
            }
            
            .stat-item {
                background: white;
                padding: 25px;
                border-radius: 15px;
                text-align: center;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                transition: transform 0.3s ease, box-shadow 0.3s ease;
            }
            
            .stat-item:hover {
                transform: translateY(-5px);
                box-shadow: 0 8px 15px rgba(0,0,0,0.2);
            }
            
            .stat-value {
                font-size: 2.2em;
                font-weight: bold;
                background: linear-gradient(135deg, #3182ce 0%, #2563eb 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                background-clip: text;
            }
            
            .stat-label {
                color: #6b7280;
                font-size: 0.95em;
                margin-top: 8px;
                font-weight: 500;
            }
            
            .analysis-grid {
                display: grid;
                grid-template-columns: 2fr 1fr;
                gap: 30px;
                padding: 30px;
            }
            
            .chart-container {
                background: white;
                border-radius: 15px;
                padding: 30px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            }
            
            .side-panel {
                display: flex;
                flex-direction: column;
                gap: 20px;
            }
            
            .panel-card {
                background: white;
                border-radius: 15px;
                padding: 25px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                border-left: 5px solid #3182ce;
            }
            
            .panel-card h3 {
                color: #1f2937;
                margin-top: 0;
                font-size: 1.3em;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            
            .panel-card ul {
                color: #4b5563;
                line-height: 1.6;
                padding-left: 20px;
            }
            
            .signal-indicator {
                display: inline-block;
                width: 12px;
                height: 12px;
                border-radius: 50%;
                margin-right: 8px;
            }
            
            .signal-buy { background-color: #10b981; }
            .signal-sell { background-color: #ef4444; }
            .signal-neutral { background-color: #6b7280; }
            
            .footer {
                background: linear-gradient(135deg, #1f2937 0%, #374151 100%);
                color: white;
                text-align: center;
                padding: 25px;
                font-size: 0.9em;
            }
            
            .export-btn {
                position: fixed;
                top: 30px;
                right: 30px;
                z-index: 1000;
                padding: 12px 24px;
                background: linear-gradient(135deg, #3182ce 0%, #2563eb 100%);
                color: white;
                border: none;
                border-radius: 25px;
                cursor: pointer;
                font-size: 14px;
                font-weight: 600;
                box-shadow: 0 4px 15px rgba(49, 130, 206, 0.4);
                transition: all 0.3s ease;
            }
            
            .export-btn:hover {
                transform: translateY(-2px);
                box-shadow: 0 6px 20px rgba(49, 130, 206, 0.6);
            }
            
            /* 深色模式支持 */
            .dark body, .dark {
                background: linear-gradient(135deg, #0b1220 0%, #0f172a 100%);
            }
            .dark .report-container { background: #0b1220; color: #e5e7eb; }
            .dark .report-header { background: linear-gradient(135deg, #0b3b69 0%, #0f2a52 50%, #1b1b3a 100%); }
            .dark .report-stats { background: linear-gradient(135deg, #0b1220 0%, #0f172a 100%); border-color: #1f2937; }
            .dark .stat-item { background: #0f172a; box-shadow: 0 4px 6px rgba(0,0,0,0.4); }
            .dark .stat-label { color: #9ca3af; }
            .dark .chart-container { background: #0f172a; }
            .dark .panel-card { background: #0f172a; border-left-color: #60a5fa; }
            .dark .panel-card h3 { color: #e5e7eb; }
            .dark .panel-card ul { color: #cbd5e1; }
            .dark .export-btn { background: linear-gradient(135deg, #60a5fa 0%, #3b82f6 100%); box-shadow: 0 4px 15px rgba(59, 130, 246, 0.4); }
            
            @media (max-width: 1024px) {
                .analysis-grid {
                    grid-template-columns: 1fr;
                }
                
                .side-panel {
                    flex-direction: row;
                    flex-wrap: wrap;
                }
                
                .panel-card {
                    flex: 1;
                    min-width: 300px;
                }
            }
            
            @media (max-width: 768px) {
                .report-header h1 {
                    font-size: 2em;
                }
                
                .report-stats {
                    grid-template-columns: 1fr;
                }
                
                .export-btn {
                    top: 20px;
                    right: 20px;
                    padding: 10px 20px;
                    font-size: 12px;
                }
            }
        </style>
        """
    
    def _get_javascript(self) -> str:
        """获取JavaScript代码"""
        return """
        <script>
        document.addEventListener('DOMContentLoaded', function() {
            // 添加图表导出功能
            const exportBtn = document.createElement('button');
            exportBtn.textContent = '📊 导出图表';
            exportBtn.className = 'export-btn';
            exportBtn.onclick = () => {
                const chart = document.getElementById('prx-chart');
                if (chart) {
                    Plotly.downloadImage(chart, {
                        format: 'png',
                        width: 1200,
                        height: 800,
                        filename: 'prx-chart-' + new Date().toISOString().split('T')[0]
                    });
                }
            };
            document.body.appendChild(exportBtn);

            // 主题切换按钮
            const themeBtn = document.createElement('button');
            themeBtn.textContent = '🌓 切换主题';
            themeBtn.className = 'export-btn theme-btn';
            themeBtn.style.right = '180px';
            themeBtn.onclick = () => {
                const isDark = document.documentElement.classList.toggle('dark');
                try { localStorage.setItem('prx-theme', isDark ? 'dark' : 'light'); } catch (e) {}
            };
            document.body.appendChild(themeBtn);

            // 恢复主题
            try {
                const savedTheme = localStorage.getItem('prx-theme');
                if (savedTheme === 'dark') {
                    document.documentElement.classList.add('dark');
                }
            } catch (e) {}
            
            // 添加信号检测功能
            setTimeout(() => {
                detectSignals();
            }, 1000);
        });
        
        function updateStat(id, value) {
            const element = document.getElementById(id);
            if (element) {
                element.textContent = value;
                element.style.animation = 'fadeIn 0.5s ease-in-out';
            }
        }
        
        function detectSignals() {
            const chartData = document.getElementById('prx-chart')?.data;
            if (!chartData) return;
            
            const ratioData = chartData[0]?.y;
            const upperData = chartData[2]?.y;
            const lowerData = chartData[3]?.y;
            
            if (!ratioData || !upperData || !lowerData) return;
            
            const lastIndex = ratioData.length - 1;
            const currentRatio = ratioData[lastIndex];
            const upperBand = upperData[lastIndex];
            const lowerBand = lowerData[lastIndex];
            
            let signal = 'neutral';
            let signalText = '中性';
            
            if (currentRatio > upperBand) {
                signal = 'sell';
                signalText = '超买';
            } else if (currentRatio < lowerBand) {
                signal = 'buy';
                signalText = '超卖';
            }
            
            // 更新信号显示
            updateSignalDisplay(signal, signalText);
        }
        
        function updateSignalDisplay(signal, signalText) {
            const signalElement = document.getElementById('trading-signal');
            if (signalElement) {
                const indicator = signalElement.querySelector('.signal-indicator');
                const text = signalElement.querySelector('.signal-text');
                
                if (indicator) {
                    indicator.className = `signal-indicator signal-${signal}`;
                }
                if (text) {
                    text.textContent = signalText;
                }
            }
        }
        
        // 添加CSS动画
        const style = document.createElement('style');
        style.textContent = `
            @keyframes fadeIn {
                from { opacity: 0; transform: translateY(10px); }
                to { opacity: 1; transform: translateY(0); }
            }
        `;
        document.head.appendChild(style);
        </script>
        """
