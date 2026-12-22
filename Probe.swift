import AppKit
import Darwin
import Metal

@main
struct Probe {
    @MainActor static func main() {
        _ = NSApplication.shared
        guard !NSScreen.screens.isEmpty else {
            print("BLOCKED: no AppKit screen for the real NSWindow")
            exit(69)
        }
        let window = NSWindow(contentRect: NSRect(x: -12000, y: -12000, width: 16, height: 16),
                              styleMask: [.borderless], backing: .buffered, defer: false)
        window.isReleasedWhenClosed = false
        window.orderFrontRegardless()
        guard window.isVisible, window.windowNumber > 0 else {
            print("BLOCKED: the AppKit window cannot be ordered on this host")
            exit(69)
        }
        window.close()
        var seed = UInt64(getpid())
        for _ in 0..<4 {
            guard let before = LoomBenchCounters.process() else {
                print("BLOCKED: proc_pid_rusage(RUSAGE_INFO_V6) unavailable")
                exit(69)
            }
            for i in 1...750_000 {
                seed = (seed &* 6_364_136_223_846_793_005) &+ UInt64(i)
                seed ^= seed >> 13
            }
            guard let after = LoomBenchCounters.process(), after.instructions > before.instructions else {
                print("BLOCKED: real Loom process instruction counter does not increase")
                exit(69)
            }
            print("instruction delta", after.instructions - before.instructions, "work", seed)
        }
        let device = MTLCreateSystemDefaultDevice()
        print("macOS default Metal device:", device?.name ?? "unavailable")
        if CommandLine.arguments.contains("--require-metal"), device == nil { exit(69) }
    }
}
