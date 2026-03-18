"""
技术指标计算服务
支持：MA, EMA, MACD, RSI, KDJ, 布林带, 量比等
兼容通达信指标计算逻辑
"""
import pandas as pd
import numpy as np
from typing import Optional, Dict, Tuple


def calc_ma(series: pd.Series, period: int) -> pd.Series:
    """简单移动平均线 MA"""
    return series.rolling(window=period).mean()


def calc_ema(series: pd.Series, period: int) -> pd.Series:
    """指数移动平均线 EMA"""
    return series.ewm(span=period, adjust=False).mean()


def calc_macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """
    MACD指标
    返回: (DIF, DEA, MACD柱)
    MACD柱 = (DIF - DEA) * 2
    """
    ema_fast = calc_ema(close, fast)
    ema_slow = calc_ema(close, slow)
    dif = ema_fast - ema_slow
    dea = calc_ema(dif, signal)
    macd_hist = (dif - dea) * 2
    return dif, dea, macd_hist


def calc_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """RSI相对强弱指标"""
    delta = close.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50)


def calc_kdj(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """
    KDJ随机指标
    返回: (K, D, J)
    """
    lowest_low = low.rolling(window=period).min()
    highest_high = high.rolling(window=period).max()
    rsv = (close - lowest_low) / (highest_high - lowest_low + 1e-10) * 100
    k = rsv.ewm(com=2, adjust=False).mean()
    d = k.ewm(com=2, adjust=False).mean()
    j = 3 * k - 2 * d
    return k, d, j


def calc_bollinger(close: pd.Series, period: int = 20, std_dev: float = 2.0) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """
    布林带 (Bollinger Bands)
    返回: (上轨, 中轨, 下轨)
    """
    mid = calc_ma(close, period)
    std = close.rolling(window=period).std()
    upper = mid + std_dev * std
    lower = mid - std_dev * std
    return upper, mid, lower


def cross_up(series_a: pd.Series, series_b: pd.Series) -> pd.Series:
    """A从下向上穿越B（金叉）"""
    return (series_a.shift(1) < series_b.shift(1)) & (series_a >= series_b)


def cross_down(series_a: pd.Series, series_b: pd.Series) -> pd.Series:
    """A从上向下穿越B（死叉）"""
    return (series_a.shift(1) > series_b.shift(1)) & (series_a <= series_b)


def hhv(series: pd.Series, period: int) -> pd.Series:
    """N日内最高值 HHV"""
    return series.rolling(window=period).max()


def llv(series: pd.Series, period: int) -> pd.Series:
    """N日内最低值 LLV"""
    return series.rolling(window=period).min()


def calc_all_indicators(df: pd.DataFrame) -> Dict:
    """
    计算所有技术指标，返回最新值字典
    df必须包含列：date, open, close, high, low, volume, turnover_rate
    """
    if df.empty or len(df) < 5:
        return {}

    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]

    result = {}

    # 移动平均线
    for period in [5, 10, 20, 30, 60, 120]:
        if len(df) >= period:
            ma = calc_ma(close, period)
            result[f"ma{period}"] = round(float(ma.iloc[-1]), 3)

    # EMA
    for period in [12, 26]:
        ema = calc_ema(close, period)
        result[f"ema{period}"] = round(float(ema.iloc[-1]), 3)

    # MACD
    if len(df) >= 35:
        dif, dea, hist = calc_macd(close)
        result["macd_dif"] = round(float(dif.iloc[-1]), 4)
        result["macd_dea"] = round(float(dea.iloc[-1]), 4)
        result["macd_hist"] = round(float(hist.iloc[-1]), 4)
        # 是否金叉/死叉
        if len(df) >= 36:
            result["macd_golden_cross"] = bool(cross_up(dif, dea).iloc[-1])
            result["macd_death_cross"] = bool(cross_down(dif, dea).iloc[-1])
            # 最近N天内金叉/死叉
            recent_golden = cross_up(dif, dea).iloc[-5:].any()
            recent_death = cross_down(dif, dea).iloc[-5:].any()
            result["macd_recent_golden"] = bool(recent_golden)
            result["macd_recent_death"] = bool(recent_death)
            result["macd_above_zero"] = bool(dif.iloc[-1] > 0)

    # RSI
    if len(df) >= 20:
        result["rsi6"] = round(float(calc_rsi(close, 6).iloc[-1]), 2)
        result["rsi12"] = round(float(calc_rsi(close, 12).iloc[-1]), 2)
        result["rsi24"] = round(float(calc_rsi(close, 24).iloc[-1]), 2)

    # KDJ
    if len(df) >= 9:
        k, d, j = calc_kdj(high, low, close)
        result["kdj_k"] = round(float(k.iloc[-1]), 2)
        result["kdj_d"] = round(float(d.iloc[-1]), 2)
        result["kdj_j"] = round(float(j.iloc[-1]), 2)
        result["kdj_golden_cross"] = bool(cross_up(k, d).iloc[-1])

    # 布林带
    if len(df) >= 20:
        upper, mid, lower = calc_bollinger(close)
        result["boll_upper"] = round(float(upper.iloc[-1]), 3)
        result["boll_mid"] = round(float(mid.iloc[-1]), 3)
        result["boll_lower"] = round(float(lower.iloc[-1]), 3)
        current_price = float(close.iloc[-1])
        # 布林带位置
        boll_range = float(upper.iloc[-1]) - float(lower.iloc[-1])
        if boll_range > 0:
            result["boll_position"] = round((current_price - float(lower.iloc[-1])) / boll_range, 3)

    # 突破指标
    for period in [5, 10, 20, 60]:
        if len(df) > period:
            result[f"break_high_{period}"] = bool(close.iloc[-1] > hhv(close, period).iloc[-2])
            result[f"break_low_{period}"] = bool(close.iloc[-1] < llv(close, period).iloc[-2])

    # 均量
    if len(df) >= 5:
        vol_ma5 = calc_ma(volume, 5)
        vol_ma10 = calc_ma(volume, min(10, len(df)))
        result["volume_ma5"] = round(float(vol_ma5.iloc[-1]), 0)
        result["volume_ma10"] = round(float(vol_ma10.iloc[-1]), 0)

    return result


def generate_signals(quote: Dict, indicators: Dict) -> Tuple[list, str, str]:
    """
    根据行情和指标生成交易信号
    返回: (信号列表, 建议, 建议详情)
    """
    signals = []
    bull_count = 0
    bear_count = 0
    price = quote.get("price", 0)

    # MACD信号
    if indicators.get("macd_golden_cross"):
        signals.append({"type": "buy", "reason": "MACD金叉", "strength": 4})
        bull_count += 2
    elif indicators.get("macd_recent_golden") and not indicators.get("macd_recent_death"):
        signals.append({"type": "buy", "reason": "近期MACD金叉", "strength": 3})
        bull_count += 1
    if indicators.get("macd_death_cross"):
        signals.append({"type": "sell", "reason": "MACD死叉", "strength": 4})
        bear_count += 2
    elif indicators.get("macd_recent_death") and not indicators.get("macd_recent_golden"):
        signals.append({"type": "sell", "reason": "近期MACD死叉", "strength": 3})
        bear_count += 1
    if indicators.get("macd_above_zero"):
        signals.append({"type": "watch", "reason": "MACD在零轴上方", "strength": 2})
        bull_count += 1
    else:
        bear_count += 1

    # RSI信号
    rsi6 = indicators.get("rsi6", 50)
    rsi12 = indicators.get("rsi12", 50)
    if rsi6 < 20:
        signals.append({"type": "buy", "reason": f"RSI超卖({rsi6:.1f})", "strength": 4})
        bull_count += 2
    elif rsi6 < 30:
        signals.append({"type": "buy", "reason": f"RSI偏低({rsi6:.1f})", "strength": 2})
        bull_count += 1
    elif rsi6 > 80:
        signals.append({"type": "sell", "reason": f"RSI超买({rsi6:.1f})", "strength": 4})
        bear_count += 2
    elif rsi6 > 70:
        signals.append({"type": "sell", "reason": f"RSI偏高({rsi6:.1f})", "strength": 2})
        bear_count += 1

    # 均线信号
    ma5 = indicators.get("ma5")
    ma10 = indicators.get("ma10")
    ma20 = indicators.get("ma20")
    ma60 = indicators.get("ma60")

    if ma5 and ma10 and ma20:
        if ma5 > ma10 > ma20:
            signals.append({"type": "buy", "reason": "均线多头排列", "strength": 3})
            bull_count += 1
        elif ma5 < ma10 < ma20:
            signals.append({"type": "sell", "reason": "均线空头排列", "strength": 3})
            bear_count += 1

    if ma20 and price > 0:
        if price > ma20:
            signals.append({"type": "watch", "reason": f"价格在MA20上方({ma20:.2f})", "strength": 2})
            bull_count += 1
        else:
            signals.append({"type": "watch", "reason": f"价格在MA20下方({ma20:.2f})", "strength": 2})
            bear_count += 1

    # KDJ信号
    kdj_j = indicators.get("kdj_j", 50)
    if indicators.get("kdj_golden_cross"):
        signals.append({"type": "buy", "reason": "KDJ金叉", "strength": 3})
        bull_count += 1
    if kdj_j < 10:
        signals.append({"type": "buy", "reason": f"KDJ超卖J={kdj_j:.1f}", "strength": 3})
        bull_count += 1
    elif kdj_j > 90:
        signals.append({"type": "sell", "reason": f"KDJ超买J={kdj_j:.1f}", "strength": 3})
        bear_count += 1

    # 布林带信号
    boll_pos = indicators.get("boll_position")
    if boll_pos is not None:
        if boll_pos < 0.1:
            signals.append({"type": "buy", "reason": "触及布林下轨", "strength": 3})
            bull_count += 1
        elif boll_pos > 0.9:
            signals.append({"type": "sell", "reason": "触及布林上轨", "strength": 2})
            bear_count += 1

    # 量价信号
    vol_ratio = quote.get("volume_ratio", 1.0)
    change_pct = quote.get("change_pct", 0)
    if vol_ratio > 2.0 and change_pct > 2:
        signals.append({"type": "buy", "reason": f"量价齐升(量比{vol_ratio:.1f})", "strength": 3})
        bull_count += 1
    elif vol_ratio > 2.0 and change_pct < -2:
        signals.append({"type": "sell", "reason": f"放量下跌(量比{vol_ratio:.1f})", "strength": 3})
        bear_count += 1

    # 价格突破
    if indicators.get("break_high_20"):
        signals.append({"type": "buy", "reason": "突破20日高点", "strength": 4})
        bull_count += 2

    # 综合建议
    if bull_count >= 4:
        suggestion = "建议买入"
        detail = f"多项买入信号({bull_count}个看涨, {bear_count}个看跌)，技术面偏强"
    elif bull_count >= 2 and bull_count > bear_count:
        suggestion = "建议关注"
        detail = f"技术面偏多({bull_count}个看涨, {bear_count}个看跌)，可关注介入时机"
    elif bear_count >= 4:
        suggestion = "建议卖出"
        detail = f"多项卖出信号({bear_count}个看跌, {bull_count}个看涨)，技术面偏弱"
    elif bear_count >= 2 and bear_count > bull_count:
        suggestion = "建议减仓"
        detail = f"技术面偏空({bear_count}个看跌, {bull_count}个看涨)，注意风险"
    else:
        suggestion = "建议观望"
        detail = f"信号不明确({bull_count}个看涨, {bear_count}个看跌)，等待明确方向"

    return signals, suggestion, detail
