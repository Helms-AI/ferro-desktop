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
        let button = NSButton(title: "Open manual", target: nil, action: nil)
        fourth.addSubview(button)
        if CommandLine.arguments.contains("--enable-later") {
            button.isEnabled = false
            let flag = URL(fileURLWithPath: CommandLine.arguments[2]).deletingLastPathComponent()
                .appendingPathComponent("enable")
            Task { @MainActor in
                while !FileManager.default.fileExists(atPath: flag.path) {
                    do { try await Task.sleep(for: .milliseconds(20)) } catch { return }
                }
                do { try await Task.sleep(for: .milliseconds(350)) } catch { return }
                button.isEnabled = true
                FileHandle.standardOutput.write(Data("enabled active=\(app.isActive)\n".utf8))
            }
        }
        content.addSubview(NSTextField(labelWithString: "Reading progress"))
        if CommandLine.arguments.contains("--event-window") {
            let dir = URL(fileURLWithPath: CommandLine.arguments[2]).deletingLastPathComponent()
            let extra = NSWindow(contentRect: NSRect(x: 460, y: 150, width: 280, height: 100),
                                 styleMask: [.titled], backing: .buffered, defer: false)
            extra.title = "New • café"
            extra.animationBehavior = .none
            Task { @MainActor in
                let rename = CommandLine.arguments.contains("--rename-window")
                for event in (rename ? ["show", "rename", "hide"] : ["show", "hide"]) {
                    while !FileManager.default.fileExists(atPath: dir.appendingPathComponent(event).path) {
                        do { try await Task.sleep(for: .milliseconds(20)) } catch { return }
                    }
                    if event == "rename" {
                        extra.title = "Renamed"
                        FileHandle.standardOutput.write(Data("renamed\n".utf8))
                        continue
                    }
                    if event == "show" { extra.orderBack(nil) } else { extra.orderOut(nil) }
                    let label = event == "show" ? "shown" : "hidden"
                    FileHandle.standardOutput.write(Data("\(label) active=\(app.isActive)\n".utf8))
                }
            }
        }
        if CommandLine.arguments.contains("--defer-window") {
            let gate = URL(fileURLWithPath: CommandLine.arguments[2]).deletingLastPathComponent()
                .appendingPathComponent("show")
            Task { @MainActor in
                while !FileManager.default.fileExists(atPath: gate.path) {
                    do { try await Task.sleep(for: .milliseconds(20)) } catch { return }
                }
                window.orderBack(nil)
            }
        } else {
            window.orderBack(nil)
        }
        Task { @MainActor in
            while true {
                if let rows = CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID) as? [NSDictionary],
                   rows.contains(where: {
                       $0[kCGWindowNumber as String] as? Int == window.windowNumber &&
                       $0[kCGWindowOwnerPID as String] as? Int32 == getpid() &&
                       $0[kCGWindowLayer as String] as? Int == 0
                   }) {
                    FileHandle.standardOutput.write(Data("ready active=\(app.isActive)\n".utf8))
                    return
                }
                do { try await Task.sleep(for: .milliseconds(20)) } catch { return }
            }
        }
        app.run()
    }
}
