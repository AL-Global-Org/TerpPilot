// swift-tools-version: 6.2
import PackageDescription

let package = Package(
    name: "TerpPilot",
    platforms: [.macOS(.v26)],
    products: [
        .executable(name: "TerpPilot", targets: ["TerpPilot"]),
        .executable(name: "terp-lab", targets: ["terp-lab"]),
    ],
    targets: [
        // The engine: words, reflexes, gate, planner, proof, hands and brains. No interface in here.
        .target(name: "TerpCore", swiftSettings: [.swiftLanguageMode(.v5)]),
        // The app: capsule, overlay, window, ears and voice.
        .executableTarget(name: "TerpPilot", dependencies: ["TerpCore"], swiftSettings: [.swiftLanguageMode(.v5)]),
        // Runs the real engine against a practice window of its own. Needs no permissions.
        .executableTarget(name: "terp-lab", dependencies: ["TerpCore"], swiftSettings: [.swiftLanguageMode(.v5)]),
        .testTarget(name: "TerpCoreTests", dependencies: ["TerpCore"], swiftSettings: [.swiftLanguageMode(.v5)]),
    ]
)
