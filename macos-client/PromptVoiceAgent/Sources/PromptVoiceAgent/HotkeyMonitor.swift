import AppKit

/// Hold-to-talk on the Fn (Globe) key. Needs Accessibility trust for the global monitor.
/// macOS must have "Press fn key to: Do Nothing" set, or the Globe key also opens emoji/dictation.
///
/// Adapted from Pyanov/frog (MIT license): https://github.com/Pyanov/frog
final class HotkeyMonitor {
    var onPress: (() -> Void)?
    var onRelease: (() -> Void)?
    private var monitors: [Any] = []
    private var down = false
    private let fnKeyCode: UInt16 = 63

    func start() {
        let handler: (NSEvent) -> Void = { [weak self] e in self?.handle(e) }
        if let m = NSEvent.addGlobalMonitorForEvents(matching: .flagsChanged, handler: handler) { monitors.append(m) }
        if let m = NSEvent.addLocalMonitorForEvents(matching: .flagsChanged, handler: { e in handler(e); return e }) { monitors.append(m) }
    }

    private func handle(_ e: NSEvent) {
        guard e.keyCode == fnKeyCode else { return }
        let isDown = e.modifierFlags.contains(.function)
        if isDown && !down { down = true; onPress?() }
        else if !isDown && down { down = false; onRelease?() }
    }
}
