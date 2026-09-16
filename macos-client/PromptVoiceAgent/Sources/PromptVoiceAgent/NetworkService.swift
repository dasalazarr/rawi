import Foundation

/// Talks to the PromptVoice backend (backend/main.py). Trimmed from
/// macos-client/Oratorium/Services/NetworkService.swift to the two calls this
/// agent chains: audio -> transcript -> improved prompt.
final class NetworkService {
    private let baseURL = "http://localhost:8000"

    func checkHealth() async throws -> Bool {
        guard let url = URL(string: "\(baseURL)/health") else { return false }
        let (_, response) = try await URLSession.shared.data(from: url)
        guard let http = response as? HTTPURLResponse else { return false }
        return http.statusCode == 200
    }

    func uploadAudio(fileURL: URL) async throws -> String {
        guard let url = URL(string: "\(baseURL)/process-audio") else {
            throw URLError(.badURL)
        }

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        let boundary = UUID().uuidString
        request.setValue("multipart/form-data; boundary=\(boundary)", forHTTPHeaderField: "Content-Type")
        request.httpBody = try multipartBody(fileURL: fileURL, boundary: boundary)

        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse, http.statusCode == 200 else {
            throw URLError(.badServerResponse)
        }

        struct UploadResponse: Decodable {
            let transcription: String?
            let error: String?
        }
        let decoded = try JSONDecoder().decode(UploadResponse.self, from: data)
        if let error = decoded.error {
            throw NSError(domain: "PromptVoiceAgent", code: 500, userInfo: [NSLocalizedDescriptionKey: error])
        }
        return decoded.transcription ?? ""
    }

    func improvePrompt(transcript: String) async throws -> String {
        guard let url = URL(string: "\(baseURL)/improve-prompt") else {
            throw URLError(.badURL)
        }

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONSerialization.data(withJSONObject: ["transcript": transcript])

        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else {
            throw URLError(.badServerResponse)
        }
        if http.statusCode != 200 {
            if let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
               let detail = json["detail"] as? String {
                throw NSError(domain: "PromptVoiceAgent", code: http.statusCode, userInfo: [NSLocalizedDescriptionKey: detail])
            }
            throw URLError(.badServerResponse)
        }

        struct ImproveResponse: Decodable {
            let improved_prompt: String?
            let error: String?
        }
        let decoded = try JSONDecoder().decode(ImproveResponse.self, from: data)
        if let error = decoded.error {
            throw NSError(domain: "PromptVoiceAgent", code: 500, userInfo: [NSLocalizedDescriptionKey: error])
        }
        return decoded.improved_prompt ?? ""
    }

    private func multipartBody(fileURL: URL, boundary: String) throws -> Data {
        var body = Data()
        let fileData = try Data(contentsOf: fileURL)
        body.append("--\(boundary)\r\n".data(using: .utf8)!)
        body.append("Content-Disposition: form-data; name=\"file\"; filename=\"\(fileURL.lastPathComponent)\"\r\n".data(using: .utf8)!)
        body.append("Content-Type: audio/wav\r\n\r\n".data(using: .utf8)!)
        body.append(fileData)
        body.append("\r\n--\(boundary)--\r\n".data(using: .utf8)!)
        return body
    }
}
