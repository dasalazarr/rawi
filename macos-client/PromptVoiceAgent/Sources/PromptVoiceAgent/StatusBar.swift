import AppKit

/// Menu bar presence: a mic glyph next to Wi-Fi/battery, a status line, and Quit.
/// Loosely modeled on Pyanov/frog's StatusBar.swift, without the pet-specific toggles.
@MainActor
final class StatusBar {
    private let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
    private let statusItem = NSMenuItem(title: "Idle", action: nil, keyEquivalent: "")
    private let menu = NSMenu()

    init() {
        item.button?.image = NSImage(systemSymbolName: "waveform.circle", accessibilityDescription: "RAWI")
        item.button?.image?.isTemplate = true
        item.button?.toolTip = "RAWI — hold fn to speak a prompt"

        statusItem.isEnabled = false
        menu.addItem(statusItem)
        menu.addItem(.separator())
        let quit = NSMenuItem(title: "Quit RAWI", action: #selector(quit), keyEquivalent: "q")
        quit.target = self
        menu.addItem(quit)
        item.menu = menu
    }

    func setStatus(_ status: AgentStatus) {
        statusItem.title = status.label
        item.button?.image = NSImage(systemSymbolName: status.symbol, accessibilityDescription: status.label)
        item.button?.image?.isTemplate = true
    }

    @objc private func quit() { NSApp.terminate(nil) }
}

enum AgentStatus {
    case idle, listening, thinking, done, error(String)

    var label: String {
        switch self {
        case .idle: return "Idle — hold fn to speak"
        case .listening: return "Listening…"
        case .thinking: return "Optimizing prompt…"
        case .done: return "Pasted ✓"
        case .error(let message): return "Error: \(message)"
        }
    }

    var symbol: String {
        switch self {
        case .idle: return "waveform.circle"
        case .listening: return "waveform.circle.fill"
        case .thinking: return "ellipsis.circle"
        case .done: return "checkmark.circle"
        case .error: return "exclamationmark.circle"
        }
    }
}
