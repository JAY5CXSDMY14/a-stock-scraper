import SwiftUI

struct WatchlistView: View {
    @StateObject private var vm = WatchlistViewModel()
    @State private var showAddSheet = false
    @State private var searchCode = ""

    var body: some View {
        NavigationView {
            Group {
                if vm.isLoading {
                    LoadingView()
                } else if vm.items.isEmpty {
                    EmptyStateView(
                        icon: "star",
                        title: "自选股为空",
                        subtitle: "点击右上角 + 添加自选股\n或在股票详情页点击⭐"
                    )
                } else {
                    WatchlistContent(items: vm.items, vm: vm)
                }
            }
            .background(Color(.systemGroupedBackground))
            .navigationTitle("自选股")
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
            .sheet(isPresented: $showAddSheet) {
                AddWatchlistSheet(vm: vm)
            }
        }
    }
}

// MARK: - 自选股列表
struct WatchlistContent: View {
    let items: [WatchItem]
    @ObservedObject var vm: WatchlistViewModel

    // 按建议分组
    var actionItems: [WatchItem] { items.filter { $0.suggestion.contains("建议") } }
    var watchItems: [WatchItem] { items.filter { !$0.suggestion.contains("建议") } }

    var body: some View {
        List {
            if !actionItems.isEmpty {
                Section("⚡ 有操作信号") {
                    ForEach(actionItems) { item in
                        WatchItemRow(item: item, vm: vm)
                    }
                }
            }

            Section("全部自选（共\(items.count)只）") {
                ForEach(items) { item in
                    WatchItemRow(item: item, vm: vm)
                }
            }
        }
        .listStyle(.insetGrouped)
    }
}

struct WatchItemRow: View {
    let item: WatchItem
    @ObservedObject var vm: WatchlistViewModel

    var body: some View {
        NavigationLink(destination: StockDetailView(code: item.code, name: item.name)) {
            VStack(alignment: .leading, spacing: 5) {
                HStack {
                    Text(item.name)
                        .font(.system(size: 16, weight: .semibold))
                    Text(item.code)
                        .font(.caption).foregroundColor(.secondary)
                    Spacer()
                    Text(String(format: "%.2f", item.price))
                        .font(.system(size: 16, weight: .bold, design: .monospaced))
                        .foregroundColor(changeColor(item.change_pct))
                    ChangeBadge(value: item.change_pct)
                }
                HStack(spacing: 6) {
                    if item.volume_ratio > 0 {
                        IndicatorTag(
                            label: "量比\(String(format: "%.1f", item.volume_ratio))",
                            color: item.volume_ratio > 2 ? .stockRed : .secondary
                        )
                    }
                    if !item.industry.isEmpty {
                        IndicatorTag(label: item.industry, color: .accentColor)
                    }
                    Spacer()
                    SuggestionBadge(text: item.suggestion)
                }
                if !item.notes.isEmpty {
                    Text(item.notes)
                        .font(.caption2).foregroundColor(.secondary).lineLimit(1)
                }
            }
            .padding(.vertical, 3)
        }
        .swipeActions(edge: .trailing) {
            Button(role: .destructive) {
                Task { await vm.removeStock(code: item.code) }
            } label: {
                Label("移除", systemImage: "star.slash")
            }
        }
    }
}

// MARK: - 添加自选股
struct AddWatchlistSheet: View {
    @ObservedObject var vm: WatchlistViewModel
    @Environment(\.dismiss) var dismiss

    @State private var query = ""
    @State private var results: [StockQuote] = []
    @State private var notes = ""

    var body: some View {
        NavigationView {
            VStack {
                if results.isEmpty {
                    EmptyStateView(
                        icon: "magnifyingglass",
                        title: "搜索股票",
                        subtitle: "输入股票代码或名称"
                    )
                } else {
                    List(results) { stock in
                        Button(action: {
                            Task {
                                await vm.addStock(code: stock.code, notes: notes)
                                dismiss()
                            }
                        }) {
                            HStack {
                                VStack(alignment: .leading) {
                                    Text(stock.name).fontWeight(.medium)
                                    Text(stock.code).font(.caption).foregroundColor(.secondary)
                                }
                                Spacer()
                                Text(String(format: "%.2f", stock.price))
                                    .foregroundColor(changeColor(stock.change_pct))
                                ChangeBadge(value: stock.change_pct)
                            }
                        }
                        .foregroundColor(.primary)
                    }
                }
            }
            .navigationTitle("添加自选股")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("取消") { dismiss() }
                }
            }
            .searchable(text: $query, prompt: "股票代码或名称")
            .onChange(of: query) { val in
                guard val.count >= 1 else { results = []; return }
                Task {
                    results = (try? await APIService.shared.searchStocks(query: val)) ?? []
                }
            }
        }
    }
}
