import LoomCompiler
import LoomCore
@testable import LoomDesktop
import XCTest

final class ThemeSourcesTests: XCTestCase {
    func testThemeSourcesFollowPaletteAndBackingScaleInTheDocument() throws {
        let doc = try LoomCompiler.compile("""
        import theme
        state colors = nil from theme.components([.text, "#ff000080", "missingColor"])
        state scaleValue = 7 from theme.scale()
        state themeKey = nil from theme.key()
        Rect().fillWidth().frame(height: 40).onMenu { emit("read", colors, scaleValue, themeKey) }
        """)
        let size = CGSize(width: 120, height: 40)
        let screen = try Screen(document: doc, title: "", size: size, state: [:])
        var seen: [Value] = []
        screen.emitted = { _, args in seen = args; return true }
        func read(_ scale: Double) -> [Value] {
            screen.frame(size, scale: scale, time: 0)
            screen.down(CGPoint(x: 10, y: 10), button: 1, clicks: 1, modifiers: 0)
            return seen
        }
        let light = read(2)
        XCTAssertEqual(light.count, 3)
        guard light.count == 3 else { return }
        let red = Value.list([.double(1), .double(0), .double(0), .double(128.0 / 255)])
        XCTAssertEqual(light[0], .list([.list([.double(0), .double(0), .double(0), .double(1)]), red, .null]))
        XCTAssertEqual(light[1].asDouble, 2)
        XCTAssertNotNil(light[2].asInt)
        var notifications = 0
        let cancel = screen.loomObserveTheme { notifications += 1 }
        XCTAssertEqual(read(2), light)
        XCTAssertEqual(notifications, 0)
        screen.repaint(dark: true)
        let dark = read(1)
        XCTAssertEqual(dark.count, 3)
        guard dark.count == 3 else { return }
        XCTAssertEqual(dark[0], .list([.list(Array(repeating: .double(1), count: 4)), red, .null]))
        XCTAssertEqual(dark[1].asDouble, 1)
        XCTAssertNotNil(dark[2].asInt)
        XCTAssertNotEqual(dark[2], light[2])
        screen.repaint(dark: true)
        XCTAssertEqual(read(1), dark)
        XCTAssertEqual(notifications, 2)
        cancel()
        screen.repaint(dark: false)
        XCTAssertEqual(read(2), light)
        XCTAssertEqual(notifications, 2)
    }

    func testObserverRemovalDuringThemeChangeAndOwnerRelease() {
        var observers: DesktopThemeObservers? = DesktopThemeObservers()
        var called: [Int] = []
        var cancelLater: (() -> Void)?
        let cancelFirst = observers?.observe {
            called.append(1)
            cancelLater?()
        }
        cancelLater = observers?.observe { called.append(2) }
        observers?.notify()
        XCTAssertEqual(called, [1])
        cancelFirst?()
        let owner = { [weak observers] in observers }
        observers = nil
        XCTAssertNil(owner())
        cancelLater?()
    }
}
