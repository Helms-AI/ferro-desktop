import AppKit

@main
@MainActor
struct FormattedText {
    static func main() {
        connectFixture()
        let app = NSApplication.shared
        app.setActivationPolicy(.accessory)
        let window = NSWindow(contentRect: NSRect(x: 120, y: 160, width: 420, height: 150),
                              styleMask: [.titled], backing: .buffered, defer: false)
        window.title = "Article"
        let field = NSTextField(frame: NSRect(x: 20, y: 82, width: 380, height: 40))
        field.setAccessibilityLabel("Headline")
        field.allowsEditingTextAttributes = true
        let words = NSMutableAttributedString(string: "Go 🦊 now", attributes: [
            .font: NSFont(name: "Helvetica", size: 15) ?? NSFont.systemFont(ofSize: 15),
            .foregroundColor: NSColor(srgbRed: 1, green: 0, blue: 0, alpha: 1)
        ])
        words.addAttributes([
            .font: NSFont(name: "Helvetica-Bold", size: 18) ?? NSFont.boldSystemFont(ofSize: 18),
            .underlineStyle: NSUnderlineStyle.single.rawValue,
            .foregroundColor: NSColor(srgbRed: 0, green: 0, blue: 1, alpha: 1)
        ], range: NSRange(location: 6, length: 3))
        field.attributedStringValue = words
        window.contentView?.addSubview(field)
        let button = NSButton(title: "Save", target: nil, action: nil)
        button.frame = NSRect(x: 22, y: 25, width: 90, height: 32)
        window.contentView?.addSubview(button)
        window.orderBack(nil)
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.15) {
            FileHandle.standardOutput.write(Data("ready\n".utf8))
        }
        withExtendedLifetime(window) { app.run() }
    }
}
