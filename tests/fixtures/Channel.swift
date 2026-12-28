import AppKit

@MainActor
func connectFixture() {
    guard CommandLine.arguments.count >= 3 else { exit(1) }
    let pipe = CommandLine.arguments[1]
    let lease = CommandLine.arguments[2]
    let fd = open(pipe, O_WRONLY | O_NONBLOCK | O_NOFOLLOW)
    guard fd >= 0, dup2(fd, STDOUT_FILENO) >= 0 else { exit(1) }
    close(fd)
    FileHandle.standardOutput.write(Data("\(getpid())\n".utf8))
    let deadline = Date().addingTimeInterval(45)
    Timer.scheduledTimer(withTimeInterval: 0.1, repeats: true) { _ in
        if Date() >= deadline || !FileManager.default.fileExists(atPath: lease) {
            exit(0)
        }
    }
}
