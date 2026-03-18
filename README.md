# 执行策略 - A股选股交易助手

A股实时选股与交易辅助系统，支持自定义通达信风格选股策略，提供持仓管理、自选股监控和操作建议。

## 项目结构

```
.
├── backend/               # Python FastAPI 后端（在Mac上运行）
│   ├── main.py            # 启动入口
│   ├── services/          # 数据服务、选股引擎、指标计算
│   │   ├── data_service.py        # 东方财富实时行情
│   │   ├── indicator_service.py   # 技术指标（MA/MACD/RSI/KDJ/布林带）
│   │   ├── screener_service.py    # 选股引擎
│   │   ├── custom_formulas.py     # 自定义公式（砖型图+B1 / 严格B1）
│   │   └── storage_service.py     # JSON本地存储
│   ├── routers/           # API路由
│   ├── models/            # 数据模型
│   ├── data/              # 本地数据（持仓/自选/策略）
│   └── requirements.txt
└── ios/StockAssistant/    # SwiftUI iOS/macOS App
    ├── StockAssistantApp.swift
    ├── Models/            # 数据模型
    ├── Services/          # APIService（连接后端）
    ├── ViewModels/        # MVVM ViewModel
    └── Views/             # SwiftUI 界面
        ├── Home/          # 市场行情首页
        ├── Screener/      # 智能选股
        ├── Portfolio/     # 我的持仓
        ├── Watchlist/     # 自选股
        ├── Strategy/      # 策略管理
        └── Settings/      # 设置（服务器地址）
```

## 内置策略

| 策略名 | 说明 |
|--------|------|
| 量价突破策略 | 量比>1.5 + 价格站上MA20 + 涨幅>1% |
| MACD金叉策略 | MACD近期金叉 + RSI<70 |
| 20日突破策略 | 突破20日高点 + 量比>1.5 + 换手>3% |
| **砖型图+B1（宽松版）** | 砖型图绿转红+满足2/3 AND J值低于历史B1均值 |
| **严格B1（量价过滤）** | J<=13 + 倍量柱/关键K + 阴阳量比>1.5 + 无高位放量阴线 |

## 快速开始

### 1. 启动后端（在Mac上）

```bash
cd backend
pip install -r requirements.txt
python main.py
```

服务启动后访问：
- **API文档**：http://localhost:8000/docs
- **健康检查**：http://localhost:8000/health

### 2. 配置 iOS App

1. 用 Xcode 创建新项目（iOS App，SwiftUI，Bundle ID 自定）
2. 将 `ios/StockAssistant/` 下所有 `.swift` 文件拖入项目（保持目录结构）
3. 运行 App → 进入"设置"→ 填入后端地址
   - 模拟器：`http://localhost:8000`
   - 真机（同WiFi）：`http://192.168.x.x:8000`（Mac的局域网IP）
4. 点击"测试连接"确认后端可达

### 获取Mac局域网IP

```bash
ipconfig getifaddr en0
```

## 功能说明

### 市场行情
- 实时指数（上证/深证/创业板/沪深300等）
- 市场概况（涨跌家数、涨跌停统计、成交额）
- 涨幅榜/跌幅榜/成交额榜

### 智能选股
- 选择策略 → 一键选股 → 查看满足条件股票
- 内置5个策略，包含砖型图+B1和严格B1公式的完整实现
- 结果显示：价格、涨跌幅、量比、换手率、行业、满足条件详情
- 5分钟结果缓存，避免重复查询

### 持仓管理
- 添加持仓（代码/名称/股数/成本价/建仓日期）
- 实时盈亏（总盈亏、今日盈亏、每只股票明细）
- 自动操作建议（含止盈止损警告）
- 滑动删除持仓

### 自选股
- 添加/移除自选股
- 实时行情 + 异动信号提示
- 在股票详情页点击⭐快捷添加

### 策略管理
- 查看/编辑/删除所有策略
- 可视化条件配置（12种预设技术指标条件）
- 支持粘贴通达信公式文本（存档展示）
- 每个策略配置止盈止损比例

## 数据源

- **实时行情**：东方财富公开API（无需申请）
- **K线数据**：东方财富历史数据（前复权）
- **本地存储**：`backend/data/` 目录下的 JSON 文件

## 注意事项

- 本工具仅供辅助参考分析，不构成任何投资建议
- 实际操作请在同花顺或其他券商App执行
- 砖型图+B1等策略需要约120根K线数据才能准确计算
- 选股在交易日运行效果最佳，数据有5分钟缓存

## GitHub 仓库重命名

如需将仓库名改为 `zhixingcelue-Claude`：
1. 打开 GitHub 仓库页面
2. Settings → General → Repository name
3. 修改为 `zhixingcelue-Claude` → Rename
