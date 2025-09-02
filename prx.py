#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
from typing import Optional, Tuple, List

import pandas as pd
import numpy as np

import plotly.graph_objects as go
from plotly.subplots import make_subplots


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
    """
    out = df.copy()
    out["ratio"] = out[col1] / out[col2]
    # 使用 pandas rolling 计算
    rolling_obj = out["ratio"].rolling(window=window, min_periods=max(1, window // 2))
    out["ma"] = rolling_obj.mean()
    out["std"] = rolling_obj.std()
    out["upper"] = out["ma"] + bb_k * out["std"]
    out["lower"] = out["ma"] - bb_k * out["std"]
    return out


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
    - 第1行：比值曲线 + MA + 布林带（阴影）
    - 第2行：数据表格（最近N行）
    """
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=False,
        row_heights=[0.7, 0.3],
        specs=[[{"type": "xy"}], [{"type": "table"}]],
        vertical_spacing=0.08,
        subplot_titles=("比值与指标", "最近数据")
    )

    # 时间序列轨迹
    x = df[date_col]
    fig.add_trace(
        go.Scatter(x=x, y=df["ratio"], mode="lines", name="ratio", line=dict(color="#1f77b4")),
        row=1, col=1
    )
    fig.add_trace(
        go.Scatter(x=x, y=df["ma"], mode="lines", name="MA", line=dict(color="#ff7f0e")),
        row=1, col=1
    )

    # 布林带：用填充实现阴影
    fig.add_trace(
        go.Scatter(
            x=x, y=df["upper"], mode="lines", name="Upper",
            line=dict(color="rgba(31,119,180,0.3)")
        ),
        row=1, col=1
    )
    fig.add_trace(
        go.Scatter(
            x=x, y=df["lower"], mode="lines", name="Lower",
            fill="tonexty",  # 填充到上一条曲线（Upper）
            line=dict(color="rgba(31,119,180,0.3)"),
            fillcolor="rgba(31,119,180,0.15)"
        ),
        row=1, col=1
    )

    fig.update_yaxes(title_text="Ratio", row=1, col=1)

    # 表格（最近 N 行）
    last_df = df.tail(table_rows).copy()
    display_cols = [date_col, col1, col2, "ratio", "ma", "upper", "lower"]
    table_header = [str(c) for c in display_cols]
    body_cols: List[List[str]] = []
    for c in display_cols:
        if c == date_col:
            body_cols.append(last_df[c].dt.strftime("%Y-%m-%d %H:%M:%S").tolist())
        else:
            body_cols.append([None if pd.isna(v) else f"{v:.6g}" for v in last_df[c].tolist()])

    fig.add_trace(
        go.Table(
            header=dict(values=table_header, fill_color="#f2f2f2", align="left"),
            cells=dict(values=body_cols, align="left")
        ),
        row=2, col=1
    )

    fig.update_layout(
        title=title,
        template="plotly_white",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=40, r=20, t=60, b=40),
        height=800,
    )

    return fig


def main():
    parser = argparse.ArgumentParser(description="PRX: 分析两个时间序列比值并生成交互式HTML报告")
    parser.add_argument("input_csv", help="输入CSV文件路径，包含日期、标的1、标的2三列（默认前3列）")
    parser.add_argument("output_html", help="输出HTML文件路径")

    parser.add_argument("--date-col", dest="date_col", default=None, help="日期列名（默认第1列）")
    parser.add_argument("--col1", dest="col1", default=None, help="标的1列名（默认第2列）")
    parser.add_argument("--col2", dest="col2", default=None, help="标的2列名（默认第3列）")

    parser.add_argument("--date-format", dest="date_format", default="%Y%m%d", help="日期解析格式，默认 %Y%m%d")
    parser.add_argument("--window", dest="window", type=int, default=20, help="滚动窗口长度，默认20")
    parser.add_argument("--bb-k", dest="bb_k", type=float, default=2.0, help="布林带倍数k，默认2.0")
    parser.add_argument("--table-rows", dest="table_rows", type=int, default=20, help="表格显示最近N行，默认20")

    args = parser.parse_args()

    df, date_col, col1, col2 = load_data(
        args.input_csv,
        date_col=args.date_col,
        col1=args.col1,
        col2=args.col2,
        date_format=args.date_format,
    )
    out = compute_indicators(df, date_col, col1, col2, window=args.window, bb_k=args.bb_k)
    fig = build_figure(out, date_col, col1, col2, table_rows=args.table_rows)

    # 导出HTML
    fig.write_html(args.output_html, include_plotlyjs="cdn", full_html=True)
    print(f"已生成报告: {args.output_html}")


if __name__ == "__main__":
    main()
