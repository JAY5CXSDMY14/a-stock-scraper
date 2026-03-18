from pydantic import BaseModel
from typing import Optional, List


class StockQuote(BaseModel):
    code: str
    name: str
    price: float
    change_pct: float          # 涨跌幅%
    change_amount: float       # 涨跌额
    volume: float              # 成交量(手)
    turnover: float            # 成交额(元)
    amplitude: float           # 振幅%
    turnover_rate: float       # 换手率%
    volume_ratio: float        # 量比
    high: float
    low: float
    open: float
    prev_close: float
    total_market_cap: float    # 总市值
    float_market_cap: float    # 流通市值
    pb_ratio: float            # 市净率
    industry: str              # 所属行业
    exchange: str              # sh / sz


class KLineBar(BaseModel):
    date: str
    open: float
    close: float
    high: float
    low: float
    volume: float
    turnover: float
    change_pct: float
    turnover_rate: float


class TechnicalIndicators(BaseModel):
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None
    ma60: Optional[float] = None
    macd_dif: Optional[float] = None
    macd_dea: Optional[float] = None
    macd_hist: Optional[float] = None      # MACD柱 = (DIF-DEA)*2
    rsi6: Optional[float] = None
    rsi12: Optional[float] = None
    rsi24: Optional[float] = None
    kdj_k: Optional[float] = None
    kdj_d: Optional[float] = None
    kdj_j: Optional[float] = None
    boll_upper: Optional[float] = None
    boll_mid: Optional[float] = None
    boll_lower: Optional[float] = None


class StockSignal(BaseModel):
    code: str
    name: str
    signal_type: str    # "buy" / "sell" / "hold" / "watch"
    reason: str         # 信号原因描述
    strength: int       # 信号强度 1-5
    price: float


class StockDetail(BaseModel):
    quote: StockQuote
    klines: List[KLineBar]
    indicators: TechnicalIndicators
    signals: List[StockSignal]
    suggestion: str     # "建议买入" / "建议卖出" / "建议持有" / "建议观望"
    suggestion_detail: str  # 详细说明
