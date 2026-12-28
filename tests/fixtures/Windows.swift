import AppKit

@MainActor
final class Counter: NSObject {
    private var count = 0

    @objc func selectButton(_ sender: NSButton) {
        count += 1
        let event = "\(count) \(sender.title) active=\(NSApp.isActive)\n"
        sender.title = "Selected"
        FileHandle.standardOutput.write(Data(event.utf8))
    }
}

@main
@MainActor
struct Windows {
    static func main() {
        connectFixture()
        let app = NSApplication.shared
        if CommandLine.arguments.contains("--prohibited") {
            app.setActivationPolicy(.prohibited)
            FileHandle.standardOutput.write(Data("ready\n".utf8))
            app.run()
            return
        }
        app.setActivationPolicy(.accessory)
        let counter = Counter()
        let windows = ["One", "Two"].map { name -> NSWindow in
            let frame = NSRect(x: name == "One" ? 80 : 460, y: 200, width: 340, height: 140)
            let window = NSWindow(contentRect: frame, styleMask: [.titled, .closable],
                                  backing: .buffered, defer: false)
            window.animationBehavior = .none
            window.title = "Ferro \"\(name)\" • café"
            let button = NSButton(title: "Select \(name)", target: counter, action: #selector(Counter.selectButton(_:)))
            button.frame = NSRect(x: 40, y: 30, width: 180, height: 40)
            window.contentView?.addSubview(button)
            window.orderBack(nil)
            return window
        }
        let expected = Set(windows.map(\.windowNumber))
        withExtendedLifetime((windows, counter)) {
            Timer.scheduledTimer(withTimeInterval: 0.025, repeats: true) { timer in
                guard let rows = CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID)
                        as? [NSDictionary] else { return }
                let visible = Set(rows.compactMap { $0[kCGWindowNumber as String] as? Int })
                if expected.isSubset(of: visible) {
                    timer.invalidate()
                    FileHandle.standardOutput.write(Data("ready\n".utf8))
                }
            }
            app.run()
        }
    }
}
