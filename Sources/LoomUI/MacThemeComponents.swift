import AppKit
import LoomCore

extension LoomTheme {
    func sourceComponents(_ ref: ColorRef) -> (Double, Double, Double, Double)? {
        guard let resolved = colorOrNil(ref), let srgb = NSColor(cgColor: resolved)?.usingColorSpace(.sRGB) else { return nil }
        return (Double(srgb.redComponent), Double(srgb.greenComponent), Double(srgb.blueComponent), Double(srgb.alphaComponent))
    }
}
