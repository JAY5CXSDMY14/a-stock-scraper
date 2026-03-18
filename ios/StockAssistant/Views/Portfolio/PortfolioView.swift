import SwiftUI

struct PortfolioView: View {
    @StateObject private var vm = PortfolioViewModel()
    @State private var showAddSheet = false

    var body: some View {
        NavigationView {
            Group {
                if vm.isLoading {
                    LoadingView()
                } else if let summary = vm.summary {
                    PortfolioContent(summary: summary, vm: vm)
                } else {
                    EmptyStateView(
                        icon: "briefcase",
                        title: "暂无持仓",
                        subtitle: "点击右上角 + 添加持仓"
                    )
                }
            }
            .background(Color(.systemGroupedBackground))
            .navigationTitle("我的持仓")
            .navigationBarTitleDisplayMode(.large)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button(action: { showAddSheet = true }) {
                        Image(systemName: "plus")
                    }
                }
            }
            .refreshable { await vm.load() }
            .task { await vm.load() }
            .sheet(isPresented: $showAddSheet, onDismiss: { Task { await vm.load() } }) {
                AddPositionSheet(vm: vm)
            }
        }
    }
}

// MARK: - 持仓内容
struct PortfolioContent: View {
    let summary: PortfolioSummary
    @ObservedObject var vm: PortfolioViewModel

    var body: some View {
        List {
            // 汇总卡片
            Section {
                PortfolioSummaryCard(summary: summary)
                    .listRowInsets(EdgeInsets())
                    .listRowBackground(Color.clear)
            }

            // 持仓列表
            Section("持仓明细") {
                ForEach(summary.positions) { item in
                    NavigationLink(destination: StockDetailView(code: item.position.code, name: item.position.name)) {
                        PositionRow(item: item)
                    }
                    .swipeActions(edge: .trailing, allowsFullSwipe: false) {
                        Button(role: .destructive) {
                            Task { await vm.deletePosition(code: item.position.code) }
                        } label: {
                            Label("删除", systemImage: "trash")
                        }
                    }
                }
            }
        }
        .listStyle(.insetGrouped)
    }
}

// MARK: - 持仓汇总卡片
struct PortfolioSummaryCard: View {
    let summary: PortfolioSummary

    var body: some View {
        VStack(spacing: 12) {
            HStack {
                VStack(alignment: .leading, spacing: 4) {
                    Text("总市值")
                        .font(.caption).foregroundColor(.secondary)
                    Text(formatMoney(summary.total_value))
                        .font(.system(size: 28, weight: .bold))
                }
                Spacer()
                VStack(alignment: .trailing, spacing: 4) {
                    Text("总盈亏")
                        .font(.caption).foregroundColor(.secondary)
                    Text(formatProfit(summary.total_profit_amount))
                        .font(.title3).fontWeight(.bold)
                        .foregroundColor(changeColor(summary.total_profit_pct))
                    Text(formatChange(summary.total_profit_pct))
                        .font(.caption)
                        .foregroundColor(changeColor(summary.total_profit_pct))
                }
            }

            Divider()

            HStack(spacing: 16) {
                VStack(alignment: .leading) {
                    Text("今日盈亏")
                        .font(.caption2).foregroundColor(.secondary)
                    Text(formatProfit(summary.today_profit_amount))
                        .font(.subheadline).fontWeight(.semibold)
                        .foregroundColor(changeColor(summary.today_profit_pct))
                    Text(formatChange(summary.today_profit_pct))
                        .font(.caption2).foregroundColor(.secondary)
                }
                Spacer()
                VStack(alignment: .trailing) {
                    Text("持仓成本")
                        .font(.caption2).foregroundColor(.secondary)
                    Text(formatMoney(summary.total_cost))
                        .font(.subheadline).fontWeight(.semibold)
                    Text("\(summary.positions.count)只股票")
                        .font(.caption2).foregroundColor(.secondary)
                }
            }
        }
        .padding(16)
        .background(Color(.secondarySystemBackground))
        .cornerRadius(14)
        .padding(.horizontal)
        .padding(.vertical, 6)
    }

    func formatMoney(_ v: Double) -> String {
        if v > 1e8 { return String(format: "%.2f亿", v/1e8) }
        if v > 1e4 { return String(format: "%.2f万", v/1e4) }
        return String(format: "%.2f", v)
    }

    func formatProfit(_ v: Double) -> String {
        let sign = v >= 0 ? "+" : ""
        return "\(sign)\(String(format: "%.0f", v))元"
    }
}

// MARK: - 持仓行
struct PositionRow: View {
    let item: PositionWithProfit

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text(item.position.name)
                    .font(.system(size: 16, weight: .semibold))
                Text(item.position.code)
                    .font(.caption).foregroundColor(.secondary)
                Spacer()
                Text(String(format: "%.2f", item.current_price))
                    .font(.system(size: 16, weight: .bold, design: .monospaced))
                    .foregroundColor(changeColor(item.today_change_pct))
                ChangeBadge(value: item.today_change_pct)
            }

            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text("成本 \(String(format: "%.2f", item.position.cost_price))")
                        .font(.caption).foregroundColor(.secondary)
                    Text("\(item.position.shares)股 · 市值\(String(format: "%.0f", item.current_value))元")
                        .font(.caption).foregroundColor(.secondary)
                }
                Spacer()
                VStack(alignment: .trailing, spacing: 2) {
                    Text(item.profitText)
                        .font(.caption).fontWeight(.medium)
                        .foregroundColor(changeColor(item.profit_pct))
                    SuggestionBadge(text: item.suggestion)
                }
            }

            if let notes = item.position.notes, !notes.isEmpty {
                Text(notes)
                    .font(.caption2).foregroundColor(.secondary)
                    .lineLimit(1)
            }
        }
        .padding(.vertical, 4)
    }
}

// MARK: - 添加持仓
struct AddPositionSheet: View {
    @ObservedObject var vm: PortfolioViewModel
    @Environment(\.dismiss) var dismiss

    @State private var code = ""
    @State private var name = ""
    @State private var sharesText = ""
    @State private var costPriceText = ""
    @State private var notes = ""
    @State private var entryDate = Date()
    @State private var isSearching = false
    @State private var searchResults: [StockQuote] = []

    var isValid: Bool {
        !code.isEmpty && !sharesText.isEmpty && !costPriceText.isEmpty
    }

    var body: some View {
        NavigationView {
            Form {
                Section("股票信息") {
                    HStack {
                        TextField("股票代码（如 600519）", text: $code)
                            .keyboardType(.numberPad)
                            .onChange(of: code) { val in
                                if val.count >= 4 {
                                    Task {
                                        let results = (try? await APIService.shared.searchStocks(query: val)) ?? []
                                        searchResults = results
                                        if let match = results.first(where: { $0.code == val }) {
                                            name = match.name
                                        }
                                    }
                                }
                            }
                        if isSearching { ProgressView().scaleEffect(0.8) }
                    }

                    if !searchResults.isEmpty && name.isEmpty {
                        ForEach(searchResults.prefix(3)) { stock in
                            Button(action: {
                                code = stock.code
                                name = stock.name
                                searchResults = []
                            }) {
                                HStack {
                                    Text(stock.name)
                                    Text(stock.code).foregroundColor(.secondary).font(.caption)
                                    Spacer()
                                    Text(String(format: "%.2f", stock.price))
                                }
                            }
                        }
                    }

                    TextField("股票名称（自动填充）", text: $name)
                }

                Section("建仓信息") {
                    TextField("持股数量（股）", text: $sharesText)
                        .keyboardType(.numberPad)
                    TextField("成本价（元/股）", text: $costPriceText)
                        .keyboardType(.decimalPad)
                    DatePicker("建仓日期", selection: $entryDate, displayedComponents: .date)
                }

                Section("备注（可选）") {
                    TextField("策略备注或分析...", text: $notes, axis: .vertical)
                        .lineLimit(3)
                }
            }
            .navigationTitle("添加持仓")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("取消") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("保存") {
                        guard let shares = Int(sharesText),
                              let cost = Double(costPriceText) else { return }
                        let df = DateFormatter(); df.dateFormat = "yyyy-MM-dd"
                        Task {
                            await vm.addPosition(
                                code: code, name: name,
                                shares: shares, costPrice: cost,
                                entryDate: df.string(from: entryDate),
                                notes: notes
                            )
                            dismiss()
                        }
                    }
                    .disabled(!isValid)
                }
            }
        }
    }
}
