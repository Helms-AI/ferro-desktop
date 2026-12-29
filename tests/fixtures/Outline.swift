import AppKit

@main
@MainActor
struct Outline {
    static func main() {
        connectFixture()
        let app = NSApplication.shared
        app.setActivationPolicy(.accessory)
        let window = NSWindow(contentRect: NSRect(x: 100, y: 150, width: 330, height: 200),
                              styleMask: [.titled], backing: .buffered, defer: false)
        window.title = "Reading list"
        window.animationBehavior = .none
        guard let content = window.contentView else { fatalError("Missing content view") }
        func group(_ title: String, in parent: NSView) -> NSView {
            let view = NSView(frame: parent.bounds)
            view.setAccessibilityElement(true)
            view.setAccessibilityRole(.group)
            if !title.isEmpty { view.setAccessibilityLabel(title) }
            parent.addSubview(view)
            return view
        }
        var container = content
        if CommandLine.arguments.contains("--deep") {
            for _ in 0..<52 { container = group("", in: container) }
        }
        let first = group("", in: container)
        let second = group("Sections", in: first)
        let third = group("Archived", in: second)
        let fourth = group("Manuals", in: third)
        fourth.addSubview(NSButton(title: "Open manual", target: nil, action: nil))
        content.addSubview(NSTextField(labelWithString: "Reading progress"))
        window.orderBack(nil)
        FileHandle.standardOutput.write(Data("ready active=\(app.isActive)\n".utf8))
        app.run()
    }
}
