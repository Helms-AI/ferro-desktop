import AppKit
import WebKit

@MainActor
final class LocalSite: NSObject, WKURLSchemeHandler, WKNavigationDelegate, WKScriptMessageHandler {
    func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
        guard let url = task.request.url else { return }
        let page: String
        switch url.path {
        case "/":
            page = """
            <h1>Fixture catalog</h1>
            <form action="/results" method="get">
              <label for="query">Search catalog</label>
              <input id="query" name="q">
              <input id="archive" type="checkbox" name="archive" value="yes" aria-label="Include archived">
              <button type="submit">Search</button>
            </form>
            <label for="protected">Private field</label>
            <input type="password" id="protected" value="fixture-only-sentinel">
            <section aria-label="Previous"><a href="/old">Open edition</a></section>
            <section aria-label="Current"><a href="/new">Open edition</a></section>
            """
        case "/large":
            page = (1...275).map { "<button>Record \($0)</button>" }.joined()
        case "/scroll":
            page = """
            <div style="overflow:auto;height:160px;width:320px">
              <button id="first">First record</button>
              <div style="height:2900px"></div>
              <button id="last">Last record</button>
            </div>
            """
        case "/disclosures":
            page = """
            <details><summary>Shipping policy</summary><a href="/guide">Shipping guide</a></details>
            <button aria-expanded="false">Unresponsive accordion</button>
            <button disabled aria-expanded="false">Disabled accordion</button>
            <button>Ordinary</button>
            """
        case "/results":
            page = "<h1>Matching pages</h1><a href='/detail'>Read guide</a>"
        default:
            page = "<h1>Desktop guide</h1>"
        }
        let body = Data("<!doctype html><html lang='en'><title>Test site</title><body>\(page)</body></html>".utf8)
        task.didReceive(URLResponse(url: url, mimeType: "text/html", expectedContentLength: body.count,
                                    textEncodingName: "utf-8"))
        task.didReceive(body)
        task.didFinish()
    }

    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        guard let position = message.body as? String, ["first", "last", "clicked"].contains(position) else { return }
        let event = "\(position) active=\(NSApp.isActive)\n"
        FileHandle.standardOutput.write(Data(event.utf8))
    }

    func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {}

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        let event = "\(webView.url?.absoluteString ?? "missing") active=\(NSApp.isActive)\n"
        FileHandle.standardOutput.write(Data(event.utf8))
    }
}

@main
@MainActor
struct Browser {
    static func main() {
        connectFixture()
        let app = NSApplication.shared
        _ = NotificationCenter.default.addObserver(forName: NSApplication.didBecomeActiveNotification, object: nil, queue: nil) { _ in
            FileHandle.standardOutput.write(Data("unexpected activation\n".utf8))
        }
        app.setActivationPolicy(.accessory)
        let site = LocalSite()
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .nonPersistent()
        config.defaultWebpagePreferences.allowsContentJavaScript = false
        config.setURLSchemeHandler(site, forURLScheme: "fixture")
        let scrolling = CommandLine.arguments.last == "--scroll"
        if scrolling {
            let controller = config.userContentController
            controller.add(site, contentWorld: .defaultClient, name: "visible")
            let observer = """
            const report = value => window.webkit.messageHandlers.visible.postMessage(value)
            const observer = new IntersectionObserver(entries => {
              for (const entry of entries) {
                if (entry.intersectionRatio >= 0.99) report(entry.target.id)
              }
            }, {threshold: [0, 0.99]})
            for (const button of document.querySelectorAll('button')) {
              observer.observe(button)
              button.addEventListener('click', () => report('clicked'))
            }
            """
            controller.addUserScript(WKUserScript(source: observer, injectionTime: .atDocumentEnd,
                                                   forMainFrameOnly: true, in: .defaultClient))
        }
        let frame = NSRect(x: 80, y: 130, width: 600, height: 380)
        let window = NSWindow(contentRect: frame, styleMask: [.titled], backing: .buffered, defer: false)
        let web = WKWebView(frame: frame, configuration: config)
        web.navigationDelegate = site
        window.title = "Ferro local browser"
        if CommandLine.arguments.last == "--profile-title" {
            window.setAccessibilityTitle("Ferro local browser - Browser - Work")
        }
        window.contentView = web
        window.animationBehavior = .none
        window.orderBack(nil)
        let path = CommandLine.arguments.last == "--large" ? "large" : scrolling ? "scroll" : (CommandLine.arguments.last == "--disclosures" ? "disclosures" : "")
        guard let url = URL(string: "fixture://catalog/\(path)") else { return }
        web.load(URLRequest(url: url))
        withExtendedLifetime((site, window)) { app.run() }
    }
}
