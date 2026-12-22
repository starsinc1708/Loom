import Foundation
import LoomCore
import LoomUI
import XCTest

final class PortableMediaDataTests: XCTestCase {
    func testSourcesParseNamesDataIdsAndPlaybackFlags() throws {
        let named = try XCTUnwrap(LoomMediaSource("lottie:duck:once:tint"))
        XCTAssertEqual(named.kind, "lottie")
        XCTAssertEqual(named.name, "duck")
        XCTAssertFalse(named.isData)
        XCTAssertNil(named.dataID)
        XCTAssertTrue(named.once)
        XCTAssertEqual(named.flags, ["once", "tint"])

        let data = try XCTUnwrap(LoomMediaSource("lottie:data:abc:loop:paused:manual:from=12:to=48:play=3"))
        XCTAssertTrue(data.isData)
        XCTAssertEqual(data.dataID, "abc")
        XCTAssertTrue(data.loop)
        XCTAssertFalse(data.playing)
        XCTAssertFalse(data.autoplay)
        XCTAssertEqual(data.from, 12)
        XCTAssertEqual(data.to, 48)
        XCTAssertEqual(data.replay, "3")
        XCTAssertEqual(data.frameRange(count: 30), 12...29)
        XCTAssertEqual(LoomMediaSource("lottie:data:abc")?.frameRange(count: 60), 0...59)
        XCTAssertTrue(LoomMediaSource("lottie:data:abc")?.playing == true)
        XCTAssertTrue(LoomMediaSource("lottie:data:abc")?.autoplay == true)
        XCTAssertNil(LoomMediaSource("lottie"))
        XCTAssertNil(LoomMediaSource("lottie:data:"))
    }

    func testFrameTriggersParseAndClampToTheFrameCount() throws {
        let source = try XCTUnwrap(LoomMediaSource("lottie:data:abc:at=30,10:at=90:at=-2:at=x"))
        XCTAssertEqual(source.frameTriggers, [10, 30, 90])
        XCTAssertEqual(source.frameTriggers(count: 60), [10, 30])
        XCTAssertEqual(source.frameTriggers(count: 0), [])
        XCTAssertEqual(LoomMediaSource("lottie:duck")?.frameTriggers, [])
        XCTAssertEqual(LoomMediaPlaybackEvent.reached(frame: 30), .record(["event": .string("frame"), "frame": .int(30)]))
        XCTAssertEqual(LoomMediaPlaybackEvent.loaded(frames: 60), .record(["event": .string("load"), "frames": .int(60)]))
    }

    func testRegistrationReplacementAndRemovalNotifyForTheSameDataSource() throws {
        let id = "portable.media.registry"
        defer { LoomMediaData.remove(id: id) }
        let changes = expectation(description: "source changes")
        changes.expectedFulfillmentCount = 3
        changes.assertForOverFulfill = true
        let center = NotificationCenter.default
        let observer = center.addObserver(forName: LoomMediaData.didChange, object: nil, queue: nil) { note in
            if note.userInfo?[LoomMediaData.changedIDKey] as? String == id { changes.fulfill() }
        }
        defer { center.removeObserver(observer) }

        let name = LoomMediaData.register(Data([1, 2]), id: id)
        let source = try XCTUnwrap(LoomMediaSource(name))
        let first = try XCTUnwrap(source.payload)
        XCTAssertEqual(first.data, Data([1, 2]))
        XCTAssertEqual(first.kind, "lottie")
        XCTAssertNil(LoomMediaSource("sticker:data:\(id)")?.payload)

        XCTAssertEqual(LoomMediaData.register(Data([3]), id: id), name)
        let next = try XCTUnwrap(source.payload)
        XCTAssertGreaterThan(next.revision, first.revision)
        XCTAssertEqual(next.data, Data([3]))
        LoomMediaData.remove(id: id)
        XCTAssertNil(source.payload)
        LoomMediaData.remove(id: id)
        wait(for: [changes], timeout: 1)
    }

    func testPlaybackCompletionAndLoopEventsPreserveTheFrame() {
        XCTAssertEqual(LoomMediaPlaybackEvent.ended(frame: 23), .record(["event": .string("end"), "frame": .int(23)]))
        XCTAssertEqual(LoomMediaPlaybackEvent.looped(frame: 0), .record(["event": .string("loop"), "frame": .int(0)]))
    }
}
