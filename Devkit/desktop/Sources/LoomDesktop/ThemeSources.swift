import LoomCore
import enum LoomUI.LoomThemeComponents

extension Palette {
    var sourceKey: Int {
        var hash = Hasher()
        hash.combine(isDark)
        hash.combine(colors)
        for key in fonts.keys.sorted() {
            if let font = fonts[key] {
                hash.combine(key)
                hash.combine(font.size)
                hash.combine(font.weight)
            }
        }
        return hash.finalize()
    }
}

final class DesktopThemeObservers {
    private var callbacks: [Int: () -> Void] = [:]
    private var next = 0
    var isEmpty: Bool { callbacks.isEmpty }

    func observe(_ changed: @escaping () -> Void) -> () -> Void {
        let id = next
        next += 1
        callbacks[id] = changed
        return { [weak self] in self?.callbacks[id] = nil }
    }

    func notify() {
        for id in callbacks.keys.sorted() { callbacks[id]?() }
    }
}

extension Screen: LoomThemeReader {
    var loomThemeKey: Value { .int(sourceThemeKey) }

    var loomBackingScale: Value { .double(sourceScale) }

    func loomColorComponents(_ color: Value) -> Value {
        LoomThemeComponents.read(color) { ref in
            guard let ink = type.palette.ink(ref) else { return nil }
            return (ink.r, ink.g, ink.b, ink.a)
        }
    }

    func loomObserveTheme(_ changed: @escaping () -> Void) -> () -> Void {
        themeObservers.observe(changed)
    }
}
