@testable import LoomDesktop
import LoomCompiler
import XCTest

final class ScrollTests: XCTestCase {
    private func scroll(_ source: String, y: CGFloat = 20, precise: Bool = false) throws -> (events: [String], offset: CGFloat) {
        let size = CGSize(width: 120, height: 100), point = CGPoint(x: 60, y: y)
        let screen = try Screen(document: LoomCompiler.compile(source), title: "", size: size, state: [:])
        var events: [String] = []
        screen.emitted = { name, _ in events.append(name); return true }
        screen.frame(size, scale: 1, time: 0)
        let container = try XCTUnwrap(screen.hit(point) { $0.kind == .scroll }?.element)
        screen.scroll(point, dx: 0, dy: -80, precise: precise)
        return (events, container.scrollOffset.y)
    }

    func testScrollHandlerConsumesTheEventButTheParentStillScrollsOutsideIt() throws {
        let source = """
        ScrollView { VStack(spacing: 0) {
            Rect().fillWidth().frame(height: 60).onScroll { emit("carousel") }
            Rect().fillWidth().frame(height: 160)
        } }.fillWidth().fillHeight()
        """
        for precise in [false, true] {
            let inside = try scroll(source, precise: precise)
            XCTAssertEqual(inside.events, ["carousel"])
            XCTAssertEqual(inside.offset, 0)
            let outside = try scroll(source, y: 80, precise: precise)
            XCTAssertEqual(outside.events, [])
            XCTAssertGreaterThan(outside.offset, 0)
        }
    }

    func testScrollHandlerYieldsToAScrollViewDrawnAboveIt() throws {
        let result = try scroll("""
        ZStack(alignment: .topLeading) {
            Rect().fillWidth().fillHeight().yieldsToControls().onScroll { emit("stage") }
            ScrollView { Rect().fillWidth().frame(height: 220) }.fillWidth().fillHeight()
        }.fillWidth().fillHeight()
        """)
        XCTAssertEqual(result.events, [])
        XCTAssertGreaterThan(result.offset, 0)
    }
}
