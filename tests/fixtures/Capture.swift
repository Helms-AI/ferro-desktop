import AppKit

@main
@MainActor
struct Capture {
    static func main() {
        if CommandLine.arguments.contains("--sample") {
            let data = FileHandle.standardInput.readDataToEndOfFile()
            guard let image = NSBitmapImageRep(data: data),
                  let color = image.colorAt(x: image.pixelsWide / 2, y: image.pixelsHigh / 2)?.usingColorSpace(.sRGB)
            else { exit(1) }
            print(image.pixelsWide, image.pixelsHigh, color.redComponent, color.greenComponent, color.blueComponent)
            return
        }
        connectFixture()
        let app = NSApplication.shared
        app.setActivationPolicy(.accessory)
        let windows = [true, false].map { red in
            let rect = NSRect(x: 92, y: 132, width: 240, height: 160)
            let win = NSWindow(contentRect: rect, styleMask: [.titled], backing: .buffered, defer: false)
            win.title = red ? "Red" : "Blue"
            win.backgroundColor = red ? .red : .blue
            win.animationBehavior = .none
            win.orderBack(nil)
            win.display()
            return win
        }
        withExtendedLifetime(windows) {
            Timer.scheduledTimer(withTimeInterval: 0.2, repeats: false) { _ in
                MainActor.assumeIsolated {
                    let line = "ready active=\(app.isActive)\n"
                    FileHandle.standardOutput.write(Data(line.utf8))
                }
            }
            app.run()
        }
    }
}
