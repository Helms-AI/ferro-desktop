import AppKit

@MainActor
final class Inspector: NSObject {
    @objc func reveal(_ sender: NSButton) {
        if sender.tag == 1 { sender.state = .off }
        let event = "Details \(sender.state.rawValue) active=\(NSApp.isActive)\n"
        FileHandle.standardOutput.write(Data(event.utf8))
    }
}

@main
@MainActor
struct DisclosureApp {
    static func main() {
        connectFixture()
        let app = NSApplication.shared
        app.setActivationPolicy(.accessory)
        let target = Inspector()
        let window = NSWindow(contentRect: NSRect(x: 80, y: 180, width: 300, height: 180),
                              styleMask: [.titled], backing: .buffered, defer: false)
        window.title = "Inspector"
        let button = NSButton(title: "", target: target, action: #selector(Inspector.reveal(_:)))
        button.bezelStyle = .disclosure
        button.setButtonType(.pushOnPushOff)
        button.setAccessibilityLabel("Details")
        button.frame = NSRect(x: 40, y: 100, width: 24, height: 24)
        window.contentView?.addSubview(button)
        if CommandLine.arguments.last == "--refusals" {
            button.isEnabled = false
            let revert = NSButton(title: "", target: target, action: #selector(Inspector.reveal(_:)))
            revert.tag = 1
            revert.bezelStyle = .disclosure
            revert.setButtonType(.pushOnPushOff)
            revert.setAccessibilityLabel("Revert")
            revert.frame = NSRect(x: 40, y: 50, width: 24, height: 24)
            window.contentView?.addSubview(revert)
        }
        window.orderBack(nil)
        withExtendedLifetime((target, window)) {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.15) {
                FileHandle.standardOutput.write(Data("ready\n".utf8))
            }
            app.run()
        }
    }
}
