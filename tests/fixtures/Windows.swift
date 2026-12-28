import AppKit

@main
@MainActor
struct Windows {
    static func main() {
        let app = NSApplication.shared
        if CommandLine.arguments.contains("--prohibited") {
            app.setActivationPolicy(.prohibited)
            FileHandle.standardOutput.write(Data("ready\n".utf8))
            app.run()
            return
        }
        app.setActivationPolicy(.accessory)
        let windows = ["One", "Two"].map { name -> NSWindow in
            let frame = NSRect(x: name == "One" ? 80 : 460, y: 200, width: 340, height: 140)
            let window = NSWindow(contentRect: frame, styleMask: [.titled, .closable],
                                  backing: .buffered, defer: false)
            window.animationBehavior = .none
            window.title = "Ferro \"\(name)\" • café"
            let button = NSButton(title: "Select \(name)", target: nil, action: nil)
            button.frame = NSRect(x: 40, y: 30, width: 180, height: 40)
            window.contentView?.addSubview(button)
            window.orderBack(nil)
            return window
        }
        withExtendedLifetime(windows) {
            FileHandle.standardOutput.write(Data("ready\n".utf8))
            app.run()
        }
    }
}
