import LoomCore

public enum LoomThemeComponents {
    public static func read(_ color: Value, resolve: (ColorRef) -> (Double, Double, Double, Double)?) -> Value {
        func components(_ value: Value) -> Value {
            guard let ref = ColorRef(value), let (r, g, b, a) = resolve(ref) else { return .null }
            return .list([.double(r), .double(g), .double(b), .double(a)])
        }
        if case let .list(items) = color {
            guard items.count <= 64 else { return .null }
            return .list(items.map(components))
        }
        return components(color)
    }
}
