#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据加载模块
负责CSV文件的读取、解析和数据预处理
"""

import pandas as pd
from typing import Optional, Tuple, List


class DataLoader:
    """数据加载器类，负责处理CSV数据的读取和预处理"""
    
    def __init__(self):
        pass
    
    def load_csv(
        self,
        csv_path: str,
        date_col: Optional[str] = None,
        col1: Optional[str] = None,
        col2: Optional[str] = None,
        date_format: Optional[str] = "%Y%m%d",
    ) -> Tuple[pd.DataFrame, str, str, str]:
        """
        加载CSV数据，并返回标准化的DataFrame和列名。
        
        Args:
            csv_path: CSV文件路径
            date_col: 日期列名（可选）
            col1: 标的1列名（可选）
            col2: 标的2列名（可选）
            date_format: 日期解析格式，默认 %Y%m%d
            
        Returns:
            Tuple[pd.DataFrame, str, str, str]: 处理后的DataFrame和列名
            
        Raises:
            ValueError: 当CSV列数不足3列时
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
            # 让 pandas 自行推断
            df[date_col] = pd.to_datetime(df[date_col], errors="coerce")

        # 数值化
        df[col1] = pd.to_numeric(df[col1], errors="coerce")
        df[col2] = pd.to_numeric(df[col2], errors="coerce")

        # 丢弃无效日期
        df = df.dropna(subset=[date_col]).copy()
        df = df.sort_values(by=date_col)
        df = df.reset_index(drop=True)

        return df, date_col, col1, col2
    
    def validate_data(self, df: pd.DataFrame, date_col: str, col1: str, col2: str) -> bool:
        """
        验证数据的有效性
        
        Args:
            df: 要验证的DataFrame
            date_col: 日期列名
            col1: 标的1列名
            col2: 标的2列名
            
        Returns:
            bool: 数据是否有效
        """
        if df.empty:
            return False
            
        required_cols = [date_col, col1, col2]
        if not all(col in df.columns for col in required_cols):
            return False

        if df[required_cols].isna().any().any():
            return False
            
        # 检查是否有足够的数据点
        if len(df) < 10:  # 至少需要10个数据点
            return False
            
        # 检查标的列是否有零值（会导致除零错误）
        if (df[col2] == 0).any():
            return False
            
        return True
    
    def get_data_summary(self, df: pd.DataFrame, date_col: str, col1: str, col2: str) -> dict:
        """
        获取数据摘要信息
        
        Args:
            df: DataFrame
            date_col: 日期列名
            col1: 标的1列名
            col2: 标的2列名
            
        Returns:
            dict: 数据摘要信息
        """
        return {
            'total_rows': len(df),
            'date_range': {
                'start': df[date_col].min().strftime('%Y-%m-%d'),
                'end': df[date_col].max().strftime('%Y-%m-%d')
            },
            'asset1_range': {
                'min': df[col1].min(),
                'max': df[col1].max(),
                'mean': df[col1].mean()
            },
            'asset2_range': {
                'min': df[col2].min(),
                'max': df[col2].max(),
                'mean': df[col2].mean()
            }
        }
