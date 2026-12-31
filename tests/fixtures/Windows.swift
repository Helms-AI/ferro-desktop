import AppKit

@MainActor
final class Counter: NSObject {
    private var count = 0

    @objc func selectButton(_ sender: NSButton) {
        count += 1
        let event = "\(count) \(sender.title) active=\(NSApp.isActive)\n"
        if CommandLine.arguments.contains("--paint-on-press") {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) {
                sender.title = "Painted"
            }
        } else {
            sender.title = "Selected"
        }
        if CommandLine.arguments.contains("--move-on-press"), let window = sender.window {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) {
                var origin = window.frame.origin
                origin.x += 24
                window.setFrameOrigin(origin)
            }
        }
        if CommandLine.arguments.contains("--hide-on-press") {
            sender.window?.orderOut(nil)
        }
        FileHandle.standardOutput.write(Data(event.utf8))
    }
}

@MainActor
final class UnreadableField: NSTextField {
    override func accessibilityValue() -> String? { nil }
}

// Draw one atomic, opaque change without a layer transition or window chrome.
@MainActor
final class RepaintView: NSView {
    private var painted = false

    override var isOpaque: Bool { true }

    override func draw(_ dirtyRect: NSRect) {
        NSColor.black.setFill()
        bounds.fill()
        if painted {
            NSColor(srgbRed: 3.0 / 255, green: 3.0 / 255, blue: 3.0 / 255, alpha: 1).setFill()
            NSRect(x: 256, y: 80, width: 3, height: 3).fill()
        }
    }

    func paint() {
        painted = true
        needsDisplay = true
        displayIfNeeded()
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
            if CommandLine.arguments.contains("--subtle") {
                let window = NSWindow(contentRect: frame, styleMask: .borderless, backing: .buffered, defer: false)
                window.title = "Repaint \(name)"
                window.hasShadow = false
                window.colorSpace = .sRGB
                window.animationBehavior = .none
                window.contentView = RepaintView(frame: NSRect(origin: .zero, size: frame.size))
                window.orderBack(nil)
                window.display()
                return window
            }
            let resizable = CommandLine.arguments.contains("--window-ops")
            let style: NSWindow.StyleMask = resizable ? [.titled, .closable, .resizable, .miniaturizable] : [.titled, .closable]
            let window = NSWindow(contentRect: frame, styleMask: style,
                                  backing: .buffered, defer: false)
            window.animationBehavior = .none
            window.title = "Ferro \"\(name)\" • café"
            let button = NSButton(title: "Select \(name)", target: counter, action: #selector(Counter.selectButton(_:)))
            button.frame = NSRect(x: 40, y: 30, width: 180, height: 40)
            window.contentView?.addSubview(button)
            if CommandLine.arguments.contains("--textfield") {
                let field = NSTextField(string: "café \(name)")
                field.frame = NSRect(x: 40, y: 88, width: 220, height: 24)
                if CommandLine.arguments.contains("--named-controls") {
                    field.setAccessibilityLabel("Résumé privé")
                    for (offset, title) in ["Review copy", "Review draft", "Review"].enumerated() {
                        let alternate = NSButton(title: title, target: counter, action: #selector(Counter.selectButton(_:)))
                        alternate.frame = NSRect(x: 10 + 100 * offset, y: 5, width: 100, height: 22)
                        window.contentView?.addSubview(alternate)
                    }
                }
                field.setAccessibilityIdentifier("plain")
                window.contentView?.addSubview(field)
                if CommandLine.arguments.contains("--unreadable") {
                    let unreadable = UnreadableField(frame: NSRect(x: 5, y: 5, width: 100, height: 20))
                    unreadable.setAccessibilityIdentifier("unreadable")
                    unreadable.stringValue = "fixture"
                    window.contentView?.addSubview(unreadable)
                }
                let secure = NSSecureTextField(frame: NSRect(x: 265, y: 88, width: 60, height: 24))
                secure.setAccessibilityIdentifier("masked")
                secure.stringValue = "fixture"
                window.contentView?.addSubview(secure)
            }
            window.orderBack(nil)
            return window
        }
        if CommandLine.arguments.contains("--subtle") {
            let trigger = CommandLine.arguments[2] + ".paint"
            Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { timer in
                guard FileManager.default.fileExists(atPath: trigger) else { return }
                timer.invalidate()
                MainActor.assumeIsolated {
                    for window in windows {
                        guard let view = window.contentView as? RepaintView else { preconditionFailure() }
                        view.paint()
                    }
                }
            }
        }
        let replacement = CommandLine.arguments[2] + ".replace"
        Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { timer in
            guard FileManager.default.fileExists(atPath: replacement) else { return }
            timer.invalidate()
            MainActor.assumeIsolated {
                guard let content = windows.first?.contentView,
                      let old = content.subviews.first as? NSButton else { return }
                let copy = NSButton(title: old.title, target: counter, action: #selector(Counter.selectButton(_:)))
                copy.frame = old.frame
                content.replaceSubview(old, with: copy)
                FileHandle.standardOutput.write(Data("replaced\n".utf8))
            }
        }
        let busy = CommandLine.arguments[2] + ".busy"
        Timer.scheduledTimer(withTimeInterval: 0.025, repeats: true) { timer in
            guard FileManager.default.fileExists(atPath: busy) else { return }
            timer.invalidate()
            FileHandle.standardOutput.write(Data("busy\n".utf8))
            Thread.sleep(forTimeInterval: 2)
            FileHandle.standardOutput.write(Data("available\n".utf8))
        }
        let hide = CommandLine.arguments[2] + ".hide"
        Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { timer in
            guard FileManager.default.fileExists(atPath: hide) else { return }
            timer.invalidate()
            MainActor.assumeIsolated {
                if CommandLine.arguments.contains("--close-first") {
                    windows[0].isReleasedWhenClosed = false
                    windows[0].close()
                } else {
                    windows[0].orderOut(nil)
                }
                FileHandle.standardOutput.write(Data("hidden\n".utf8))
            }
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
