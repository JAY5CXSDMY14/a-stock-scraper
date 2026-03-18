import SwiftUI

struct ScreenerView: View {
    @StateObject private var vm = ScreenerViewModel()
    @State private var showStrategyPicker = false

    var body: some View {
        NavigationView {
            VStack(spacing: 0) {
                // 策略选择栏
                StrategyPickerBar(
                    strategies: vm.strategies,
                    selected: $vm.selectedStrategy,
                    onRun: { Task { await vm.runScreener() } }
                )
                .padding(.horizontal)
                .padding(.vertical, 8)
                .background(Color(.systemBackground))
                Divider()

                if vm.isLoading {
                    LoadingView()
                } else if let err = vm.errorMessage {
                    VStack {
                        ErrorBanner(message: err)
                        Spacer()
                    }
                    .padding(.top)
                } else if vm.results.isEmpty && vm.selectedStrategy != nil {
                    EmptyStateView(
                        icon: "text.magnifyingglass",
                        title: "暂无结果",
                        subtitle: "当前策略今日未选出满足条件的股票\n点击「立即选股」重新运行"
                    )
                } else if vm.selectedStrategy == nil {
                    EmptyStateView(
                        icon: "slider.horizontal.3",
                        title: "选择策略",
                        subtitle: "请先在上方选择一个选股策略"
                    )
                } else {
                    ScreenResultList(results: vm.results, lastUpdated: vm.lastUpdated)
                }
            }
            .background(Color(.systemGroupedBackground))
            .navigationTitle("智能选股")
            .navigationBarTitleDisplayMode(.large)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button(action: { Task { await vm.clearCacheAndRefresh() } }) {
                        Label("刷新", systemImage: "arrow.clockwise.circle")
                    }
                    .disabled(vm.isLoading)
                }
            }
            .task {
                await vm.loadStrategies()
                if vm.selectedStrategy != nil {
                    await vm.runScreener()
                }
            }
        }
    }
}

// MARK: - 策略选择栏
struct StrategyPickerBar: View {
    let strategies: [Strategy]
    @Binding var selected: Strategy?
    let onRun: () -> Void

    var body: some View {
        HStack(spacing: 10) {
            Menu {
                ForEach(strategies) { strategy in
                    Button(action: { selected = strategy }) {
                        Label(strategy.name, systemImage: selected?.id == strategy.id ? "checkmark" : "")
                    }
                }
            } label: {
                HStack(spacing: 4) {
                    Text(selected?.name ?? "选择策略")
                        .font(.subheadline)
                        .fontWeight(.medium)
                        .lineLimit(1)
                    Image(systemName: "chevron.down")
                        .font(.caption)
                }
                .padding(.horizontal, 12)
                .padding(.vertical, 8)
                .background(Color(.secondarySystemBackground))
                .cornerRadius(10)
            }

            Spacer()

            if let s = selected {
                Text(s.universeLabel)
                    .font(.caption)
                    .foregroundColor(.secondary)
                    .padding(.horizontal, 8)
                    .padding(.vertical, 4)
                    .background(Color(.tertiarySystemBackground))
                    .cornerRadius(6)
            }

            Button(action: onRun) {
                Label("立即选股", systemImage: "sparkle.magnifyingglass")
                    .font(.subheadline)
                    .fontWeight(.medium)
            }
            .buttonStyle(.borderedProminent)
            .controlSize(.small)
        }
    }
}

// MARK: - 选股结果列表
struct ScreenResultList: View {
    let results: [ScreenResult]
    let lastUpdated: Date?

    var body: some View {
        List {
            if let date = lastUpdated {
                Section {
                    HStack {
                        Image(systemName: "clock")
                            .foregroundColor(.secondary)
                            .font(.caption)
                        Text("更新于 \(timeString(date))，共 \(results.count) 只股票")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                }
                .listRowBackground(Color(.systemGroupedBackground))
            }

            Section("选股结果") {
                ForEach(results) { result in
                    NavigationLink(destination: StockDetailView(code: result.code, name: result.name)) {
                        ScreenResultRow(result: result)
                    }
                }
            }
        }
        .listStyle(.insetGrouped)
    }

    func timeString(_ date: Date) -> String {
        let f = DateFormatter()
        f.dateFormat = "HH:mm:ss"
        return f.string(from: date)
    }
}

struct ScreenResultRow: View {
    let result: ScreenResult

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            // 第一行：名称 + 价格 + 涨跌
            HStack {
                Text(result.name)
                    .font(.system(size: 16, weight: .semibold))
                Text(result.code)
                    .font(.caption)
                    .foregroundColor(.secondary)
                Spacer()
                Text(String(format: "%.2f", result.price))
                    .font(.system(size: 16, weight: .bold, design: .monospaced))
                    .foregroundColor(changeColor(result.change_pct))
                ChangeBadge(value: result.change_pct)
            }

            // 第二行：量比+换手率+行业+建议
            HStack(spacing: 6) {
                if result.volume_ratio > 0 {
                    IndicatorTag(label: "量比\(String(format: "%.1f", result.volume_ratio))",
                                 color: result.volume_ratio > 2 ? .stockRed : .secondary)
                }
                if result.turnover_rate > 0 {
                    IndicatorTag(label: "换手\(String(format: "%.1f", result.turnover_rate))%",
                                 color: .secondary)
                }
                if !result.industry.isEmpty {
                    IndicatorTag(label: result.industry, color: .accentColor)
                }
                Spacer()
                SuggestionBadge(text: result.suggestion)
            }

            // 第三行：匹配的条件和信号
            if !result.signals.isEmpty || !result.matched_conditions.isEmpty {
                ScrollView(.horizontal, showsIndicators: false) {
                    HStack(spacing: 4) {
                        ForEach(result.signals, id: \.self) { sig in
                            IndicatorTag(label: sig, color: .orange)
                        }
                        ForEach(result.matched_conditions, id: \.self) { cond in
                            IndicatorTag(label: "✓ \(cond)", color: .stockGreen)
                        }
                    }
                }
            }
        }
        .padding(.vertical, 4)
    }
}
