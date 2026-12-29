FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends clang libc6-dev libatspi2.0-dev libgtk-3-0t64 python3-gi gir1.2-gtk-3.0 at-spi2-core dbus-x11 xvfb xauth openbox fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
