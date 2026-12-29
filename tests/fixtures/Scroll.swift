import AppKit

@MainActor
final class Catalog: NSView {
    override var isFlipped: Bool { true }
    private var last = ""

    func recordVisibility() {
        guard let item = subviews.compactMap({ $0 as? NSButton }).first(where: { visibleRect.contains($0.frame) }),
              item.title != last else { return }
        last = item.title
        FileHandle.standardOutput.write(Data("\(last) active=\(NSApp.isActive)\n".utf8))
    }

    @objc func changed(_ notification: Notification) {
        if CommandLine.arguments.last == "--offsets" {
            let scroll = enclosingScrollView
            let x = scroll?.horizontalScroller?.doubleValue ?? -1
            let y = scroll?.verticalScroller?.doubleValue ?? -1
            FileHandle.standardOutput.write(Data("\(x) \(y) active=\(NSApp.isActive)\n".utf8))
        } else {
            recordVisibility()
        }
    }
}

@main
@MainActor
struct ScrollingApp {
    static func main() {
        connectFixture()
        let app = NSApplication.shared
        app.setActivationPolicy(.accessory)
        let frame = NSRect(x: 120, y: 190, width: 360, height: 210)
        let window = NSWindow(contentRect: frame, styleMask: [.titled], backing: .buffered, defer: false)
        window.title = "Catalog viewport"
        let view = NSScrollView(frame: NSRect(origin: .zero, size: frame.size))
        view.scrollerStyle = .legacy
        view.hasVerticalScroller = true
        view.hasHorizontalScroller = true
        let catalog = Catalog(frame: NSRect(x: 0, y: 0, width: 900, height: 520))
        for (name, x, y) in [("Origin", 12, 12), ("Below", 12, 466), ("Across", 740, 466)] {
            let button = NSButton(title: name, target: nil, action: nil)
            button.frame = NSRect(x: x, y: y, width: 120, height: 32)
            catalog.addSubview(button)
        }
        view.documentView = catalog
        window.contentView = view
        window.orderBack(nil)
        view.contentView.postsBoundsChangedNotifications = true
        NotificationCenter.default.addObserver(catalog, selector: #selector(Catalog.changed(_:)),
            name: NSView.boundsDidChangeNotification, object: view.contentView)
        catalog.recordVisibility()
        withExtendedLifetime(window) { app.run() }
    }
}
