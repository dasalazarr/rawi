import AppKit

/// A small borderless HUD near the bottom of the screen, in the spirit of Wispr
/// Flow: a pill that shows a live waveform while listening, a spinner while the
/// backend optimizes the prompt, and a brief checkmark/error before it hides.
/// Never takes focus or clicks, so it never interrupts whatever app you're
/// dictating into.
@MainActor
final class FloatingIndicator {
    private let panel: NSPanel
    private let waveform = WaveformView()
    private var hideWorkItem: DispatchWorkItem?

    private let width: CGFloat = 220
    private let height: CGFloat = 64

    init() {
        panel = NSPanel(
            contentRect: NSRect(x: 0, y: 0, width: width, height: height),
            styleMask: [.nonactivatingPanel, .borderless],
            backing: .buffered,
            defer: false
        )
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = true
        panel.level = .floating
        panel.ignoresMouseEvents = true
        panel.collectionBehavior = [.canJoinAllSpaces, .stationary, .ignoresCycle, .fullScreenAuxiliary]
        panel.hidesOnDeactivate = false

        let background = NSVisualEffectView(frame: NSRect(x: 0, y: 0, width: width, height: height))
        background.material = .hudWindow
        background.state = .active
        background.blendingMode = .behindWindow
        background.wantsLayer = true
        background.layer?.cornerRadius = height / 2
        background.layer?.masksToBounds = true

        waveform.frame = background.bounds
        waveform.autoresizingMask = [.width, .height]
        background.addSubview(waveform)
        panel.contentView = background

        reposition()
    }

    private func reposition() {
        guard let screen = NSScreen.main else { return }
        let f = screen.visibleFrame
        let x = f.midX - width / 2
        let y = f.minY + 90 // above the Dock, bottom-center — same spot Wispr Flow uses
        panel.setFrame(NSRect(x: x, y: y, width: width, height: height), display: false)
    }

    func setStatus(_ status: AgentStatus) {
        hideWorkItem?.cancel()
        reposition()

        switch status {
        case .idle:
            hide()
        case .listening:
            waveform.mode = .listening
            show()
        case .thinking:
            waveform.mode = .thinking
            show()
        case .done:
            waveform.mode = .done
            show()
            scheduleHide(after: 1.1)
        case .error:
            waveform.mode = .error
            show()
            scheduleHide(after: 2.2)
        }
    }

    /// Feed live mic amplitude (0...1) while listening so the bars react to your voice.
    func setLevel(_ level: Float) {
        waveform.pushLevel(level)
    }

    private func show() {
        guard !panel.isVisible else { return }
        panel.alphaValue = 0
        panel.orderFrontRegardless()
        NSAnimationContext.runAnimationGroup { ctx in
            ctx.duration = 0.15
            panel.animator().alphaValue = 1
        }
    }

    private func hide() {
        let work = DispatchWorkItem { [weak self] in
            guard let self else { return }
            NSAnimationContext.runAnimationGroup { ctx in
                ctx.duration = 0.2
                self.panel.animator().alphaValue = 0
            } completionHandler: { [weak self] in
                self?.panel.orderOut(nil)
            }
        }
        hideWorkItem = work
        DispatchQueue.main.async(execute: work)
    }

    private func scheduleHide(after seconds: TimeInterval) {
        let work = DispatchWorkItem { [weak self] in self?.hide() }
        hideWorkItem = work
        DispatchQueue.main.asyncAfter(deadline: .now() + seconds, execute: work)
    }
}

/// Draws the animated content: reactive bars while listening, a pulsing dot
/// while thinking, a checkmark or an exclamation mark otherwise.
private final class WaveformView: NSView {
    enum Mode { case listening, thinking, done, error }
    var mode: Mode = .listening { didSet { phase = 0 } }

    private var levels: [Float] = Array(repeating: 0.05, count: 24)
    private var phase: CGFloat = 0
    private var timer: Timer?

    override init(frame: NSRect) {
        super.init(frame: frame)
        wantsLayer = true
        timer = Timer.scheduledTimer(withTimeInterval: 1.0 / 30.0, repeats: true) { [weak self] _ in
            self?.tick()
        }
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    deinit { timer?.invalidate() }

    func pushLevel(_ level: Float) {
        levels.removeFirst()
        levels.append(level)
    }

    private func tick() {
        phase += 0.12
        if mode != .listening {
            // idle decay + gentle synthetic motion for the thinking spinner
            levels.removeFirst()
            levels.append(mode == .thinking ? Float(0.35 + 0.25 * sin(phase)) : 0.05)
        }
        needsDisplay = true
    }

    override func draw(_ dirtyRect: NSRect) {
        switch mode {
        case .listening, .thinking:
            drawBars()
        case .done:
            drawGlyph(symbol: "checkmark", color: .systemGreen)
        case .error:
            drawGlyph(symbol: "exclamationmark", color: .systemRed)
        }
    }

    private func drawBars() {
        let count = levels.count
        let spacing: CGFloat = 3
        let barWidth = (bounds.width - CGFloat(count - 1) * spacing - 32) / CGFloat(count)
        let midY = bounds.midY
        let maxHalf = bounds.height / 2 - 8

        NSColor.labelColor.withAlphaComponent(0.85).setFill()
        var x = bounds.minX + 16
        for level in levels {
            let half = max(2, CGFloat(level) * maxHalf)
            let rect = NSRect(x: x, y: midY - half, width: barWidth, height: half * 2)
            NSBezierPath(roundedRect: rect, xRadius: barWidth / 2, yRadius: barWidth / 2).fill()
            x += barWidth + spacing
        }
    }

    private func drawGlyph(symbol: String, color: NSColor) {
        guard let image = NSImage(systemSymbolName: symbol, accessibilityDescription: nil) else { return }
        let config = NSImage.SymbolConfiguration(pointSize: 22, weight: .semibold)
        let tinted = image.withSymbolConfiguration(config)?.tinted(with: color)
        let size = tinted?.size ?? .zero
        tinted?.draw(in: NSRect(x: bounds.midX - size.width / 2, y: bounds.midY - size.height / 2, width: size.width, height: size.height))
    }
}

private extension NSImage {
    func tinted(with color: NSColor) -> NSImage {
        let image = self.copy() as! NSImage
        image.lockFocus()
        color.set()
        NSRect(origin: .zero, size: image.size).fill(using: .sourceAtop)
        image.unlockFocus()
        return image
    }
}
