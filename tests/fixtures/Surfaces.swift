import AppKit

@MainActor
final class SurfaceApp: NSApplication {
    var bar: NSAccessibilityElement?
    private var menuReads = 0
    override func accessibilityMenuBar() -> Any? {
        if bar != nil && CommandLine.arguments.contains("--signal-menu-poll") {
            menuReads += 1
            // Leave the first sample intact. Signal once on the next poll.
            if menuReads == 2 {
                FileHandle.standardOutput.write(Data("polled active=\(isActive)\n".utf8))
            }
        }
        return bar
    }
    var fixtureWindow: NSWindow?
    override func accessibilityFocusedWindow() -> Any? { fixtureWindow }
}

@MainActor
final class SurfaceWindow: NSWindow {
    var nodes: [NSAccessibilityElement] = []
    override func accessibilitySubrole() -> NSAccessibility.Subrole? { .dialog }
    override func accessibilityChildren() -> [Any]? { nodes }
}

@main
@MainActor
struct Surfaces {
    static func main() {
        connectFixture()
        guard let app = SurfaceApp.shared as? SurfaceApp else { fatalError("missing fixture app") }
        app.setActivationPolicy(.accessory)
        let window = SurfaceWindow(contentRect: NSRect(x: 90, y: 100, width: 300, height: 120),
                                   styleMask: [.titled], backing: .buffered, defer: false)
        window.animationBehavior = .none
        window.title = "Review • café"
        window.nodes = [("AXButton","Keep"),("AXSheet","Save"),("AXPopover","Preview"),("AXMenu","Options")].map {
            let item = NSAccessibilityElement()
            item.setAccessibilityRole(.init(rawValue: $0.0))
            item.setAccessibilityParent(window)
            item.setAccessibilityElement(true)
            item.setAccessibilityTitle($0.1)
            return item
        }
        if CommandLine.arguments.contains("--bar") {
            let bar = NSAccessibilityElement()
            bar.setAccessibilityRole(.menuBar)
            bar.setAccessibilityParent(app)
            bar.setAccessibilityElement(true)
            let item = NSAccessibilityElement()
            item.setAccessibilityRole(.menuBarItem)
            item.setAccessibilityElement(true)
            item.setAccessibilitySelected(true)
            item.setAccessibilityParent(bar)
            let menu = NSAccessibilityElement()
            menu.setAccessibilityRole(.menu)
            menu.setAccessibilityElement(true)
            menu.setAccessibilityTitle("File")
            menu.setAccessibilityParent(item)
            item.setAccessibilityChildren([menu])
            bar.setAccessibilityChildren([item])
            app.bar = bar
        }
        if CommandLine.arguments.contains("--close-bar") {
            let close = URL(fileURLWithPath: CommandLine.arguments[2]).deletingLastPathComponent()
                .appendingPathComponent("close")
            Task { @MainActor in
                while !FileManager.default.fileExists(atPath: close.path) {
                    do { try await Task.sleep(for: .milliseconds(20)) } catch { return }
                }
                app.bar = nil
                FileHandle.standardOutput.write(Data("closed active=\(app.isActive)\n".utf8))
            }
        }
        app.fixtureWindow = window
        window.orderBack(nil)
        FileHandle.standardOutput.write(Data("active=\(app.isActive)\n".utf8))
        app.run()
    }
}
