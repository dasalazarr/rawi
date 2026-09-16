import AVFoundation
import Foundation

/// Records the mic to a WAV file while the hotkey is held.
/// Adapted from macos-client/Oratorium/Services/AudioRecorder.swift, writing to a
/// temp file instead of Documents so no extra file-access permission is needed.
final class AudioRecorder {
    private var recorder: AVAudioRecorder?
    private(set) var recordingURL: URL?

    func startRecording() {
        let url = FileManager.default.temporaryDirectory
            .appendingPathComponent("promptvoice-\(UUID().uuidString)")
            .appendingPathExtension("wav")

        let settings: [String: Any] = [
            AVFormatIDKey: Int(kAudioFormatLinearPCM),
            AVSampleRateKey: 44_100,
            AVNumberOfChannelsKey: 1,
            AVLinearPCMBitDepthKey: 16,
            AVLinearPCMIsBigEndianKey: false,
            AVLinearPCMIsFloatKey: false
        ]

        do {
            let r = try AVAudioRecorder(url: url, settings: settings)
            r.isMeteringEnabled = true
            r.record()
            recorder = r
            recordingURL = url
        } catch {
            NSLog("PromptVoiceAgent: could not start recording: \(error)")
            recorder = nil
            recordingURL = nil
        }
    }

    /// Normalized 0...1 input level, for a live waveform indicator. Call while recording.
    var level: Float {
        guard let r = recorder else { return 0 }
        r.updateMeters()
        let db = r.averagePower(forChannel: 0) // ~ -60 (quiet) ... 0 (loud)
        let normalized = (db + 50) / 50
        return min(1, max(0, normalized))
    }

    /// Stops recording and returns the recorded file's URL, or nil if nothing usable was captured.
    @discardableResult
    func stopRecording() -> URL? {
        guard let r = recorder else { return nil }
        // currentTime resets once stopped, so read it before stop() while it's still valid.
        let duration = r.currentTime
        r.stop()
        let url = recordingURL
        recorder = nil
        recordingURL = nil
        // Shorter than ~0.3s is almost certainly an accidental tap, not real speech.
        guard duration > 0.3, let url, FileManager.default.fileExists(atPath: url.path) else { return nil }
        return url
    }
}
