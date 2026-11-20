// macOS PCSX2 automation which never activates an app or changes the input source.
// run EXECUTABLE CHILD_LOG EVENTS_JSONL STATUS_JSON -- PCSX2_ARGUMENTS...
// input PID [--hold-ms MILLISECONDS] NONLETTER_KEYCODE...
// status [PID]
import AppKit
import Carbon
import CoreGraphics
import Foundation

func fail(_ message: String) -> Never {
    fputs(message + "\n", stderr)
    exit(1)
}

func keyboardSource() -> String {
    let source = TISCopyCurrentKeyboardInputSource().takeRetainedValue()
    guard let property = TISGetInputSourceProperty(source, kTISPropertyInputSourceID) else { return "unknown" }
    return Unmanaged<CFString>.fromOpaque(property).takeUnretainedValue() as String
}

func foreground() -> [String: Any] {
    guard let app = NSWorkspace.shared.frontmostApplication else { return ["pid": NSNull()] }
    return ["pid": app.processIdentifier, "name": app.localizedName ?? "",
            "bundle_id": app.bundleIdentifier ?? "", "input_source": keyboardSource()]
}

func json(_ value: [String: Any]) -> Data {
    return try! JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]) + Data([10])
}

func emit(_ value: [String: Any]) {
    FileHandle.standardOutput.write(json(value))
}

func application(_ pid: Int32) -> NSRunningApplication {
    guard let app = NSRunningApplication(processIdentifier: pid),
          app.executableURL?.lastPathComponent == "PCSX2", !app.isTerminated else {
        fail("PID does not identify a running PCSX2 executable")
    }
    return app
}

func waitBriefly(_ seconds: Double) {
    RunLoop.current.run(until: Date(timeIntervalSinceNow: seconds))
}

let args = Array(CommandLine.arguments.dropFirst())
guard let mode = args.first else { fail("Expected run, input, or status") }

if mode == "status" {
    var result: [String: Any] = ["foreground": foreground()]
    if args.count == 2, let pid = Int32(args[1]) {
        let app = application(pid)
        let windows = CGWindowListCopyWindowInfo(.optionAll, kCGNullWindowID) as? [[String: Any]] ?? []
        result["target"] = ["pid": pid, "active": app.isActive, "hidden": app.isHidden,
                            "activation_policy": app.activationPolicy.rawValue,
                            "windows": windows.filter { ($0[kCGWindowOwnerPID as String] as? Int32) == pid }]
    } else if args.count != 1 { fail("Usage: status [PID]") }
    emit(result)
} else if mode == "input" {
    guard args.count >= 3, let pid = Int32(args[1]) else { fail("Usage: input PID [--hold-ms MS] KEYCODE...") }
    let app = application(pid)
    guard !app.isActive else { fail("Background input requires PCSX2 to be inactive") }
    var keys = Array(args.dropFirst(2))
    var holdMS: Int? = nil
    if keys.first == "--hold-ms" {
        guard keys.count >= 3, let value = Int(keys[1]), (1...30000).contains(value) else {
            fail("Hold duration must be 1...30000 milliseconds")
        }
        holdMS = value
        keys.removeFirst(2)
    }
    // Return, Backspace, arrows, F1..F16: no IME-dependent letter bindings.
    let allowed: Set<UInt16> = [36, 51, 123, 124, 125, 126, 122, 120, 99, 118,
                               96, 97, 98, 100, 101, 109, 103, 111, 105, 107, 113, 106]
    let codes = keys.compactMap(UInt16.init)
    guard !codes.isEmpty, codes.count == keys.count, codes.allSatisfy({ allowed.contains($0) }) else {
        fail("Only nonletter pad and function key codes are accepted")
    }
    let before = foreground()
    let source = CGEventSource(stateID: .privateState)
    var observedActive = false
    var samples = 0
    // v2: observe the keyboard source and frontmost app on every sample so a change can be
    // placed in time relative to the posted key events (observation only; never selects a source).
    var sourceChanges: [[String: Any]] = []
    var lastSource = keyboardSource()
    var lastFront = NSWorkspace.shared.frontmostApplication?.processIdentifier
    var phase = "start"
    func sample(_ duration: Double) {
        let deadline = Date(timeIntervalSinceNow: duration)
        repeat {
            observedActive = observedActive || app.isActive ||
                NSWorkspace.shared.frontmostApplication?.processIdentifier == pid
            let currentSource = keyboardSource()
            let currentFront = NSWorkspace.shared.frontmostApplication?.processIdentifier
            if currentSource != lastSource || currentFront != lastFront {
                sourceChanges.append(["phase": phase, "sample": samples, "from": lastSource, "to": currentSource,
                                      "front_pid_from": lastFront as Any? ?? NSNull(),
                                      "front_pid_to": currentFront as Any? ?? NSNull(),
                                      "utc": ISO8601DateFormatter().string(from: Date())])
                lastSource = currentSource
                lastFront = currentFront
            }
            samples += 1
            waitBriefly(min(0.02, max(0, deadline.timeIntervalSinceNow)))
        } while Date() < deadline
    }
    func post(_ code: UInt16, _ pressed: Bool) {
        phase = (pressed ? "down:" : "up:") + String(code)
        guard let event = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: pressed) else {
            fail("Could not construct keyboard event")
        }
        event.flags = []
        event.postToPid(pid)
    }
    // Clear only this batch's app-local keys before sending paired press/release events.
    for code in codes { post(code, false) }
    if let duration = holdMS {
        for code in codes { post(code, true) }
        sample(Double(duration) / 1000)
        for code in codes.reversed() { post(code, false) }
    } else {
        for code in codes {
            post(code, true)
            sample(0.12)
            post(code, false)
            sample(0.30)
        }
    }
    sample(0.20)
    emit(["event": "background-input", "pid": pid, "keycodes": codes,
          "hold_ms": holdMS as Any? ?? NSNull(), "foreground_before": before,
          "foreground_after": foreground(), "pcsx2_became_active": observedActive,
          "focus_samples": samples, "observation_changes": sourceChanges])
    if observedActive { exit(2) }
} else if mode == "run" {
    guard args.count >= 7, args[5] == "--" else {
        fail("Usage: run EXECUTABLE CHILD_LOG EVENTS_JSONL STATUS_JSON -- PCSX2_ARGUMENTS...")
    }
    let executable = URL(fileURLWithPath: args[1]).standardizedFileURL
    guard executable.lastPathComponent == "PCSX2" else { fail("Expected the PCSX2 executable") }
    for path in [args[2], args[3], args[4]] {
        guard !FileManager.default.fileExists(atPath: path) else { fail("Refusing to overwrite run evidence: " + path) }
    }
    FileManager.default.createFile(atPath: args[2], contents: nil)
    FileManager.default.createFile(atPath: args[3], contents: nil)
    let childLog = try FileHandle(forWritingTo: URL(fileURLWithPath: args[2]))
    let events = try FileHandle(forWritingTo: URL(fileURLWithPath: args[3]))
    let process = Process()
    process.executableURL = executable
    process.arguments = Array(args.dropFirst(6))
    process.environment = ProcessInfo.processInfo.environment.merging([
        "QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM": "1",
        "QT_MAC_SET_RAISE_PROCESS": "0"
    ]) { _, value in value }
    process.standardOutput = childLog
    process.standardError = childLog
    let initial = foreground()
    try process.run()
    var signalSources: [DispatchSourceSignal] = []
    for number in [SIGINT, SIGTERM] {
        signal(number, SIG_IGN)
        let source = DispatchSource.makeSignalSource(signal: number, queue: .main)
        source.setEventHandler { if process.isRunning { process.terminate() } }
        source.resume()
        signalSources.append(source)
    }
    let pid = process.processIdentifier
    let started: [String: Any] = ["event": "launch", "pid": pid,
                                 "supervisor_pid": ProcessInfo.processInfo.processIdentifier,
                                 "foreground": initial]
    events.write(json(started))
    try json(["pid": pid, "paused": false, "supervisor_pid": ProcessInfo.processInfo.processIdentifier])
        .write(to: URL(fileURLWithPath: args[4]), options: .withoutOverwriting)
    emit(started)
    var lastForeground = initial["pid"] as? Int32
    var focusViolations = 0
    var hideFailures = 0
    var samples = 0
    while process.isRunning {
        let front = foreground()
        let frontPID = front["pid"] as? Int32
        if frontPID != lastForeground {
            events.write(json(["event": "foreground-change", "foreground": front]))
            lastForeground = frontPID
        }
        if frontPID == pid {
            focusViolations += 1
            events.write(json(["event": "focus-violation", "foreground": front]))
            process.terminate()
            break
        }
        if let app = NSRunningApplication(processIdentifier: pid), !app.isHidden {
            let started = Date()
            let hidden = app.hide()
            // v2: record the state around hide() so a false return can be told apart
            // from an app that really stayed visible.
            waitBriefly(0.1)
            let windows = CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID) as? [[String: Any]] ?? []
            let onScreen = windows.filter { ($0[kCGWindowOwnerPID as String] as? Int32) == pid }.count
            events.write(json(["event": "hide", "pid": pid, "succeeded": hidden,
                               "activation_policy": app.activationPolicy.rawValue,
                               "elapsed_ms": Int(Date().timeIntervalSince(started) * 1000),
                               "utc": ISO8601DateFormatter().string(from: Date()),
                               "finished_launching": app.isFinishedLaunching,
                               "hidden_after": app.isHidden, "active_after": app.isActive,
                               "on_screen_windows": onScreen]))
            if !hidden { hideFailures += 1 }
        }
        samples += 1
        waitBriefly(0.05)
    }
    process.waitUntilExit()
    let stopped: [String: Any] = ["event": "exit", "pid": pid, "exit_code": process.terminationStatus,
                                 "termination_reason": process.terminationReason.rawValue,
                                 "focus_violations": focusViolations, "hide_failures": hideFailures,
                                 "focus_samples": samples, "foreground": foreground()]
    events.write(json(stopped))
    emit(stopped)
    try childLog.close()
    try events.close()
    for source in signalSources { source.cancel() }
    exit(focusViolations == 0 ? process.terminationStatus : 2)
} else { fail("Expected run, input, or status") }
