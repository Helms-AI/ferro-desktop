import AppKit

@MainActor
final class Choices: NSObject {
    @objc func changed(_ sender: NSButton) {
        if sender.title == "Delayed" {
            sender.state = .off
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.35) { sender.state = .on }
        }
        if sender.title == "Revert" { sender.state = .off }
        let event = "\(sender.title) \(sender.state.rawValue) active=\(NSApp.isActive)\n"
        FileHandle.standardOutput.write(Data(event.utf8))
    }

    @objc func switched(_ sender: NSSwitch) {
        let event = "Sync \(sender.state.rawValue) active=\(NSApp.isActive)\n"
        FileHandle.standardOutput.write(Data(event.utf8))
    }

    func show() -> NSWindow {
        let window = NSWindow(contentRect: NSRect(x: 80, y: 180, width: 320, height: 240),
                              styleMask: [.titled], backing: .buffered, defer: false)
        window.title = "Options"
        window.animationBehavior = .none
        for (i, title) in ["Subscribe", "Disabled", "Partial", "Revert", "Ordinary"].enumerated() {
            let button = NSButton(checkboxWithTitle: title, target: self, action: #selector(changed(_:)))
            if title == "Ordinary" { button.setButtonType(.momentaryPushIn) }
            if title == "Partial" {
                button.allowsMixedState = true
                button.state = .mixed
            }
            button.isEnabled = title != "Disabled"
            button.frame = NSRect(x: 20, y: 195 - i * 40, width: 140, height: 32)
            window.contentView?.addSubview(button)
        }
        let delayed = NSButton(checkboxWithTitle: "Delayed", target: self, action: #selector(changed(_:)))
        delayed.frame = NSRect(x: 165, y: 155, width: 140, height: 32)
        window.contentView?.addSubview(delayed)
        let toggle = NSSwitch(frame: NSRect(x: 258, y: 195, width: 48, height: 30))
        toggle.setAccessibilityLabel("Sync")
        toggle.target = self
        toggle.action = #selector(switched(_:))
        window.contentView?.addSubview(toggle)
        window.orderBack(nil)
        return window
    }
}

@main
@MainActor
struct ChoiceApp {
    static func main() {
        connectFixture()
        let app = NSApplication.shared
        app.setActivationPolicy(.accessory)
        let target = Choices()
        let window = target.show()
        withExtendedLifetime((target, window)) {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.15) {
                FileHandle.standardOutput.write(Data("ready\n".utf8))
            }
            app.run()
        }
    }
}
