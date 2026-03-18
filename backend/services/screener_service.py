"""
选股引擎服务
支持通达信风格的条件筛选
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Optional
import logging

from services.data_service import fetch_all_a_stocks, fetch_kline
from services.indicator_service import (
    calc_ma, calc_ema, calc_macd, calc_rsi, calc_kdj,
    calc_bollinger, cross_up, cross_down, hhv, llv, calc_all_indicators
)
from models.strategy import Strategy, StrategyCondition, ScreenResult

from services.custom_formulas import calc_zhuanxing_b1, calc_strict_b1

logger = logging.getLogger(__name__)

# 需要K线数据的条件类型
KLINE_CONDITIONS = {
    "rsi", "macd_cross", "ma_cross", "price_vs_ma",
    "price_breakout", "price_breakdown",
    "custom_zhuanxing_b1", "custom_strict_b1",
}


def _check_condition_basic(stock: Dict, cond: StrategyCondition) -> Optional[bool]:
    """
    检查不需要K线数据的基础条件
    返回None表示该条件不适用（需要K线数据）
    """
    t = cond.condition_type
    op = cond.operator
    val = cond.value
    val2 = cond.value2

    def compare(actual, op, val, val2=0):
        if op == ">": return actual > val
        if op == ">=": return actual >= val
        if op == "<": return actual < val
        if op == "<=": return actual <= val
        if op == "==": return abs(actual - val) < 0.01
        if op == "range": return val <= actual <= val2
        return False

    if t == "price_change_pct":
        return compare(stock.get("change_pct", 0), op, val, val2)
    elif t == "volume_ratio":
        return compare(stock.get("volume_ratio", 0), op, val, val2)
    elif t == "turnover_rate":
        return compare(stock.get("turnover_rate", 0), op, val, val2)
    elif t == "pb_ratio":
        pb = stock.get("pb_ratio", 0)
        if pb <= 0: return None
        return compare(pb, op, val, val2)
    elif t == "market_cap":
        cap = stock.get("float_market_cap", 0) / 1e8  # 转为亿元
        if cap <= 0: return None
        return compare(cap, op, val, val2)
    elif t == "industry":
        industry = stock.get("industry", "")
        if op == "in":
            industries = cond.string_value.split(",")
            return any(ind.strip() in industry for ind in industries)
        elif op == "not_in":
            industries = cond.string_value.split(",")
            return not any(ind.strip() in industry for ind in industries)
        elif op == "==":
            return cond.string_value in industry
        return None
    return None  # 需要K线数据的条件


def _check_condition_kline(df: pd.DataFrame, indicators: Dict, cond: StrategyCondition) -> bool:
    """检查需要K线数据的技术指标条件"""
    if df.empty:
        return False

    t = cond.condition_type
    op = cond.operator
    val = cond.value
    period = cond.period
    period2 = cond.period2

    close = df["close"]
    high = df["high"]
    low = df["low"]
    current_price = float(close.iloc[-1])

    if t == "rsi":
        rsi = calc_rsi(close, period)
        if len(rsi.dropna()) == 0:
            return False
        current_rsi = float(rsi.iloc[-1])
        if op == ">": return current_rsi > val
        if op == "<": return current_rsi < val
        if op == ">=": return current_rsi >= val
        if op == "<=": return current_rsi <= val
        if op == "range": return val <= current_rsi <= cond.value2
        return False

    elif t == "macd_cross":
        dif, dea, _ = calc_macd(close)
        if op == "cross_up":
            return bool(cross_up(dif, dea).iloc[-1]) or bool(cross_up(dif, dea).iloc[-3:].any())
        elif op == "cross_down":
            return bool(cross_down(dif, dea).iloc[-1]) or bool(cross_down(dif, dea).iloc[-3:].any())
        elif op == ">":  # DIF > DEA (MACD区域在零轴上方)
            return float(dif.iloc[-1]) > float(dea.iloc[-1])
        elif op == "<":
            return float(dif.iloc[-1]) < float(dea.iloc[-1])
        return False

    elif t == "ma_cross":
        if len(df) < max(period, period2) + 1:
            return False
        ma_fast = calc_ma(close, period)
        ma_slow = calc_ma(close, period2)
        if op == "cross_up":
            return bool(cross_up(ma_fast, ma_slow).iloc[-1]) or bool(cross_up(ma_fast, ma_slow).iloc[-3:].any())
        elif op == "cross_down":
            return bool(cross_down(ma_fast, ma_slow).iloc[-1]) or bool(cross_down(ma_fast, ma_slow).iloc[-3:].any())
        return False

    elif t == "price_vs_ma":
        if len(df) < period:
            return False
        ma = calc_ma(close, period)
        ma_val = float(ma.iloc[-1])
        if op == ">": return current_price > ma_val
        if op == "<": return current_price < ma_val
        if op == ">=": return current_price >= ma_val
        if op == "<=": return current_price <= ma_val
        return False

    elif t == "price_breakout":
        if len(df) <= period:
            return False
        # 价格突破N日高点（不含今日）
        prev_high = float(hhv(close, period).iloc[-2])
        return current_price > prev_high

    elif t == "price_breakdown":
        if len(df) <= period:
            return False
        prev_low = float(llv(close, period).iloc[-2])
        return current_price < prev_low

    elif t == "custom_zhuanxing_b1":
        return calc_zhuanxing_b1(df)

    elif t == "custom_strict_b1":
        # 需要成交额和市值数据，从df补充
        # df应包含 turnover（成交额元）列
        market_cap = 0.0  # 将在screener主流程中传入
        return calc_strict_b1(df)

    return False


def screen_stocks(strategy: Strategy) -> List[ScreenResult]:
    """
    执行选股筛选
    1. 先用基础条件过滤（不需要K线，速度快）
    2. 再对剩余股票获取K线数据，检查技术指标条件
    """
    logger.info(f"开始选股：策略={strategy.name}")

    # 获取全市场数据
    all_stocks = fetch_all_a_stocks(use_cache=True)
    if not all_stocks:
        logger.warning("获取市场数据失败")
        return []

    # 过滤股票池
    if strategy.universe == "custom" and strategy.custom_stocks:
        all_stocks = [s for s in all_stocks if s["code"] in strategy.custom_stocks]
    elif strategy.universe == "hs300":
        # 沪深300成分股（近似：市值前300）
        all_stocks = sorted(all_stocks, key=lambda x: x.get("float_market_cap", 0), reverse=True)[:300]
    elif strategy.universe == "zz500":
        all_stocks = sorted(all_stocks, key=lambda x: x.get("float_market_cap", 0), reverse=True)[300:800]
    elif strategy.universe == "gem":
        all_stocks = [s for s in all_stocks if s["code"].startswith("3")]

    # 过滤ST股、停牌股
    all_stocks = [
        s for s in all_stocks
        if "ST" not in s.get("name", "")
        and "退" not in s.get("name", "")
        and s.get("price", 0) > 0
        and s.get("change_pct", 0) < 20  # 过滤涨停板（避免追高）
    ]

    # 分离基础条件和K线条件
    basic_conds = []
    kline_conds = []
    for cond in strategy.conditions:
        if cond.condition_type in KLINE_CONDITIONS:
            kline_conds.append(cond)
        else:
            basic_conds.append(cond)

    # 第一步：基础条件过滤
    basic_passed = []
    for stock in all_stocks:
        passed = True
        matched = []
        for cond in basic_conds:
            result = _check_condition_basic(stock, cond)
            if result is False:
                passed = False
                break
            elif result is True:
                matched.append(cond.description or cond.condition_type)
        if passed:
            stock["_basic_matched"] = matched
            basic_passed.append(stock)

    logger.info(f"基础条件过滤后剩余 {len(basic_passed)} 只股票")

    # 限制K线查询数量（避免过多请求）
    max_kline_stocks = 200
    if len(basic_passed) > max_kline_stocks:
        # 按量比降序取前N只
        basic_passed = sorted(basic_passed, key=lambda x: x.get("volume_ratio", 0), reverse=True)[:max_kline_stocks]

    # 第二步：K线条件过滤
    results = []
    for stock in basic_passed:
        code = stock["code"]
        kline_matched = list(stock.get("_basic_matched", []))
        kline_pass = True

        if kline_conds:
            df = fetch_kline(code, days=120)
            if df.empty:
                kline_pass = len(kline_conds) == 0
            else:
                indicators = calc_all_indicators(df)
                for cond in kline_conds:
                    ok = _check_condition_kline(df, indicators, cond)
                    if not ok:
                        kline_pass = False
                        break
                    kline_matched.append(cond.description or cond.condition_type)

        if kline_pass:
            signals = _build_signals(stock, kline_matched)
            results.append(ScreenResult(
                code=code,
                name=stock.get("name", ""),
                price=stock.get("price", 0),
                change_pct=stock.get("change_pct", 0),
                volume_ratio=stock.get("volume_ratio", 0),
                turnover_rate=stock.get("turnover_rate", 0),
                industry=stock.get("industry", ""),
                match_score=len(kline_matched),
                matched_conditions=kline_matched,
                signals=signals,
                suggestion=_quick_suggestion(stock),
            ))

    # 按涨跌幅降序排列
    results.sort(key=lambda x: x.change_pct, reverse=True)
    logger.info(f"最终选出 {len(results)} 只股票")
    return results


def _build_signals(stock: Dict, matched: List[str]) -> List[str]:
    signals = []
    change_pct = stock.get("change_pct", 0)
    vol_ratio = stock.get("volume_ratio", 0)
    turnover = stock.get("turnover_rate", 0)
    if vol_ratio > 3:
        signals.append(f"量比异动({vol_ratio:.1f}倍)")
    if vol_ratio > 1.5 and change_pct > 1:
        signals.append("量价齐升")
    if turnover > 10:
        signals.append(f"高换手({turnover:.1f}%)")
    if change_pct > 5:
        signals.append("强势上涨")
    return signals


def _quick_suggestion(stock: Dict) -> str:
    change_pct = stock.get("change_pct", 0)
    vol_ratio = stock.get("volume_ratio", 0)
    if vol_ratio > 2 and change_pct > 3:
        return "建议关注买入"
    elif change_pct > 0:
        return "可以关注"
    else:
        return "建议观望"
