import AppKit

// Inspect only the test process and its disposable target, even if obscured.
typealias Capture = @convention(c) (CGRect, UInt32, UInt32, UInt32) -> Unmanaged<CGImage>?
let capture = unsafeBitCast(dlsym(dlopen(nil, RTLD_NOW), "CGWindowListCreateImage"), to: Capture.self)
let args = CommandLine.arguments
guard let driver = Int(args[1]), let fixture = Int(args[2]) else { exit(2) }
let minimum = ProcessInfo.processInfo.environment["MINIMUM_GLOW"] == "1"
if ProcessInfo.processInfo.environment["SESSION_GLOW"] == "1" {
    let start = Date()
    var seen: UInt32?
    while Date().timeIntervalSince(start) < 6.6 {
        let rows = CGWindowListCopyWindowInfo(.optionOnScreenOnly,0) as? [[String: Any]] ?? []
        let visible = rows.first { $0[kCGWindowOwnerPID as String] as? Int == driver &&
            $0[kCGWindowLayer as String] as? Int == 27 }
        if let id = visible?[kCGWindowNumber as String] as? UInt32,
           let image = capture(.null,8,id,17)?.takeRetainedValue() {
            let pixels = NSBitmapImageRep(cgImage: image)
            guard let rim = pixels.colorAt(x: 1, y: image.height/2), rim.alphaComponent > 0.5,
                  let center = pixels.colorAt(x: image.width/2,y: image.height/2), center.alphaComponent < 0.05,
                  seen == nil || seen == id else { exit(11) }
            seen = id
        } else if seen != nil || Date().timeIntervalSince(start) > 1.5 { exit(12) }
        Thread.sleep(forTimeInterval: 0.18)
    }
    exit(seen == nil ? 13 : 0)
}
var firstSeen: Date?
let until = Date().addingTimeInterval(minimum ? 10 : 3)
let glide = ProcessInfo.processInfo.environment["EXPECT_GLIDE"] == "1"
var centers = Set<Int>()
var tracked: UInt32?
while Date() < until {
    guard let rows = CGWindowListCopyWindowInfo(.optionOnScreenOnly, 0) as? [[String: Any]] else { exit(3) }
    func owned(_ pid: Int) -> UInt32? {
        rows.first { $0[kCGWindowOwnerPID as String] as? Int == pid && $0[kCGWindowLayer as String] as? Int != 27 &&
            ($0[kCGWindowAlpha as String] as? Double ?? 0) > 0 }?[kCGWindowNumber as String] as? UInt32
    }
    if let tracked, !rows.contains(where: { $0[kCGWindowNumber as String] as? UInt32 == tracked }) {
        if minimum, let firstSeen, Date().timeIntervalSince(firstSeen) < 4.8 { exit(6) }
        if glide && centers.count < 5 { exit(14) }
        exit(0)
    }
    if glide, let tracked, let firstSeen, Date().timeIntervalSince(firstSeen) > 0.75,
       Date().timeIntervalSince(firstSeen) < 1.9, let image = capture(.null,8,tracked,17)?.takeRetainedValue() {
        let pixels = NSBitmapImageRep(cgImage: image)
        var left = image.width
        var right = 0
        for y in stride(from: 32,to: image.height-32,by: 6) {
            for x in stride(from: 32,to: image.width-32,by: 4) {
                if let c = pixels.colorAt(x:x,y:y), c.alphaComponent > 0.35 {
                    left = min(x,left)
                    right = max(x,right)
                }
            }
        }
        if left < right { centers.insert((left+right)/12) }
    }
    if let id = owned(driver) {
        if tracked == nil, let overlay = capture(.null, 8, id, 17)?.takeRetainedValue() {
            let pixels = NSBitmapImageRep(cgImage: overlay)
            let w = overlay.width, h = overlay.height
            if w > 100, h > 100, let rim = pixels.colorAt(x: 1, y: h/2), rim.alphaComponent > 0.5,
               let middle = pixels.colorAt(x: w/2, y: h/2), middle.alphaComponent < 0.05 {
                var halo = 0
                for y in stride(from: 30, to: h-30, by: 3) {
                    for x in stride(from: 30, to: w-30, by: 3) {
                        if let c = pixels.colorAt(x: x, y: y), c.alphaComponent > 0.35 { halo += 1 }
                    }
                }
                if halo > 15 {
                    print(w, h)
                    if args.count > 3 {
                        let base = fixture > 0 ? owned(fixture).flatMap { capture(.null, 8, $0, 17)?.takeRetainedValue() } : nil
                        let size = NSSize(width: base?.width ?? w, height: base?.height ?? h)
                        let image = NSImage(size: size)
                        image.lockFocus()
                        NSColor(calibratedRed: 0.05, green: 0.09, blue: 0.16, alpha: 1).setFill()
                        NSRect(origin: .zero, size: size).fill()
                        if let base { NSImage(cgImage: base, size: size).draw(at: .zero, from: .zero, operation: .sourceOver, fraction: 1) }
                        NSImage(cgImage: overlay, size: NSSize(width: w, height: h)).draw(at: .zero, from: .zero, operation: .sourceOver, fraction: 1)
                        image.unlockFocus()
                        guard let data = image.tiffRepresentation, let png = NSBitmapImageRep(data: data)?.representation(using: .png, properties: [:]) else { exit(4) }
                        try png.write(to: URL(fileURLWithPath: args[3]))
                    }
                    firstSeen = Date()
                    tracked = id
                }
            }
        }
    }
    Thread.sleep(forTimeInterval: 0.015)
}
exit(tracked != nil ? 5 : 1)
