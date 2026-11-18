// macOS helper for normal keyboard input to one explicitly selected PCSX2 PID.
// Usage: swift tools/pcsx2_input.swift PID [--hold-ms DURATION] KEYCODE ...
// Default bindings: Start=36, Cross/cancel=40, Circle/confirm=37, Down=125,
// Pause=49, save state F1=122, screenshot F8=100.
import CoreGraphics
import AppKit
import Carbon
import Foundation

guard CommandLine.arguments.count >= 3, let pid = Int32(CommandLine.arguments[1]) else {
    fputs("Usage: swift pcsx2_input.swift PID [--hold-ms DURATION] KEYCODE ...\n", stderr)
    exit(1)
}
var arguments = Array(CommandLine.arguments.dropFirst(2))
var holdMilliseconds: Int? = nil
if arguments.first == "--hold-ms" {
    guard arguments.count >= 3, let duration = Int(arguments[1]), (1...30000).contains(duration) else {
        fputs("Hold duration must be 1...30000 milliseconds\n", stderr)
        exit(1)
    }
    holdMilliseconds = duration
    arguments.removeFirst(2)
}
let keycodes = arguments.compactMap(UInt16.init)
guard !keycodes.isEmpty, keycodes.count == arguments.count else {
    fputs("Keycodes must be unsigned integers\n", stderr)
    exit(1)
}
let windows = CGWindowListCopyWindowInfo(.optionAll, kCGNullWindowID) as? [[String: Any]] ?? []
guard windows.contains(where: {
    ($0[kCGWindowOwnerPID as String] as? Int32) == pid &&
    ($0[kCGWindowOwnerName as String] as? String ?? "").lowercased().contains("pcsx2")
}) else {
    fputs("Selected PID has no PCSX2 window\n", stderr)
    exit(1)
}
let source = CGEventSource(stateID: .hidSystemState)
// Qt derives letter bindings from event text. Keep the configured Latin
// bindings usable when macOS currently has the Korean input source selected.
let latinKeys: [UInt16: UniChar] = [
    0: 97, 1: 115, 2: 100, 3: 102, 4: 104, 5: 103, 6: 122, 7: 120,
    8: 99, 9: 118, 11: 98, 12: 113, 13: 119, 14: 101, 15: 114,
    16: 121, 17: 116, 18: 49, 19: 50, 20: 51, 21: 52, 22: 54,
    23: 53, 25: 57, 26: 55, 28: 56, 29: 48, 31: 111, 32: 117,
    34: 105, 35: 112, 37: 108, 38: 106, 40: 107, 45: 110, 46: 109
]
NSRunningApplication(processIdentifier: pid)?.activate(options: [.activateAllWindows])
// Qt may translate key-up using the active input source even when key-down
// carries explicit Latin text. Select ABC for this batch and restore the exact
// previous source after the release events have been processed.
let previousSource = TISCopyCurrentKeyboardInputSource().takeRetainedValue()
let asciiSource = TISCopyCurrentASCIICapableKeyboardLayoutInputSource().takeRetainedValue()
guard TISSelectInputSource(asciiSource) == noErr else {
    fputs("Could not temporarily select the ASCII keyboard source\n", stderr)
    exit(1)
}
defer { TISSelectInputSource(previousSource) }
Thread.sleep(forTimeInterval: 0.10)
func event(_ key: UInt16, pressed: Bool) -> CGEvent? {
    let result = CGEvent(keyboardEventSource: source, virtualKey: key, keyDown: pressed)
    result?.flags = []
    if var character = latinKeys[key] {
        result?.keyboardSetUnicodeString(stringLength: 1, unicodeString: &character)
    }
    return result
}
// Clear app-local Latin keys left held by older batches under an IME.
for key in latinKeys.keys.sorted() { event(key, pressed: false)?.postToPid(pid) }
if let duration = holdMilliseconds {
    for key in keycodes { event(key, pressed: true)?.postToPid(pid) }
    Thread.sleep(forTimeInterval: Double(duration) / 1000)
    for key in keycodes.reversed() { event(key, pressed: false)?.postToPid(pid) }
} else {
    for key in keycodes {
        event(key, pressed: true)?.postToPid(pid)
        Thread.sleep(forTimeInterval: 0.12)
        event(key, pressed: false)?.postToPid(pid)
        Thread.sleep(forTimeInterval: 0.30)
    }
}
Thread.sleep(forTimeInterval: 0.20)
print("Sent \(keycodes) to PCSX2 PID \(pid)")
