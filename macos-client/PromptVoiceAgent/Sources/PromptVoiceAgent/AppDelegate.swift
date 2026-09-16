import AppKit

/// Orchestrates the voice-only omnipresent flow: hold fn anywhere on the Mac,
/// speak, release -> PromptVoice's existing /process-audio + /improve-prompt
/// pipeline runs, and the optimized CO-STAR prompt is typed into whatever app
/// is focused. No screen-context reading and no persistent memory yet — that
/// is the deferred scope in the plan (AXUIElement Context Manager, Mind-style
/// history), tracked separately.
@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    private let hotkey = HotkeyMonitor()
    private let recorder = AudioRecorder()
    private let network = NetworkService()
    private let paster = Paster()
    private lazy var statusBar = StatusBar()
    private lazy var floatingIndicator = FloatingIndicator()

    private var listening = false
    private var levelTimer: Timer?

    private func setStatus(_ status: AgentStatus) {
        statusBar.setStatus(status)
        floatingIndicator.setStatus(status)
    }

    func applicationDidFinishLaunching(_ note: Notification) {
        _ = statusBar

        Permissions.requestMicrophone()
        Permissions.promptAccessibilityIfNeeded()
        if Permissions.fnKeyDoesSomethingElse {
            NSLog("PromptVoiceAgent: fn key is bound to something else in System Settings > Keyboard — set 'Press fn key to: Do Nothing' or the hotkey will also open emoji picker/dictation.")
        }

        hotkey.onPress = { [weak self] in self?.startListening() }
        hotkey.onRelease = { [weak self] in self?.stopListening() }
        hotkey.start()

        Task { [weak self] in
            guard let self else { return }
            let reachable = (try? await network.checkHealth()) ?? false
            if !reachable {
                self.setStatus(.error("backend unreachable"))
                NSLog("PromptVoiceAgent: backend at http://localhost:8000 is unreachable. Run `docker-compose up -d` in the project root.")
            }
        }
    }

    private func startListening() {
        guard !listening else { return }
        listening = true
        setStatus(.listening)
        recorder.startRecording()
        levelTimer = Timer.scheduledTimer(withTimeInterval: 1.0 / 30.0, repeats: true) { [weak self] _ in
            guard let self else { return }
            self.floatingIndicator.setLevel(self.recorder.level)
        }
    }

    private func stopListening() {
        guard listening else { return }
        listening = false
        levelTimer?.invalidate()
        levelTimer = nil

        guard let fileURL = recorder.stopRecording() else {
            setStatus(.idle)
            return
        }

        setStatus(.thinking)
        Task { [weak self] in
            guard let self else { return }
            defer { try? FileManager.default.removeItem(at: fileURL) }
            do {
                let transcript = try await self.network.uploadAudio(fileURL: fileURL)
                guard !transcript.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                    self.setStatus(.idle)
                    return
                }
                let improved = try await self.network.improvePrompt(transcript: transcript)
                self.paster.paste(improved)
                self.setStatus(.done)
                try? await Task.sleep(nanoseconds: 1_500_000_000)
                self.setStatus(.idle)
            } catch {
                NSLog("PromptVoiceAgent: pipeline failed: \(error)")
                self.setStatus(.error(error.localizedDescription))
                try? await Task.sleep(nanoseconds: 2_500_000_000)
                self.setStatus(.idle)
            }
        }
    }
}
