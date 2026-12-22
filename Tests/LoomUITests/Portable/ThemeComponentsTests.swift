import LoomCore
import LoomUI
import XCTest

final class ThemeComponentsTests: XCTestCase {
    func testResolvesOnlyValidScalarReferencesAndKeepsListPositions() {
        var calls: [ColorRef] = []
        func resolve(_ ref: ColorRef) -> (Double, Double, Double, Double)? {
            calls.append(ref)
            return ref == .token("known") ? (0.25, 0.5, 0.75, 1) : nil
        }
        let color = Value.string("known")
        let rgba = Value.list([.double(0.25), .double(0.5), .double(0.75), .double(1)])
        XCTAssertEqual(LoomThemeComponents.read(color, resolve: resolve), rgba)
        XCTAssertEqual(LoomThemeComponents.read(.null, resolve: resolve), .null)
        XCTAssertEqual(calls, [.token("known")])
        calls.removeAll()
        XCTAssertEqual(LoomThemeComponents.read(.list([color, .string("unknown"), .int(3), .list([color])]), resolve: resolve), .list([rgba, .null, .null, .null]))
        XCTAssertEqual(calls, [.token("known"), .token("unknown")])
        calls.removeAll()
        XCTAssertEqual(LoomThemeComponents.read(.list(Array(repeating: color, count: 65)), resolve: resolve), .null)
        XCTAssertTrue(calls.isEmpty)
        XCTAssertEqual(LoomThemeComponents.read(.list(Array(repeating: color, count: 64)), resolve: resolve), .list(Array(repeating: rgba, count: 64)))
        XCTAssertEqual(calls.count, 64)
    }
}
