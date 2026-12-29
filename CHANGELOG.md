# Ferro Desktop releases

## 0.53.2

- Keep the physical pointer halo visible when a macOS accessibility action
  targets the same point, even while the target window is replaced.
- Let the macOS cursor rest for a full second at each highlighted control.
  Travel time and accessibility checks no longer consume the pause.
- Restore saved macOS controls without scanning all windows, reading
  neighboring editor contents, or rendering an unused snapshot.

## 0.53.1

- On macOS, count the five-second CLI highlight minimum from arrival at
  the first target. Slow panel creation no longer shortens the glow.
- Keep the headed MCP indicator visible through idle periods and measure
  its minimum at shutdown from the latest cursor arrival.

## 0.53.0

- Add Linux X11 mouse movement and an idle blue screen rim in headed MCP.
- Glide to the scroll target and stop on unexpected pointer movement.
