import CoreGraphics

/// Where the user put the bar: how far from the nearest edges of which screen. So it stays there on a screen of another size, and grows away from the edge.
/// All in screen coordinates, with y going up.
public struct Spot: Codable, Equatable, Sendable {
    /// -1 left, 0 middle, 1 right.
    public var side: Int
    public var top: Bool
    /// From the edges, or from the middle of the screen.
    public var x: Double, y: Double
    public var screen: String

    public static let gap: CGFloat = 8

    public init(_ bar: CGRect, in area: CGRect, screen: String) {
        side = bar.midX < area.minX + area.width / 3 ? -1 : bar.midX > area.maxX - area.width / 3 ? 1 : 0
        top = bar.midY > area.midY
        x = side < 0 ? bar.minX - area.minX : side > 0 ? area.maxX - bar.maxX : bar.midX - area.midX
        y = top ? area.maxY - bar.maxY : bar.minY - area.minY
        self.screen = screen
    }
    /// The point of the bar that never moves when it grows: a corner of it, or the middle of its lower or upper side. The bar at its widest fits from there.
    public func point(in area: CGRect, wide: CGFloat) -> CGPoint {
        func fit(_ v: CGFloat, _ low: CGFloat, _ high: CGFloat) -> CGFloat { max(low, min(high, v)) }
        let g = Self.gap, room = max(g, area.width - wide - g), up = fit(y, g, max(g, area.height - 64))
        let across = side < 0 ? area.minX + fit(x, g, room) : side > 0 ? area.maxX - fit(x, g, room) : area.midX + fit(x, -max(0, (area.width - wide) / 2 - g), max(0, (area.width - wide) / 2 - g))
        return CGPoint(x: across, y: top ? area.maxY - up : area.minY + up)
    }
}
