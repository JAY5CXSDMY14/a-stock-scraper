import SwiftUI

struct StockDetailView: View {
    let code: String
    let name: String

    @StateObject private var vm = StockDetailViewModel()
    @State private var klineTab = 0

    var body: some View {
        ScrollView {
            if vm.isLoading {
                LoadingView()
                    .frame(height: 300)
            } else if let detail = vm.detail {
                VStack(spacing: 16) {
                    // 价格头部
                    PriceHeader(quote: detail.quote)

                    // 交易建议
                    SuggestionCard(
                        suggestion: detail.suggestion,
                        detail: detail.suggestion_detail,
                        signals: detail.signals
                    )

                    // K线图（简化版：最近收盘价走势）
                    if !detail.klines.isEmpty {
                        KLineSection(bars: detail.klines)
                    }

                    // 技术指标
                    TechnicalIndicatorsSection(indicators: detail.indicators)

                    // 行情详情
                    QuoteDetailsSection(quote: detail.quote)
                }
                .padding(.horizontal)
                .padding(.bottom, 20)
            } else if let err = vm.errorMessage {
                ErrorBanner(message: err)
                    .padding(.top, 20)
            }
        }
        .background(Color(.systemGroupedBackground))
        .navigationTitle("\(name) (\(code))")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .navigationBarTrailing) {
                Button(action: { Task { await vm.toggleWatchlist() } }) {
                    Image(systemName: vm.isInWatchlist ? "star.fill" : "star")
                        .foregroundColor(vm.isInWatchlist ? .yellow : .primary)
                }
            }
        }
        .task { await vm.load(code: code) }
        .refreshable { await vm.load(code: code) }
    }
}

// MARK: - 价格头部
struct PriceHeader: View {
    let quote: StockQuote

    var body: some View {
        VStack(spacing: 8) {
            HStack(alignment: .bottom, spacing: 12) {
                Text(quote.priceText)
                    .font(.system(size: 36, weight: .bold, design: .monospaced))
                    .foregroundColor(changeColor(quote.change_pct))
                VStack(alignment: .leading, spacing: 2) {
                    ChangeBadge(value: quote.change_pct)
                    Text(String(format: "%+.2f", quote.change_amount))
                        .font(.caption)
                        .foregroundColor(.secondary)
                }
            }

            HStack(spacing: 20) {
                VStack {
                    Text("今开")
                        .font(.caption2).foregroundColor(.secondary)
                    Text(String(format: "%.2f", quote.open))
                        .font(.caption).fontWeight(.medium)
                }
                VStack {
                    Text("最高")
                        .font(.caption2).foregroundColor(.secondary)
                    Text(String(format: "%.2f", quote.high))
                        .font(.caption).fontWeight(.medium).foregroundColor(.stockRed)
                }
                VStack {
                    Text("最低")
                        .font(.caption2).foregroundColor(.secondary)
                    Text(String(format: "%.2f", quote.low))
                        .font(.caption).fontWeight(.medium).foregroundColor(.stockGreen)
                }
                VStack {
                    Text("昨收")
                        .font(.caption2).foregroundColor(.secondary)
                    Text(String(format: "%.2f", quote.prev_close))
                        .font(.caption).fontWeight(.medium)
                }
                VStack {
                    Text("量比")
                        .font(.caption2).foregroundColor(.secondary)
                    Text(String(format: "%.2f", quote.volume_ratio))
                        .font(.caption).fontWeight(.medium)
                }
            }
        }
        .frame(maxWidth: .infinity)
        .padding(16)
        .background(Color(.secondarySystemBackground))
        .cornerRadius(12)
    }
}

// MARK: - 建议卡片
struct SuggestionCard: View {
    let suggestion: String
    let detail: String
    let signals: [TradeSignal]

    var cardColor: Color {
        if suggestion.contains("买入") || suggestion.contains("关注") { return .stockRed }
        if suggestion.contains("卖出") || suggestion.contains("止损") { return .stockGreen }
        if suggestion.contains("止盈") { return .orange }
        return .secondary
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Image(systemName: suggestionIcon)
                    .foregroundColor(cardColor)
                Text(suggestion)
                    .font(.headline)
                    .foregroundColor(cardColor)
                Spacer()
            }

            Text(detail)
                .font(.caption)
                .foregroundColor(.secondary)

            if !signals.isEmpty {
                FlowLayout(spacing: 6) {
                    ForEach(signals) { signal in
                        IndicatorTag(
                            label: signal.reason,
                            color: signal.type == "buy" ? .stockRed : (signal.type == "sell" ? .stockGreen : .orange)
                        )
                    }
                }
            }
        }
        .padding(14)
        .background(cardColor.opacity(0.08))
        .cornerRadius(12)
        .overlay(
            RoundedRectangle(cornerRadius: 12)
                .stroke(cardColor.opacity(0.3), lineWidth: 1)
        )
    }

    var suggestionIcon: String {
        if suggestion.contains("买入") { return "arrow.up.circle.fill" }
        if suggestion.contains("卖出") || suggestion.contains("止损") { return "arrow.down.circle.fill" }
        if suggestion.contains("止盈") { return "dollarsign.circle.fill" }
        if suggestion.contains("关注") { return "eye.fill" }
        return "pause.circle.fill"
    }
}

// MARK: - 简单流式布局
struct FlowLayout: Layout {
    var spacing: CGFloat = 8

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let maxWidth = proposal.width ?? 0
        var x: CGFloat = 0, y: CGFloat = 0, rowH: CGFloat = 0
        for view in subviews {
            let size = view.sizeThatFits(.unspecified)
            if x + size.width > maxWidth && x > 0 {
                y += rowH + spacing; x = 0; rowH = 0
            }
            x += size.width + spacing
            rowH = max(rowH, size.height)
        }
        return CGSize(width: maxWidth, height: y + rowH)
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        var x = bounds.minX, y = bounds.minY, rowH: CGFloat = 0
        for view in subviews {
            let size = view.sizeThatFits(.unspecified)
            if x + size.width > bounds.maxX && x > bounds.minX {
                y += rowH + spacing; x = bounds.minX; rowH = 0
            }
            view.place(at: CGPoint(x: x, y: y), proposal: .unspecified)
            x += size.width + spacing
            rowH = max(rowH, size.height)
        }
    }
}

// MARK: - K线走势
struct KLineSection: View {
    let bars: [KLineBar]

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("价格走势（近\(bars.count)日）")
                .font(.headline)
            MiniLineChart(bars: bars)
                .frame(height: 120)
        }
        .padding(14)
        .background(Color(.secondarySystemBackground))
        .cornerRadius(12)
    }
}

struct MiniLineChart: View {
    let bars: [KLineBar]

    var prices: [Double] { bars.map { $0.close } }
    var minPrice: Double { prices.min() ?? 0 }
    var maxPrice: Double { prices.max() ?? 1 }
    var priceRange: Double { max(maxPrice - minPrice, 0.01) }
    var lastBar: KLineBar? { bars.last }
    var isUp: Bool { (lastBar?.change_pct ?? 0) >= 0 }

    var body: some View {
        GeometryReader { geo in
            let w = geo.size.width
            let h = geo.size.height
            let count = prices.count
            if count < 2 { Color.clear }
            else {
                ZStack(alignment: .bottomLeading) {
                    // 填充
                    Path { path in
                        path.move(to: CGPoint(x: 0, y: h))
                        for (i, p) in prices.enumerated() {
                            let x = CGFloat(i) / CGFloat(count - 1) * w
                            let y = h - CGFloat((p - minPrice) / priceRange) * h
                            path.addLine(to: CGPoint(x: x, y: y))
                        }
                        path.addLine(to: CGPoint(x: w, y: h))
                        path.closeSubpath()
                    }
                    .fill(
                        LinearGradient(
                            colors: [isUp ? Color.stockRed.opacity(0.3) : Color.stockGreen.opacity(0.3), .clear],
                            startPoint: .top, endPoint: .bottom
                        )
                    )

                    // 线条
                    Path { path in
                        for (i, p) in prices.enumerated() {
                            let x = CGFloat(i) / CGFloat(count - 1) * w
                            let y = h - CGFloat((p - minPrice) / priceRange) * h
                            if i == 0 { path.move(to: CGPoint(x: x, y: y)) }
                            else { path.addLine(to: CGPoint(x: x, y: y)) }
                        }
                    }
                    .stroke(isUp ? Color.stockRed : Color.stockGreen, lineWidth: 1.5)
                }
            }
        }
    }
}

// MARK: - 技术指标
struct TechnicalIndicatorsSection: View {
    let indicators: TechnicalIndicators

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("技术指标")
                .font(.headline)

            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 10) {
                if let ma5 = indicators.ma5 {
                    IndicatorCell(name: "MA5", value: String(format: "%.2f", ma5))
                }
                if let ma10 = indicators.ma10 {
                    IndicatorCell(name: "MA10", value: String(format: "%.2f", ma10))
                }
                if let ma20 = indicators.ma20 {
                    IndicatorCell(name: "MA20", value: String(format: "%.2f", ma20))
                }
                if let ma60 = indicators.ma60 {
                    IndicatorCell(name: "MA60", value: String(format: "%.2f", ma60))
                }
                if let rsi = indicators.rsi6 {
                    let color: Color = rsi > 70 ? .stockRed : (rsi < 30 ? .stockGreen : .primary)
                    IndicatorCell(name: "RSI(6)", value: String(format: "%.1f", rsi), valueColor: color)
                }
                if let rsi = indicators.rsi12 {
                    let color: Color = rsi > 70 ? .stockRed : (rsi < 30 ? .stockGreen : .primary)
                    IndicatorCell(name: "RSI(12)", value: String(format: "%.1f", rsi), valueColor: color)
                }
                if let dif = indicators.macd_dif, let dea = indicators.macd_dea {
                    IndicatorCell(name: "MACD DIF", value: String(format: "%.3f", dif), valueColor: dif > dea ? .stockRed : .stockGreen)
                    IndicatorCell(name: "MACD DEA", value: String(format: "%.3f", dea))
                }
                if let k = indicators.kdj_k, let d = indicators.kdj_d, let j = indicators.kdj_j {
                    IndicatorCell(name: "KDJ K", value: String(format: "%.1f", k))
                    IndicatorCell(name: "KDJ D", value: String(format: "%.1f", d))
                    IndicatorCell(name: "KDJ J", value: String(format: "%.1f", j), valueColor: j > 80 ? .stockRed : (j < 20 ? .stockGreen : .primary))
                }
                if let upper = indicators.boll_upper, let lower = indicators.boll_lower {
                    IndicatorCell(name: "布林上轨", value: String(format: "%.2f", upper), valueColor: .stockRed)
                    IndicatorCell(name: "布林下轨", value: String(format: "%.2f", lower), valueColor: .stockGreen)
                }
            }
        }
        .padding(14)
        .background(Color(.secondarySystemBackground))
        .cornerRadius(12)
    }
}

struct IndicatorCell: View {
    let name: String
    let value: String
    var valueColor: Color = .primary

    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(name)
                .font(.caption2)
                .foregroundColor(.secondary)
            Text(value)
                .font(.system(size: 14, weight: .semibold, design: .monospaced))
                .foregroundColor(valueColor)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(8)
        .background(Color(.tertiarySystemBackground))
        .cornerRadius(8)
    }
}

// MARK: - 行情详情
struct QuoteDetailsSection: View {
    let quote: StockQuote

    var rows: [(String, String, Color)] {
        [
            ("换手率", String(format: "%.2f%%", quote.turnover_rate), .primary),
            ("振幅", String(format: "%.2f%%", quote.amplitude), .primary),
            ("成交量", formatVolume(quote.volume), .primary),
            ("成交额", formatMoney(quote.turnover), .primary),
            ("总市值", quote.marketCapText, .primary),
            ("市净率", String(format: "%.2f", quote.pb_ratio), .primary),
            ("所属行业", quote.industry.isEmpty ? "-" : quote.industry, .accentColor),
            ("交易所", quote.exchange.uppercased(), .secondary),
        ]
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("行情详情")
                .font(.headline)

            ForEach(rows, id: \.0) { row in
                HStack {
                    Text(row.0)
                        .font(.subheadline)
                        .foregroundColor(.secondary)
                    Spacer()
                    Text(row.1)
                        .font(.subheadline)
                        .foregroundColor(row.2)
                }
                Divider()
            }
        }
        .padding(14)
        .background(Color(.secondarySystemBackground))
        .cornerRadius(12)
    }

    func formatVolume(_ v: Double) -> String {
        if v > 10000 { return String(format: "%.0f万手", v / 10000) }
        return String(format: "%.0f手", v)
    }

    func formatMoney(_ v: Double) -> String {
        let yi = v / 1e8
        if yi > 1 { return String(format: "%.2f亿", yi) }
        return String(format: "%.0f万", v / 1e4)
    }
}
