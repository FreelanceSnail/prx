#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import html
import json
import os
from pathlib import Path
from typing import Optional, Tuple, List

import pandas as pd
import numpy as np

import plotly.graph_objects as go
from plotly.subplots import make_subplots


def local_plotlyjs_src(output_path: str) -> str:
    """Return a relative URL from the report file to the vendored Plotly bundle."""
    asset_path = Path(__file__).resolve().parent / "assets" / "plotly.min.js"
    if not asset_path.exists():
        raise FileNotFoundError(f"缺少本地 Plotly 资源文件: {asset_path}")

    output_dir = Path(output_path).resolve().parent
    return os.path.relpath(asset_path, output_dir).replace(os.sep, "/")


def load_data(
    csv_path: str,
    date_col: Optional[str] = None,
    col1: Optional[str] = None,
    col2: Optional[str] = None,
    date_format: Optional[str] = "%Y%m%d",
) -> Tuple[pd.DataFrame, str, str, str]:
    """
    加载CSV数据，并返回标准化的DataFrame和列名。
    规则：
    - 若未指定列名，则默认：第1列为日期，第2列为标的1，第3列为标的2。
    - 日期默认按 %Y%m%d 解析，可通过参数覆盖。
    - 自动将标的列转为数值类型（errors='coerce'）。
    """
    df = pd.read_csv(csv_path)

    # 推断列名
    columns: List[str] = list(df.columns)
    if date_col is None:
        if len(columns) < 3:
            raise ValueError("CSV 至少需要3列：日期、标的1、标的2。")
        date_col = columns[0]
    if col1 is None:
        col1 = columns[1]
    if col2 is None:
        col2 = columns[2]

    missing_cols = [c for c in (date_col, col1, col2) if c not in df.columns]
    if missing_cols:
        raise ValueError(f"CSV 缺少指定列: {', '.join(missing_cols)}")

    # 解析日期
    if date_format:
        df[date_col] = pd.to_datetime(df[date_col].astype(str), format=date_format, errors="coerce")
    else:
        # 让 pandas 自行推断（pandas 2.0 起会基于首个非NA的一致格式推断）
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")

    # 数值化
    df[col1] = pd.to_numeric(df[col1], errors="coerce")
    df[col2] = pd.to_numeric(df[col2], errors="coerce")

    # 丢弃无效日期
    df = df.dropna(subset=[date_col]).copy()
    if df[[col1, col2]].isna().any().any():
        raise ValueError("标的列包含无法解析为数值的内容。")
    if (df[col2] == 0).any():
        raise ValueError("标的2列包含 0，无法计算比率。")
    df = df.sort_values(by=date_col)
    df = df.reset_index(drop=True)

    return df, date_col, col1, col2


def compute_indicators(
    df: pd.DataFrame,
    date_col: str,
    col1: str,
    col2: str,
    window: int = 20,
    bb_k: float = 2.0,
) -> pd.DataFrame:
    """
    计算比值、移动均线和布林带。
    - ratio = col1 / col2
    - ma = rolling(window).mean()
    - std = rolling(window).std()
    - upper/lower = ma ± k * std
    - 添加额外的技术指标
    """
    if window <= 0:
        raise ValueError("window 必须大于 0。")

    out = df.copy()
    out["ratio"] = out[col1] / out[col2]
    
    # 使用 pandas rolling 计算
    rolling_obj = out["ratio"].rolling(window=window, min_periods=max(1, window // 2))
    out["ma"] = rolling_obj.mean()
    out["std"] = rolling_obj.std()
    out["upper"] = out["ma"] + bb_k * out["std"]
    out["lower"] = out["ma"] - bb_k * out["std"]
    
    # 添加额外的技术指标
    out["rsi"] = compute_rsi(out["ratio"], window=14)
    out["momentum"] = out["ratio"].pct_change(periods=5) * 100
    out["volatility"] = out["ratio"].rolling(window=window).std() / out["ratio"].rolling(window=window).mean() * 100
    
    return out


def compute_rsi(prices: pd.Series, window: int = 14) -> pd.Series:
    """计算相对强弱指数 (RSI)"""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


def build_figure(
    df: pd.DataFrame,
    date_col: str,
    col1: str,
    col2: str,
    table_rows: int = 20,
    title: str = "PRX (Paired Ratio eXplorer)",
) -> go.Figure:
    """
    构建包含两行的交互式图表：
    - 第1行：比值曲线 + MA + 布林带（渐变阴影）
    - 第2行：样式化的数据表格（最近N行）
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

    # 时间序列轨迹 - 使用更现代的颜色方案
    x = df[date_col]
    
    # 主比率线 - 使用渐变色和更粗的线条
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
    
    # 移动平均线 - 使用橙色系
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

    # 布林带 - 使用渐变填充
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

    # 添加买入/卖出信号区域
    ratio_values = df["ratio"].values
    ma_values = df["ma"].values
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

    # 样式化表格（最近 N 行）
    last_df = df.tail(table_rows).copy()
    display_cols = [date_col, col1, col2, "ratio", "ma", "upper", "lower"]
    table_header = [str(c) for c in display_cols]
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


def main():
    parser = argparse.ArgumentParser(description="PRX: 分析两个时间序列比值并生成交互式HTML报告")
    parser.add_argument("input_csv", help="输入CSV文件路径，包含日期、标的1、标的2三列（默认前3列）")
    parser.add_argument("output_html", help="输出HTML文件路径")

    parser.add_argument("--date-col", dest="date_col", default=None, help="日期列名（默认第1列）")
    parser.add_argument("--col1", dest="col1", default=None, help="标的1列名（默认第2列）")
    parser.add_argument("--col2", dest="col2", default=None, help="标的2列名（默认第3列）")

    parser.add_argument("--date-format", dest="date_format", default="%Y%m%d", help="日期解析格式，默认 %%Y%%m%%d")
    parser.add_argument("--window", dest="window", type=int, default=20, help="滚动窗口长度，默认20")
    parser.add_argument("--bb-k", dest="bb_k", type=float, default=2.0, help="布林带倍数k，默认2.0")
    parser.add_argument("--table-rows", dest="table_rows", type=int, default=20, help="表格显示最近N行，默认20")

    args = parser.parse_args()

    if args.window <= 0:
        parser.error("--window 必须大于 0")
    if args.table_rows <= 0:
        parser.error("--table-rows 必须大于 0")

    df, date_col, col1, col2 = load_data(
        args.input_csv,
        date_col=args.date_col,
        col1=args.col1,
        col2=args.col2,
        date_format=args.date_format,
    )
    out = compute_indicators(df, date_col, col1, col2, window=args.window, bb_k=args.bb_k)
    fig = build_figure(out, date_col, col1, col2, table_rows=args.table_rows)

    # 导出HTML，添加自定义样式和功能
    export_enhanced_html(fig, args.output_html, col1, col2, args.window, args.bb_k)
    print(f"已生成报告: {args.output_html}")


def export_enhanced_html(fig, output_path, col1, col2, window, bb_k):
    """导出增强的HTML报告，包含自定义样式和功能"""
    col1_html = html.escape(str(col1))
    col2_html = html.escape(str(col2))
    generated_at = pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
    plotlyjs_src = local_plotlyjs_src(output_path)
    
    # 获取数据用于统计显示
    chart_data = fig.data
    ratio_data = chart_data[0].y if chart_data and len(chart_data) > 0 else []
    
    if len(ratio_data) > 0:
        current_ratio = ratio_data[-1]
        valid_ratios = [r for r in ratio_data if r is not None and not np.isnan(r)]
        max_ratio = max(valid_ratios) if valid_ratios else 0
        min_ratio = min(valid_ratios) if valid_ratios else 0
        
        # 计算变化率
        change_ratio = 0
        if len(ratio_data) > 1:
            prev_ratio = ratio_data[-2]
            if prev_ratio is not None and not np.isnan(prev_ratio) and prev_ratio != 0:
                change_ratio = ((current_ratio - prev_ratio) / prev_ratio) * 100
    else:
        current_ratio = max_ratio = min_ratio = change_ratio = 0
    
    # 自定义CSS样式
    custom_css = """
    <style>
        * {
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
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
    
    # 自定义JavaScript
    custom_js = """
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
    
    # 创建增强的HTML结构
    export_data_json = json.dumps(
        {
            "report_type": "PRX Analysis",
            "assets": [str(col1), str(col2)],
            "window_size": window,
            "bollinger_k": bb_k,
            "generated_at": generated_at,
        },
        ensure_ascii=False,
    )
    html_template = f"""
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>PRX分析报告 - {col1_html} vs {col2_html}</title>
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
                        <span class="signal-indicator signal-neutral"></span>
                        <span class="signal-text">中性</span>
                    </div>
                    <div class="stat-label">交易信号</div>
                </div>
            </div>
            
            <div class="analysis-grid">
                <div class="chart-container">
                    <!-- Plotly chart will be inserted here -->
                </div>
                
                <div class="side-panel">
                    <div class="panel-card">
                        <h3>📊 分析概览</h3>
                        <ul>
                            <li><strong>标的物:</strong> {col1_html} vs {col2_html}</li>
                            <li><strong>策略:</strong> 均值回归交易</li>
                            <li><strong>窗口:</strong> {window} 周期</li>
                            <li><strong>布林带K值:</strong> {bb_k}</li>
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
            // 简单的数据导出功能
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
    
    # 获取Plotly HTML
    plotly_html = fig.to_html(include_plotlyjs=plotlyjs_src, div_id="prx-chart", full_html=False)
    
    # 替换占位符
    final_html = html_template.replace('<!-- Plotly chart will be inserted here -->', plotly_html)
    
    # 写入文件
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(final_html)


if __name__ == "__main__":
    main()
