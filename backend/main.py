"""
A股交易助手 - FastAPI 后端服务
为iOS App提供API支持

启动方式：
    cd backend && python main.py
    或：uvicorn main:app --host 0.0.0.0 --port 8000 --reload

API文档：http://localhost:8000/docs
"""
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from routers import market, stocks, portfolio, strategy, screener, watchlist

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 A股交易助手API服务启动")
    logger.info("📖 API文档: http://localhost:8000/docs")
    yield
    logger.info("👋 API服务已关闭")


app = FastAPI(
    title="A股交易助手 API",
    description="""
## A股选股与交易辅助系统后端API

### 功能模块
- **市场行情** (`/api/market`) - 指数、涨跌榜、市场概况
- **股票分析** (`/api/stocks`) - 个股行情、K线、技术指标、交易信号
- **选股引擎** (`/api/screener`) - 基于策略条件筛选全市场
- **持仓管理** (`/api/portfolio`) - 持仓记录、盈亏统计、操作建议
- **自选股** (`/api/watchlist`) - 自选股管理与实时监控
- **策略管理** (`/api/strategy`) - 创建、编辑选股策略（支持通达信风格条件）
    """,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(market.router, prefix="/api/market", tags=["市场行情"])
app.include_router(stocks.router, prefix="/api/stocks", tags=["股票分析"])
app.include_router(screener.router, prefix="/api/screener", tags=["选股引擎"])
app.include_router(portfolio.router, prefix="/api/portfolio", tags=["持仓管理"])
app.include_router(watchlist.router, prefix="/api/watchlist", tags=["自选股"])
app.include_router(strategy.router, prefix="/api/strategy", tags=["策略管理"])


@app.get("/", tags=["状态"])
async def root():
    return {
        "service": "A股交易助手API",
        "status": "running",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health", tags=["状态"])
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
