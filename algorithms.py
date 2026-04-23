#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
算法模块
负责技术指标的计算和分析逻辑
"""

import pandas as pd
import numpy as np
from typing import Dict, Any


class TechnicalIndicators:
    """技术指标计算器类"""
    
    def __init__(self):
        pass
    
    def compute_all_indicators(
        self,
        df: pd.DataFrame,
        date_col: str,
        col1: str,
        col2: str,
        window: int = 20,
        bb_k: float = 2.0,
    ) -> pd.DataFrame:
        """
        计算所有技术指标
        
        Args:
            df: 输入DataFrame
            date_col: 日期列名
            col1: 标的1列名
            col2: 标的2列名
            window: 滚动窗口长度，默认20
            bb_k: 布林带倍数k，默认2.0
            
        Returns:
            pd.DataFrame: 包含所有技术指标的DataFrame
        """
        if window <= 0:
            raise ValueError("window 必须大于 0。")

        out = df.copy()
        
        # 基础比率计算
        out["ratio"] = out[col1] / out[col2]
        
        # 使用 pandas rolling 计算布林带
        rolling_obj = out["ratio"].rolling(window=window, min_periods=max(1, window // 2))
        out["ma"] = rolling_obj.mean()
        out["std"] = rolling_obj.std()
        out["upper"] = out["ma"] + bb_k * out["std"]
        out["lower"] = out["ma"] - bb_k * out["std"]
        
        # 额外的技术指标
        out["rsi"] = self.compute_rsi(out["ratio"], window=14)
        out["momentum"] = out["ratio"].pct_change(periods=5) * 100
        out["volatility"] = out["ratio"].rolling(window=window).std() / out["ratio"].rolling(window=window).mean() * 100
        
        return out
    
    def compute_rsi(self, prices: pd.Series, window: int = 14) -> pd.Series:
        """
        计算相对强弱指数 (RSI)
        
        Args:
            prices: 价格序列
            window: RSI窗口期，默认14
            
        Returns:
            pd.Series: RSI值序列
        """
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def compute_macd(self, prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """
        计算MACD指标
        
        Args:
            prices: 价格序列
            fast: 快速EMA周期，默认12
            slow: 慢速EMA周期，默认26
            signal: 信号线周期，默认9
            
        Returns:
            Dict[str, pd.Series]: MACD线、信号线和柱状图
        """
        ema_fast = prices.ewm(span=fast).mean()
        ema_slow = prices.ewm(span=slow).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal).mean()
        histogram = macd_line - signal_line
        
        return {
            'macd': macd_line,
            'signal': signal_line,
            'histogram': histogram
        }
    
    def compute_stochastic(self, prices: pd.Series, high: pd.Series, low: pd.Series, window: int = 14) -> Dict[str, pd.Series]:
        """
        计算随机指标 (Stochastic Oscillator)
        
        Args:
            prices: 收盘价序列
            high: 最高价序列
            low: 最低价序列
            window: 窗口期，默认14
            
        Returns:
            Dict[str, pd.Series]: %K线和%D线
        """
        lowest_low = low.rolling(window=window).min()
        highest_high = high.rolling(window=window).max()
        
        k_percent = 100 * ((prices - lowest_low) / (highest_high - lowest_low))
        d_percent = k_percent.rolling(window=3).mean()
        
        return {
            'k_percent': k_percent,
            'd_percent': d_percent
        }
    
    def generate_trading_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        生成交易信号
        
        Args:
            df: 包含技术指标的DataFrame
            
        Returns:
            pd.DataFrame: 添加了交易信号的DataFrame
        """
        out = df.copy()
        
        # 布林带信号
        out['bb_signal'] = 'hold'
        out.loc[out['ratio'] > out['upper'], 'bb_signal'] = 'sell'
        out.loc[out['ratio'] < out['lower'], 'bb_signal'] = 'buy'
        
        # RSI信号
        out['rsi_signal'] = 'hold'
        out.loc[out['rsi'] > 70, 'rsi_signal'] = 'sell'
        out.loc[out['rsi'] < 30, 'rsi_signal'] = 'buy'
        
        # 综合信号（简单多数投票）
        out['combined_signal'] = 'hold'
        buy_conditions = (out['bb_signal'] == 'buy') | (out['rsi_signal'] == 'buy')
        sell_conditions = (out['bb_signal'] == 'sell') | (out['rsi_signal'] == 'sell')
        
        out.loc[buy_conditions, 'combined_signal'] = 'buy'
        out.loc[sell_conditions, 'combined_signal'] = 'sell'
        
        return out
    
    def analyze_mean_reversion(self, df: pd.DataFrame, window: int = 20) -> Dict[str, Any]:
        """
        分析均值回归特性
        
        Args:
            df: 包含比率数据的DataFrame
            window: 分析窗口期
            
        Returns:
            Dict[str, Any]: 均值回归分析结果
        """
        ratio_series = df['ratio'].dropna()
        
        if len(ratio_series) < window:
            return {'error': 'Insufficient data for analysis'}
        
        # 计算统计特性
        mean_ratio = ratio_series.mean()
        std_ratio = ratio_series.std()
        current_ratio = ratio_series.iloc[-1]
        
        # 计算Z-score
        z_score = (current_ratio - mean_ratio) / std_ratio if std_ratio > 0 else 0
        
        # 计算半衰期（简化版本）
        ratio_diff = ratio_series.diff().dropna()
        lagged_ratio = ratio_series.shift(1).dropna()
        
        # 确保长度一致
        min_len = min(len(ratio_diff), len(lagged_ratio))
        if min_len > 1:
            ratio_diff = ratio_diff.iloc[-min_len:]
            lagged_ratio = lagged_ratio.iloc[-min_len:]
            
            # 简单线性回归计算均值回归速度
            correlation = np.corrcoef(ratio_diff, lagged_ratio)[0, 1]
            mean_reversion_speed = -correlation if not np.isnan(correlation) else 0
        else:
            mean_reversion_speed = 0
        
        return {
            'mean': mean_ratio,
            'std': std_ratio,
            'current': current_ratio,
            'z_score': z_score,
            'mean_reversion_speed': mean_reversion_speed,
            'is_overbought': z_score > 2,
            'is_oversold': z_score < -2,
            'deviation_from_mean': current_ratio - mean_ratio
        }
    
    def calculate_performance_metrics(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        计算回测表现指标（如果数据足够）
        
        Args:
            df: 包含交易信号的DataFrame
            
        Returns:
            Dict[str, float]: 表现指标
        """
        if 'combined_signal' not in df.columns:
            return {'error': 'No trading signals found'}
        
        signals = df['combined_signal'].dropna()
        if len(signals) < 2:
            return {'error': 'Insufficient signals for performance analysis'}
        
        # 简单的信号统计
        total_signals = len(signals)
        buy_signals = (signals == 'buy').sum()
        sell_signals = (signals == 'sell').sum()
        hold_signals = (signals == 'hold').sum()
        
        # 计算信号比率
        buy_ratio = buy_signals / total_signals * 100
        sell_ratio = sell_signals / total_signals * 100
        hold_ratio = hold_signals / total_signals * 100
        
        return {
            'total_signals': total_signals,
            'buy_signals': buy_signals,
            'sell_signals': sell_signals,
            'hold_signals': hold_signals,
            'buy_ratio': buy_ratio,
            'sell_ratio': sell_ratio,
            'hold_ratio': hold_ratio
        }
