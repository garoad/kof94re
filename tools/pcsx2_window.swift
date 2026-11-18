// Find the current game window, including after PCSX2 recreates it for an FMV.
import CoreGraphics
import Foundation

let requestedPID = CommandLine.arguments.count > 1 ? Int32(CommandLine.arguments[1]) : nil
let windows = CGWindowListCopyWindowInfo(.optionAll, kCGNullWindowID) as? [[String: Any]] ?? []
let candidates = windows.filter { window in
    let owner = (window[kCGWindowOwnerName as String] as? String ?? "").lowercased()
    let bounds = window[kCGWindowBounds as String] as? [String: NSNumber] ?? [:]
    let title = window[kCGWindowName as String] as? String ?? ""
    let pid = window[kCGWindowOwnerPID as String] as? Int32
    return owner.contains("pcsx2") && !title.isEmpty && (bounds["Height"]?.intValue ?? 0) > 200 &&
        (requestedPID == nil || requestedPID == pid)
}
guard let selected = candidates.max(by: { left, right in
    let l = left[kCGWindowBounds as String] as? [String: NSNumber] ?? [:]
    let r = right[kCGWindowBounds as String] as? [String: NSNumber] ?? [:]
    return (l["Width"]?.doubleValue ?? 0) * (l["Height"]?.doubleValue ?? 0) <
        (r["Width"]?.doubleValue ?? 0) * (r["Height"]?.doubleValue ?? 0)
}) else {
    fputs("No active PCSX2 game window\n", stderr)
    exit(1)
}
let record: [String: Any] = [
    "pid": selected[kCGWindowOwnerPID as String]!,
    "window_id": selected[kCGWindowNumber as String]!,
    "title": selected[kCGWindowName as String]!,
    "bounds": selected[kCGWindowBounds as String]!
]
let data = try JSONSerialization.data(withJSONObject: record, options: [.sortedKeys])
print(String(data: data, encoding: .utf8)!)
