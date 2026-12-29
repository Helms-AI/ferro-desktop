FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends firefox-esr x11-apps xdotool at-spi2-core dbus-x11 xvfb xauth openbox fonts-dejavu-core x11-utils python3 && rm -rf /var/lib/apt/lists/*
RUN useradd -M -u 1000 -d /tmp tester
