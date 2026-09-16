// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "PromptVoiceAgent",
    platforms: [.macOS(.v13)],
    targets: [
        .executableTarget(
            name: "PromptVoiceAgent",
            path: "Sources/PromptVoiceAgent"
        )
    ]
)
