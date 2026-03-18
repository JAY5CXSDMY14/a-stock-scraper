from pydantic import BaseModel
from typing import Optional, List
from datetime import date


class Position(BaseModel):
    code: str
    name: str
    shares: int                    # 持股数量
    cost_price: float              # 成本价
    entry_date: str                # 建仓日期 YYYY-MM-DD
    strategy_id: Optional[str] = None   # 触发买入的策略ID
    notes: Optional[str] = ""          # 备注


class PositionWithProfit(BaseModel):
    position: Position
    current_price: float
    current_value: float           # 当前市值
    cost_value: float              # 成本市值
    profit_amount: float           # 盈亏金额
    profit_pct: float              # 盈亏比例%
    today_change_pct: float        # 今日涨跌幅%
    suggestion: str                # 操作建议
    suggestion_detail: str


class Portfolio(BaseModel):
    positions: List[Position] = []
    cash: float = 0.0              # 可用资金（仅供记录，不做实际交易）


class PortfolioSummary(BaseModel):
    total_cost: float
    total_value: float
    total_profit_amount: float
    total_profit_pct: float
    today_profit_amount: float
    today_profit_pct: float
    positions: List[PositionWithProfit]
