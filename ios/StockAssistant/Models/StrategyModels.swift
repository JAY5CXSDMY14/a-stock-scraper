import Foundation

// MARK: - 策略条件
struct StrategyCondition: Codable, Identifiable {
    var id = UUID()
    var condition_type: String
    var operator_: String       // ">" "<" ">=" "<=" "==" "range" "cross_up" "cross_down" "in"
    var value: Double = 0
    var value2: Double = 0
    var period: Int = 14
    var period2: Int = 26
    var string_value: String = ""
    var description: String = ""

    enum CodingKeys: String, CodingKey {
        case condition_type
        case operator_ = "operator"
        case value, value2, period, period2, string_value, description
    }

    // 条件类型的中文说明
    static let typeLabels: [String: String] = [
        "price_change_pct": "涨跌幅%",
        "volume_ratio": "量比",
        "turnover_rate": "换手率%",
        "rsi": "RSI指标",
        "macd_cross": "MACD金叉/死叉",
        "ma_cross": "均线交叉",
        "price_vs_ma": "价格与均线",
        "price_breakout": "突破N日高点",
        "price_breakdown": "跌破N日低点",
        "pb_ratio": "市净率P/B",
        "market_cap": "流通市值(亿)",
        "industry": "所属行业",
    ]
}

// MARK: - 策略
struct Strategy: Codable, Identifiable {
    var id: String
    var name: String
    var description: String = ""
    var tdx_code: String = ""
    var conditions: [StrategyCondition] = []
    var universe: String = "all"
    var custom_stocks: [String] = []
    var stop_loss_pct: Double = 8.0
    var take_profit_pct: Double = 20.0
    var is_active: Bool = true
    var created_at: String = ""
    var updated_at: String = ""

    var universeLabel: String {
        switch universe {
        case "all": return "全A股"
        case "hs300": return "沪深300"
        case "zz500": return "中证500"
        case "gem": return "创业板"
        case "custom": return "自选股票"
        default: return universe
        }
    }
}

// MARK: - 选股条件预设
struct ConditionPreset: Identifiable {
    let id = UUID()
    let name: String
    let type: String
    let defaultOperator: String
    let defaultValue: Double
    let defaultPeriod: Int
    let description: String

    static let presets: [ConditionPreset] = [
        ConditionPreset(name: "涨幅筛选", type: "price_change_pct", defaultOperator: ">", defaultValue: 2.0, defaultPeriod: 0, description: "今日涨幅 > 2%"),
        ConditionPreset(name: "量比筛选", type: "volume_ratio", defaultOperator: ">", defaultValue: 1.5, defaultPeriod: 0, description: "量比 > 1.5"),
        ConditionPreset(name: "换手率", type: "turnover_rate", defaultOperator: ">", defaultValue: 3.0, defaultPeriod: 0, description: "换手率 > 3%"),
        ConditionPreset(name: "RSI超卖", type: "rsi", defaultOperator: "<", defaultValue: 30.0, defaultPeriod: 14, description: "RSI(14) < 30"),
        ConditionPreset(name: "RSI超买", type: "rsi", defaultOperator: ">", defaultValue: 70.0, defaultPeriod: 14, description: "RSI(14) > 70"),
        ConditionPreset(name: "MACD金叉", type: "macd_cross", defaultOperator: "cross_up", defaultValue: 0, defaultPeriod: 12, description: "MACD近期金叉"),
        ConditionPreset(name: "MACD死叉", type: "macd_cross", defaultOperator: "cross_down", defaultValue: 0, defaultPeriod: 12, description: "MACD近期死叉"),
        ConditionPreset(name: "价格>MA20", type: "price_vs_ma", defaultOperator: ">", defaultValue: 0, defaultPeriod: 20, description: "收盘价在20日均线上方"),
        ConditionPreset(name: "价格<MA20", type: "price_vs_ma", defaultOperator: "<", defaultValue: 0, defaultPeriod: 20, description: "收盘价在20日均线下方"),
        ConditionPreset(name: "突破20日高点", type: "price_breakout", defaultOperator: ">", defaultValue: 0, defaultPeriod: 20, description: "收盘价突破近20日高点"),
        ConditionPreset(name: "市净率偏低", type: "pb_ratio", defaultOperator: "<", defaultValue: 2.0, defaultPeriod: 0, description: "市净率 < 2"),
        ConditionPreset(name: "小市值", type: "market_cap", defaultOperator: "<", defaultValue: 100.0, defaultPeriod: 0, description: "流通市值 < 100亿"),
    ]
}
