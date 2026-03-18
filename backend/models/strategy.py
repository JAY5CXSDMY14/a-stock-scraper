from pydantic import BaseModel
from typing import Optional, List, Literal


# 策略条件类型
ConditionType = Literal[
    "price_change_pct",   # 涨跌幅
    "volume_ratio",       # 量比
    "turnover_rate",      # 换手率
    "rsi",                # RSI指标
    "macd_cross",         # MACD金叉/死叉
    "ma_cross",           # 均线交叉
    "price_vs_ma",        # 价格与均线关系
    "price_breakout",     # 价格突破N日高点
    "price_breakdown",    # 价格跌破N日低点
    "pb_ratio",           # 市净率
    "market_cap",         # 市值范围
    "industry",           # 行业筛选
    "custom_tdx",         # 自定义TDX公式条件
]


class StrategyCondition(BaseModel):
    condition_type: ConditionType
    operator: str                       # ">", "<", ">=", "<=", "==", "cross_up", "cross_down", "in"
    value: float = 0.0                  # 数值参数
    value2: float = 0.0                 # 第二个数值（用于范围条件）
    period: int = 14                    # 周期参数（均线天数、RSI周期等）
    period2: int = 26                   # 第二个周期参数
    string_value: str = ""              # 字符串参数（行业名称等）
    description: str = ""              # 条件描述


class Strategy(BaseModel):
    id: str
    name: str
    description: str = ""
    tdx_code: str = ""                  # 通达信公式原文（仅供参考）
    conditions: List[StrategyCondition] = []
    universe: str = "all"              # "all" / "hs300" / "zz500" / "gem" / "custom"
    custom_stocks: List[str] = []      # universe="custom"时的股票列表
    stop_loss_pct: float = 8.0         # 止损比例%
    take_profit_pct: float = 20.0      # 止盈比例%
    is_active: bool = True
    created_at: str = ""
    updated_at: str = ""


class ScreenResult(BaseModel):
    code: str
    name: str
    price: float
    change_pct: float
    volume_ratio: float
    turnover_rate: float
    industry: str
    match_score: int               # 满足条件数量
    matched_conditions: List[str]  # 满足的条件描述
    signals: List[str]             # 技术信号描述
    suggestion: str
