import SwiftUI

// MARK: - 颜色工具
extension Color {
    static let stockRed = Color(red: 0.92, green: 0.22, blue: 0.22)
    static let stockGreen = Color(red: 0.13, green: 0.72, blue: 0.39)
    static let cardBG = Color(.systemBackground)
}

func changeColor(_ value: Double) -> Color {
    value > 0 ? .stockRed : (value < 0 ? .stockGreen : .secondary)
}

// MARK: - 涨跌幅徽章
struct ChangeBadge: View {
    let value: Double
    var body: some View {
        Text(formatChange(value))
            .font(.system(size: 13, weight: .semibold, design: .monospaced))
            .foregroundColor(.white)
            .padding(.horizontal, 8)
            .padding(.vertical, 4)
            .background(changeColor(value))
            .cornerRadius(6)
    }
}

func formatChange(_ v: Double) -> String {
    let sign = v >= 0 ? "+" : ""
    return "\(sign)\(String(format: "%.2f", v))%"
}

// MARK: - 股票行情行（用于列表）
struct StockQuoteRow: View {
    let code: String
    let name: String
    let price: Double
    let changePct: Double
    let volumeRatio: Double
    let industry: String

    var body: some View {
        HStack(spacing: 12) {
            // 左：代码+名称
            VStack(alignment: .leading, spacing: 2) {
                Text(name)
                    .font(.system(size: 16, weight: .semibold))
                HStack(spacing: 4) {
                    Text(code)
                        .font(.caption)
                        .foregroundColor(.secondary)
                    if !industry.isEmpty {
                        Text(industry)
                            .font(.caption2)
                            .foregroundColor(.white)
                            .padding(.horizontal, 4)
                            .padding(.vertical, 1)
                            .background(Color.accentColor.opacity(0.7))
                            .cornerRadius(3)
                    }
                }
            }

            Spacer()

            // 右：价格+量比+涨跌
            VStack(alignment: .trailing, spacing: 4) {
                Text(String(format: "%.2f", price))
                    .font(.system(size: 17, weight: .bold, design: .monospaced))
                    .foregroundColor(changeColor(changePct))
                HStack(spacing: 6) {
                    if volumeRatio > 0 {
                        Text("量比 \(String(format: "%.1f", volumeRatio))")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                    ChangeBadge(value: changePct)
                }
            }
        }
        .padding(.vertical, 6)
    }
}

// MARK: - 指标标签
struct IndicatorTag: View {
    let label: String
    let color: Color

    var body: some View {
        Text(label)
            .font(.caption2)
            .foregroundColor(color)
            .padding(.horizontal, 6)
            .padding(.vertical, 2)
            .background(color.opacity(0.12))
            .cornerRadius(4)
            .overlay(
                RoundedRectangle(cornerRadius: 4)
                    .stroke(color.opacity(0.4), lineWidth: 0.5)
            )
    }
}

// MARK: - 建议徽章
struct SuggestionBadge: View {
    let text: String

    var badgeColor: Color {
        if text.contains("买入") || text.contains("关注买") { return .stockRed }
        if text.contains("卖出") || text.contains("止损") || text.contains("减仓") { return .stockGreen }
        if text.contains("止盈") { return .orange }
        return .secondary
    }

    var body: some View {
        Text(text)
            .font(.caption)
            .foregroundColor(badgeColor)
            .padding(.horizontal, 8)
            .padding(.vertical, 3)
            .background(badgeColor.opacity(0.1))
            .cornerRadius(6)
            .overlay(RoundedRectangle(cornerRadius: 6).stroke(badgeColor.opacity(0.4), lineWidth: 0.5))
    }
}

// MARK: - 加载状态
struct LoadingView: View {
    var body: some View {
        VStack(spacing: 12) {
            ProgressView()
            Text("加载中...")
                .foregroundColor(.secondary)
                .font(.caption)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

// MARK: - 空状态
struct EmptyStateView: View {
    let icon: String
    let title: String
    let subtitle: String

    var body: some View {
        VStack(spacing: 16) {
            Image(systemName: icon)
                .font(.system(size: 48))
                .foregroundColor(.secondary)
            Text(title)
                .font(.headline)
            Text(subtitle)
                .font(.caption)
                .foregroundColor(.secondary)
                .multilineTextAlignment(.center)
        }
        .padding()
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

// MARK: - 错误提示
struct ErrorBanner: View {
    let message: String

    var body: some View {
        HStack {
            Image(systemName: "exclamationmark.triangle.fill")
                .foregroundColor(.orange)
            Text(message)
                .font(.caption)
                .foregroundColor(.primary)
            Spacer()
        }
        .padding(12)
        .background(Color.orange.opacity(0.1))
        .cornerRadius(8)
        .padding(.horizontal)
    }
}

// MARK: - 数据统计卡片
struct StatCard: View {
    let title: String
    let value: String
    var valueColor: Color = .primary
    var subtitle: String = ""

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title)
                .font(.caption)
                .foregroundColor(.secondary)
            Text(value)
                .font(.system(size: 18, weight: .bold))
                .foregroundColor(valueColor)
            if !subtitle.isEmpty {
                Text(subtitle)
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(12)
        .background(Color(.secondarySystemBackground))
        .cornerRadius(10)
    }
}
