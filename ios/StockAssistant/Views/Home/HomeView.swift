import SwiftUI

struct HomeView: View {
    @StateObject private var vm = MarketViewModel()
    @State private var selectedTab = 0
    @State private var showSearch = false

    var body: some View {
        NavigationView {
            ScrollView {
                VStack(spacing: 16) {
                    // 连接状态
                    ConnectionStatusBar()

                    // 指数行情
                    IndicesSection(indices: vm.indices)

                    // 市场概况
                    if let overview = vm.overview {
                        MarketOverviewSection(overview: overview)
                    }

                    // 涨跌榜
                    RankingSection(
                        gainers: vm.topGainers,
                        losers: vm.topLosers
                    )
                }
                .padding(.horizontal)
                .padding(.bottom, 20)
            }
            .background(Color(.systemGroupedBackground))
            .navigationTitle("市场行情")
            .navigationBarTitleDisplayMode(.large)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button(action: { showSearch = true }) {
                        Image(systemName: "magnifyingglass")
                    }
                }
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button(action: { Task { await vm.load() } }) {
                        Image(systemName: "arrow.clockwise")
                    }
                }
            }
            .refreshable { await vm.load() }
            .task { await vm.load() }
            .sheet(isPresented: $showSearch) {
                StockSearchView()
            }
        }
    }
}

// MARK: - 连接状态
struct ConnectionStatusBar: View {
    @State private var isConnected = false
    @State private var checking = true

    var body: some View {
        HStack(spacing: 6) {
            Circle()
                .fill(checking ? Color.orange : (isConnected ? Color.stockGreen : Color.stockRed))
                .frame(width: 8, height: 8)
            Text(checking ? "连接中..." : (isConnected ? "后端已连接 · \(Config.baseURL)" : "未连接后端 · 请检查设置"))
                .font(.caption)
                .foregroundColor(.secondary)
            Spacer()
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(Color(.secondarySystemBackground))
        .cornerRadius(8)
        .task {
            checking = true
            isConnected = await APIService.shared.ping()
            checking = false
        }
    }
}

// MARK: - 指数行情
struct IndicesSection: View {
    let indices: [MarketIndex]

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("主要指数")
                .font(.headline)

            if indices.isEmpty {
                Text("加载中...")
                    .font(.caption)
                    .foregroundColor(.secondary)
            } else {
                LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 10) {
                    ForEach(indices.prefix(6)) { idx in
                        IndexCard(index: idx)
                    }
                }
            }
        }
    }
}

struct IndexCard: View {
    let index: MarketIndex

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(index.name)
                .font(.caption)
                .foregroundColor(.secondary)
            Text(index.priceText)
                .font(.system(size: 20, weight: .bold, design: .monospaced))
                .foregroundColor(changeColor(index.change_pct))
            HStack {
                Text(index.changeText)
                    .font(.caption)
                    .foregroundColor(changeColor(index.change_pct))
                Text(String(format: "%.2f", index.change_amount))
                    .font(.caption)
                    .foregroundColor(.secondary)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(12)
        .background(Color(.secondarySystemBackground))
        .cornerRadius(12)
    }
}

// MARK: - 市场概况
struct MarketOverviewSection: View {
    let overview: MarketOverview

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("市场概况")
                .font(.headline)

            HStack(spacing: 8) {
                StatCard(
                    title: "上涨",
                    value: "\(overview.up_count)",
                    valueColor: .stockRed
                )
                StatCard(
                    title: "下跌",
                    value: "\(overview.down_count)",
                    valueColor: .stockGreen
                )
                StatCard(
                    title: "涨停",
                    value: "\(overview.limit_up)",
                    valueColor: .stockRed
                )
                StatCard(
                    title: "跌停",
                    value: "\(overview.limit_down)",
                    valueColor: .stockGreen
                )
            }

            HStack(spacing: 8) {
                StatCard(
                    title: "平均涨跌",
                    value: formatChange(overview.avg_change_pct),
                    valueColor: changeColor(overview.avg_change_pct)
                )
                StatCard(
                    title: "全市成交额",
                    value: formatTurnover(overview.total_turnover)
                )
            }
        }
    }

    func formatTurnover(_ v: Double) -> String {
        let yi = v / 1e8
        if yi > 10000 { return String(format: "%.0f万亿", yi / 10000) }
        return String(format: "%.0f亿", yi)
    }
}

// MARK: - 涨跌榜
struct RankingSection: View {
    let gainers: [StockQuote]
    let losers: [StockQuote]
    @State private var tab = 0

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Picker("排行", selection: $tab) {
                Text("涨幅榜").tag(0)
                Text("跌幅榜").tag(1)
            }
            .pickerStyle(.segmented)

            let list = tab == 0 ? gainers : losers
            ForEach(list.prefix(10)) { stock in
                NavigationLink(destination: StockDetailView(code: stock.code, name: stock.name)) {
                    StockQuoteRow(
                        code: stock.code,
                        name: stock.name,
                        price: stock.price,
                        changePct: stock.change_pct,
                        volumeRatio: stock.volume_ratio,
                        industry: stock.industry
                    )
                }
                .buttonStyle(.plain)
                Divider()
            }
        }
        .padding(12)
        .background(Color(.secondarySystemBackground))
        .cornerRadius(12)
    }
}

// MARK: - 搜索股票
struct StockSearchView: View {
    @State private var query = ""
    @State private var results: [StockQuote] = []
    @State private var isSearching = false
    @Environment(\.dismiss) var dismiss

    var body: some View {
        NavigationView {
            VStack {
                if results.isEmpty && query.isEmpty {
                    EmptyStateView(
                        icon: "magnifyingglass",
                        title: "搜索股票",
                        subtitle: "输入股票代码或名称"
                    )
                } else if results.isEmpty && !isSearching {
                    EmptyStateView(
                        icon: "doc.text.magnifyingglass",
                        title: "没有结果",
                        subtitle: "尝试其他关键词"
                    )
                } else {
                    List(results) { stock in
                        NavigationLink(destination: StockDetailView(code: stock.code, name: stock.name)) {
                            StockQuoteRow(
                                code: stock.code,
                                name: stock.name,
                                price: stock.price,
                                changePct: stock.change_pct,
                                volumeRatio: stock.volume_ratio,
                                industry: stock.industry
                            )
                        }
                    }
                }
            }
            .navigationTitle("搜索股票")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("取消") { dismiss() }
                }
            }
            .searchable(text: $query, prompt: "股票代码或名称")
            .onChange(of: query) { newValue in
                guard newValue.count >= 1 else { results = []; return }
                Task {
                    isSearching = true
                    results = (try? await APIService.shared.searchStocks(query: newValue)) ?? []
                    isSearching = false
                }
            }
        }
    }
}
