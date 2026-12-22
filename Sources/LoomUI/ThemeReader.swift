import Foundation
import LoomCore

extension LoomView: LoomThemeReader {
    public var loomThemeKey: Value { .int(theme.identity) }

    public var loomBackingScale: Value { .double(Double(renderer.scale)) }

    public func loomColorComponents(_ color: Value) -> Value {
        LoomThemeComponents.read(color, resolve: theme.sourceComponents)
    }

    public func loomObserveTheme(_ changed: @escaping () -> Void) -> () -> Void {
        let id = nextThemeListener
        nextThemeListener += 1
        themeListeners[id] = changed
        return { [weak self] in self?.themeListeners[id] = nil }
    }

    func notifyThemeListeners() {
        for id in themeListeners.keys.sorted() { themeListeners[id]?() }
    }
}
