"""
自定义选股公式实现
1. 砖型图+B1宽松版
2. 严格B1（带量价过滤）

通达信特有函数说明：
  SMA(x, N, M) = EWM，alpha = M/N，即：today = (yesterday*(N-M) + today*M) / N
  REFX(x, N)   = 在历史数据上做前瞻N根K线（用于找历史拐点）
"""
import pandas as pd
import numpy as np
from typing import Optional


# ─── 通达信工具函数 ──────────────────────────────────────────

def sma_tdx(series: pd.Series, n: int, m: int) -> pd.Series:
    """TDX SMA: today = (yesterday*(N-M) + today*M) / N，即 alpha=M/N 的EWM"""
    return series.ewm(alpha=m / n, adjust=False).mean()


def hhv(series: pd.Series, n: int) -> pd.Series:
    return series.rolling(n, min_periods=1).max()


def llv(series: pd.Series, n: int) -> pd.Series:
    return series.rolling(n, min_periods=1).min()


def ref(series: pd.Series, n: int) -> pd.Series:
    return series.shift(n)


def count_cond(condition: pd.Series, n: int) -> pd.Series:
    """统计N周期内condition为True的次数"""
    return condition.astype(int).rolling(n, min_periods=1).sum()


def barslast(condition: pd.Series) -> pd.Series:
    """距离上次条件成立的bar数"""
    result = pd.Series(np.nan, index=condition.index)
    last_idx = -1
    for i in range(len(condition)):
        if condition.iloc[i]:
            last_idx = i
        result.iloc[i] = i - last_idx if last_idx >= 0 else np.nan
    return result


# ─── 公式1：砖型图 + B1宽松版 ────────────────────────────────

def calc_zhuanxing_b1(df: pd.DataFrame) -> bool:
    """
    砖型图+B1选股（B1宽松版）
    需要列：close(C), high(H), low(L)
    返回True表示今日满足条件
    """
    if len(df) < 120:
        return False

    C = df["close"]
    H = df["high"]
    L = df["low"]

    # ── 砖型图计算 ──
    VAR1A = (hhv(H, 4) - C) / (hhv(H, 4) - llv(L, 4) + 1e-10) * 100 - 90
    VAR2A = sma_tdx(VAR1A, 4, 1) + 100
    VAR3A = (C - llv(L, 4)) / (hhv(H, 4) - llv(L, 4) + 1e-10) * 100
    VAR4A = sma_tdx(VAR3A, 6, 1)
    VAR5A = sma_tdx(VAR4A, 6, 1) + 100
    VAR6A = VAR5A - VAR2A
    ZX = VAR6A.where(VAR6A > 4, 0).where(VAR6A <= 4, VAR6A - 4)
    # IF(VAR6A>4, VAR6A-4, 0)
    ZX = pd.Series(
        np.where(VAR6A > 4, VAR6A - 4, 0),
        index=df.index
    )

    # ── 砖型图买入信号 ──
    ZX_prev = ref(ZX, 1)
    lv_zhuan = (ZX_prev < ZX) & (ZX_prev > 0)      # 绿转红
    mz_23    = ZX > ZX_prev * (2.0 / 3.0)            # 满足2/3
    ZX_buy   = lv_zhuan & mz_23

    # ── KDJ计算 ──
    DEN = hhv(H, 9) - llv(L, 9) + 1e-10
    RSV = (C - llv(L, 9)) / DEN * 100
    K   = sma_tdx(RSV, 3, 1)
    D   = sma_tdx(K,   3, 1)
    J   = 3 * K - 2 * D

    # ── B1宽松：J拐点（历史底部J均值） ──
    # REFX(J,1) = 下一根J值（前瞻），用于判断是否是局部最低
    J_next = J.shift(-1)   # 前瞻1根
    J_prev = J.shift(1)

    j_inflection = (
        (J < J_prev) &
        (J < J_next.fillna(J)) &   # 末尾用自身填充
        (J < 55) &
        (J < D) &
        (J < K) &
        (K < D)
    )

    # MIN_J：短中长三段历史最低J的加权均值
    def avg_j_at_inflection(n: int) -> pd.Series:
        j_vals = J.where(j_inflection, 0)
        cnt    = count_cond(j_inflection, n).replace(0, np.nan)
        return j_vals.rolling(n, min_periods=1).sum() / cnt

    MIN_J_short  = avg_j_at_inflection(28)
    MIN_J_mid    = avg_j_at_inflection(57)
    MIN_J_long   = avg_j_at_inflection(114) + 10
    MIN_J        = (MIN_J_short + MIN_J_mid + MIN_J_long) / 3.0

    IS_B1 = J <= MIN_J.fillna(J + 1)   # fillna使空时不满足

    # ── 最终选股 ──
    signal = ZX_buy & IS_B1

    # 检查最新一根K线是否满足
    return bool(signal.iloc[-1]) if not signal.empty else False


# ─── 公式2：严格B1（带量价过滤）──────────────────────────────

def calc_strict_b1(df: pd.DataFrame, turnover_value: float = 0.0,
                    market_cap: float = 0.0) -> bool:
    """
    严格B1选股
    需要列：close(C), open(O), high(H), low(L), volume(VOL), turnover(AMOUNT)
    turnover_value: 今日成交额（元），用于补充计算
    market_cap: 流通市值（元），用于MVOK判断
    """
    if len(df) < 120:
        return False

    C   = df["close"]
    O   = df["open"]
    H   = df["high"]
    L   = df["low"]
    VOL = df["volume"]
    AMT = df["turnover"]    # 成交额（元）

    # ── KDJ ──
    DEN = hhv(H, 9) - llv(L, 9)
    RSV = pd.Series(
        np.where(DEN == 0, 50, (C - llv(L, 9)) / (DEN + 1e-10) * 100),
        index=df.index
    )
    K = sma_tdx(RSV, 3, 1)
    D = sma_tdx(K,   3, 1)
    J = 3 * K - 2 * D

    J_OK = J.iloc[-1] <= 13

    # ── 阴阳量 ──
    REAL_YANG = (C > O) & ~(C < ref(C, 1))
    REAL_YIN  = (C < O) & ~(C > ref(C, 1))

    VOL_YANG21 = (VOL * REAL_YANG.astype(int)).rolling(21, min_periods=1).sum()
    VOL_YIN21  = (VOL * REAL_YIN .astype(int)).rolling(21, min_periods=1).sum()
    VOL_YANG14 = (VOL * REAL_YANG.astype(int)).rolling(14, min_periods=1).sum()
    VOL_YIN14  = (VOL * REAL_YIN .astype(int)).rolling(14, min_periods=1).sum()

    YANGYIN_OK = (
        (VOL_YANG21.iloc[-1] > 1.5 * VOL_YIN21.iloc[-1]) or
        (VOL_YANG14.iloc[-1] > 1.5 * VOL_YIN14.iloc[-1])
    )

    # ── 流动性（日均成交额 >= 500万元） ──
    A28 = AMT.rolling(28, min_periods=1).mean() / 1e8   # 亿元
    LQ  = float(A28.iloc[-1]) >= 0.005   # 500万 = 0.05亿 → 0.005亿... wait
    # 原公式: A28>=0.005 单位是亿，所以0.005亿=50万
    # 修正: A28 = MA(AMOUNT,28)/100000000，AMOUNT是元，0.005亿=500万元
    # LQ: 日均成交额 >= 500万
    LQ = float(A28.iloc[-1]) >= 0.005

    # ── 市值 >= 50亿 ──
    # MV = C * CAPITAL * 100 / 1e8，CAPITAL是股本（万股）
    # 用 market_cap（流通市值元） / 1e8 近似总市值亿元
    MVOK = (market_cap / 1e8) >= 50 if market_cap > 0 else True  # 无数据时不过滤

    # ── 高位放量阴线过滤（近28天无高位放量阴线） ──
    O85    = llv(O, 28) + 0.925 * (hhv(O, 28) - llv(O, 28))
    TOP15O = O >= O85
    FD15   = (C < ref(C, 1)) & (C <= O) & (VOL >= 1.15 * ref(VOL, 1))
    GOOD28 = count_cond(TOP15O & FD15, 28).iloc[-1] == 0

    # ── 最大量不是阴线 ──
    MAXVOL28 = hhv(VOL, 28)
    MAX28_OK = count_cond((VOL == MAXVOL28) & REAL_YIN, 28).iloc[-1] == 0

    # ── ①倍量柱（近28天 >= 3根） ──
    AVG40   = VOL.rolling(40, min_periods=1).mean()
    PLRY    = (VOL > 1.8 * ref(VOL, 1)) & (C > O) & (VOL > AVG40)
    PLRY_CNT = count_cond(PLRY, 28).iloc[-1] >= 3

    # ── ②关键K线 ──
    V40P   = ref(VOL, 1).rolling(40, min_periods=1).mean()
    BD     = (C > ref(C, 1)) & (C >= O)
    BIGV   = VOL > 1.75 * V40P
    R55    = llv(C, 40) + 0.55 * (hhv(C, 40) - llv(C, 40))
    POSOK  = C > R55
    TRIGGER_K = BD & BIGV & POSOK

    TRIGGER = bool(PLRY_CNT) or bool(TRIGGER_K.iloc[-1])

    # ── 最终选股 ──
    return bool(
        TRIGGER and J_OK and LQ and MVOK and GOOD28 and MAX28_OK and YANGYIN_OK
    )
