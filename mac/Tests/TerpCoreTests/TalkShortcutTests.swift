import Carbon.HIToolbox
import Testing
@testable import TerpCore

@Suite struct TalkShortcutTests {
    @Test func savedIndicesKeepTheirPhysicalKeys() {
        let keys = TalkShortcut.choices
        #expect(keys.map { $0.name } == ["⌃⌥L", "⌥Space", "⌃⌥Space", "⇧⌘J", "F6", "⇧⌘Space", "⌃⌥J"])
        #expect(keys.map { $0.code } == [kVK_ANSI_L, kVK_Space, kVK_Space, kVK_ANSI_J, kVK_F6, kVK_Space, kVK_ANSI_J])
        let both = controlKey | optionKey, shifted = shiftKey | cmdKey
        #expect(keys.map { $0.mods } == [both, optionKey, both, shifted, 0, shifted, both])
    }

    @Test func aCollisionAtLaunchLeavesTalkUnboundUntilRetry() {
        var tries = 0
        let binding = HotKeyBinding<Int> { _ in true }
        let failed = binding.select(3) { tries += 1; return nil }
        #expect(!failed && binding.active == nil && tries == 1)
        let retried = binding.select(3) { tries += 1; return 10 }
        #expect(retried && binding.active == 3 && tries == 2)
    }

    @Test func onlyAWorkingReplacementReleasesTheOriginal() {
        var events: [String] = []
        let binding = HotKeyBinding<Int> { events.append("release \($0)"); return true }
        binding.select(0) { events.append("take 10"); return 10 }
        let failed = binding.select(5) { events.append("busy"); return nil }
        #expect(!failed && binding.active == 0 && events == ["take 10", "busy"])
        let restored = binding.select(0) { events.append("duplicate"); return nil }
        #expect(restored && binding.active == 0)
        binding.select(5) { events.append("take 11"); return 11 }
        #expect(binding.active == 5 && events == ["take 10", "busy", "take 11", "release 10"])
    }

    @Test func failedReleaseRollsBackAndTeardownDropsTheSurvivor() {
        var released: [Int] = []
        var binding: HotKeyBinding<Int>? = HotKeyBinding { handle in
            released.append(handle)
            return released.count != 1
        }
        binding?.select(4) { 20 }
        let switched = binding?.select(6) { 21 }
        #expect(switched == false && binding?.active == 4 && released == [20, 21])
        binding = nil
        #expect(released == [20, 21, 20])
    }

    @Test func doctorNeverRecommendsAnUnavailableKeyForSpeechSetup() {
        var facts = Doctor.Facts()
        facts.shortcut = false
        facts.shortcutName = "F6"
        facts.model = false
        let checks = Doctor.checks(facts)
        #expect(checks.contains { $0.name == "Shortcut" && !$0.ok && $0.seen == "F6" })
        #expect(checks.contains { $0.name == "Speech recognition" && $0.fix.contains("Talk") && !$0.fix.contains("F6") })
    }
}
