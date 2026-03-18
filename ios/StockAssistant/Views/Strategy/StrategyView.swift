import SwiftUI

struct StrategyView: View {
    @StateObject private var vm = StrategyViewModel()
    @State private var showNewStrategy = false
    @State private var editingStrategy: Strategy?

    var body: some View {
        NavigationView {
            Group {
                if vm.isLoading {
                    LoadingView()
                } else if vm.strategies.isEmpty {
                    EmptyStateView(
                        icon: "slider.horizontal.3",
                        title: "暂无策略",
                        subtitle: "点击右上角 + 创建选股策略"
                    )
                } else {
                    StrategyList(strategies: vm.strategies, vm: vm, onEdit: { editingStrategy = $0 })
                }
            }
            .background(Color(.systemGroupedBackground))
            .navigationTitle("选股策略")
            .navigationBarTitleDisplayMode(.large)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button(action: { showNewStrategy = true }) {
                        Image(systemName: "plus")
                    }
                }
            }
            .task { await vm.load() }
            .sheet(isPresented: $showNewStrategy, onDismiss: { Task { await vm.load() } }) {
                StrategyEditView(vm: vm, strategy: nil)
            }
            .sheet(item: $editingStrategy, onDismiss: { Task { await vm.load() } }) { s in
                StrategyEditView(vm: vm, strategy: s)
            }
        }
    }
}

// MARK: - 策略列表
struct StrategyList: View {
    let strategies: [Strategy]
    @ObservedObject var vm: StrategyViewModel
    let onEdit: (Strategy) -> Void

    var body: some View {
        List {
            ForEach(strategies) { strategy in
                StrategyCard(strategy: strategy, onEdit: { onEdit(strategy) })
                    .swipeActions(edge: .trailing) {
                        Button(role: .destructive) {
                            Task { await vm.delete(id: strategy.id) }
                        } label: { Label("删除", systemImage: "trash") }
                    }
                    .swipeActions(edge: .leading) {
                        Button { onEdit(strategy) } label: {
                            Label("编辑", systemImage: "pencil")
                        }
                        .tint(.orange)
                    }
            }
        }
        .listStyle(.insetGrouped)
    }
}

struct StrategyCard: View {
    let strategy: Strategy
    let onEdit: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text(strategy.name)
                        .font(.headline)
                    Text(strategy.description.isEmpty ? "无描述" : strategy.description)
                        .font(.caption)
                        .foregroundColor(.secondary)
                        .lineLimit(2)
                }
                Spacer()
                Button(action: onEdit) {
                    Image(systemName: "pencil.circle")
                        .foregroundColor(.accentColor)
                }
            }

            HStack(spacing: 6) {
                IndicatorTag(label: strategy.universeLabel, color: .accentColor)
                IndicatorTag(label: "\(strategy.conditions.count)个条件", color: .secondary)
                IndicatorTag(label: "止损\(String(format: "%.0f", strategy.stop_loss_pct))%", color: .stockGreen)
                IndicatorTag(label: "止盈\(String(format: "%.0f", strategy.take_profit_pct))%", color: .stockRed)
            }

            if !strategy.conditions.isEmpty {
                VStack(alignment: .leading, spacing: 3) {
                    ForEach(strategy.conditions.prefix(3)) { cond in
                        HStack(spacing: 4) {
                            Image(systemName: "checkmark.circle.fill")
                                .foregroundColor(.stockGreen)
                                .font(.caption2)
                            Text(cond.description.isEmpty ? cond.condition_type : cond.description)
                                .font(.caption)
                                .foregroundColor(.secondary)
                        }
                    }
                    if strategy.conditions.count > 3 {
                        Text("...还有 \(strategy.conditions.count - 3) 个条件")
                            .font(.caption2).foregroundColor(.secondary)
                    }
                }
            }

            // TDX公式预览
            if !strategy.tdx_code.isEmpty {
                Text("TDX公式")
                    .font(.caption2)
                    .foregroundColor(.secondary)
                Text(strategy.tdx_code.prefix(120) + (strategy.tdx_code.count > 120 ? "..." : ""))
                    .font(.system(size: 10, design: .monospaced))
                    .foregroundColor(.secondary)
                    .padding(6)
                    .background(Color(.tertiarySystemBackground))
                    .cornerRadius(6)
                    .lineLimit(4)
            }
        }
        .padding(.vertical, 4)
    }
}

// MARK: - 策略编辑
struct StrategyEditView: View {
    @ObservedObject var vm: StrategyViewModel
    var strategy: Strategy?
    @Environment(\.dismiss) var dismiss

    @State private var name = ""
    @State private var description = ""
    @State private var tdxCode = ""
    @State private var universe = "all"
    @State private var stopLoss = "8.0"
    @State private var takeProfit = "20.0"
    @State private var conditions: [StrategyCondition] = []
    @State private var showAddCondition = false

    let universeOptions = [("all", "全A股"), ("hs300", "沪深300"), ("zz500", "中证500"), ("gem", "创业板")]

    var body: some View {
        NavigationView {
            Form {
                Section("基本信息") {
                    TextField("策略名称", text: $name)
                    TextField("策略描述（可选）", text: $description, axis: .vertical)
                        .lineLimit(2)
                    Picker("股票范围", selection: $universe) {
                        ForEach(universeOptions, id: \.0) { opt in
                            Text(opt.1).tag(opt.0)
                        }
                    }
                }

                Section("风控设置") {
                    HStack {
                        Text("止损比例")
                        Spacer()
                        TextField("8.0", text: $stopLoss)
                            .keyboardType(.decimalPad)
                            .multilineTextAlignment(.trailing)
                            .frame(width: 60)
                        Text("%")
                    }
                    HStack {
                        Text("止盈比例")
                        Spacer()
                        TextField("20.0", text: $takeProfit)
                            .keyboardType(.decimalPad)
                            .multilineTextAlignment(.trailing)
                            .frame(width: 60)
                        Text("%")
                    }
                }

                Section("选股条件") {
                    ForEach(conditions) { cond in
                        HStack {
                            Image(systemName: "checkmark.circle.fill")
                                .foregroundColor(.stockGreen)
                            Text(cond.description.isEmpty ? cond.condition_type : cond.description)
                                .font(.subheadline)
                        }
                    }
                    .onDelete { idx in conditions.remove(atOffsets: idx) }

                    Button(action: { showAddCondition = true }) {
                        Label("添加条件", systemImage: "plus.circle")
                    }
                }

                Section("通达信公式（参考）") {
                    TextEditor(text: $tdxCode)
                        .font(.system(size: 12, design: .monospaced))
                        .frame(minHeight: 120)
                }
            }
            .navigationTitle(strategy == nil ? "新建策略" : "编辑策略")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("取消") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("保存") { save() }
                        .disabled(name.isEmpty)
                }
            }
            .onAppear { loadFromStrategy() }
            .sheet(isPresented: $showAddCondition) {
                ConditionPickerView { cond in conditions.append(cond) }
            }
        }
    }

    func loadFromStrategy() {
        guard let s = strategy else { return }
        name = s.name
        description = s.description
        tdxCode = s.tdx_code
        universe = s.universe
        stopLoss = String(s.stop_loss_pct)
        takeProfit = String(s.take_profit_pct)
        conditions = s.conditions
    }

    func save() {
        let newId = String(UUID().uuidString.prefix(8).lowercased())
        var s = strategy ?? Strategy(id: newId)
        s.name = name
        s.description = description
        s.tdx_code = tdxCode
        s.universe = universe
        s.stop_loss_pct = Double(stopLoss) ?? 8.0
        s.take_profit_pct = Double(takeProfit) ?? 20.0
        s.conditions = conditions
        Task {
            await vm.saveStrategy(s)
            dismiss()
        }
    }
}

// MARK: - 条件选择器
struct ConditionPickerView: View {
    let onAdd: (StrategyCondition) -> Void
    @Environment(\.dismiss) var dismiss

    @State private var selectedPreset: ConditionPreset?
    @State private var customValue = ""
    @State private var customPeriod = ""

    var body: some View {
        NavigationView {
            List {
                ForEach(ConditionPreset.presets) { preset in
                    Button(action: {
                        var cond = StrategyCondition(
                            condition_type: preset.type,
                            operator_: preset.defaultOperator,
                            value: preset.defaultValue,
                            period: preset.defaultPeriod
                        )
                        cond.description = preset.description
                        onAdd(cond)
                        dismiss()
                    }) {
                        HStack {
                            VStack(alignment: .leading, spacing: 2) {
                                Text(preset.name).fontWeight(.medium)
                                Text(preset.description)
                                    .font(.caption).foregroundColor(.secondary)
                            }
                            Spacer()
                            Image(systemName: "plus.circle")
                                .foregroundColor(.accentColor)
                        }
                    }
                    .foregroundColor(.primary)
                }
            }
            .navigationTitle("选择条件")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("取消") { dismiss() }
                }
            }
        }
    }
}

// MARK: - Strategy 临时扩展
extension Strategy {
    init(id: String) {
        self.id = id
        self.name = ""
    }
}
