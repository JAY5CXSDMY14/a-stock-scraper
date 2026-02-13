# 🇨🇳 A股实时数据爬虫

> 基于Baostock的A股数据获取与实时分析

## 功能

- 📊 实时行情获取（大盘指数 + 个股）
- 📈 K线数据（历史走势）
- 🔍 个股筛选（涨跌幅、成交量）
- 📉 技术指标计算（MA、MACD、RSI）
- ⏰ 定时监控与提醒

## 安装

```bash
pip install baostock pandas numpy
```

## 使用

### 1. 获取大盘指数
```bash
python3 a_stock_scraper.py --index
```

### 2. 获取个股行情
```bash
python3 a_stock_scraper.py --stock 600519  # 贵州茅台
```

### 3. 获取K线数据
```bash
python3 a_stock_scraper.py --kline 600519 --days 30
```

### 4. 实时监控（定时任务）
```bash
python3 a_stock_scraper.py --monitor
```

## 数据源

- **Baostock** - 免费A股数据接口
- 无需API Key，直接使用

## 定时任务示例

添加到crontab：
```bash
# 每天9:30-15:00每30分钟监控
*/30 9-15 * * 1-5 cd ~/a-stock-scraper && python3 a_stock_scraper.py --monitor
```

---

*Created: 2026-02-13*
