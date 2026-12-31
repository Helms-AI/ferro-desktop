"""Disposable GTK application on an isolated test bus."""
import os
import sys
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

GLib.set_prgname("FakeLabel")
GLib.set_application_name("FakeLabel")
window = Gtk.Window(title='Catalog "A" • café')
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
window.add(box)
def clicked(control: Gtk.Button) -> None:
    print(control.get_label(), flush=True)
    if "--delay" in sys.argv:
        GLib.timeout_add(600,lambda: control.set_label("Updated"))
    else:
        control.set_label("Updated")

for name in ("Search café", "Unavailable"):
    button = Gtk.Button(label=name)
    button.set_sensitive(name != "Unavailable")
    button.connect("clicked", clicked)
    box.add(button)
if "--form" in sys.argv:
    entry = Gtk.Entry()
    entry.get_accessible().set_name("Query")
    entry.get_accessible().set_description("Catalog query")
    entry.get_accessible().set_accessible_id("catalog-query")
    entry.set_text("Initial")
    if "--styles" in sys.argv:
        from gi.repository import Pango
        entry.set_text("Go 🦊 now")
        attrs = Pango.AttrList()
        weight = Pango.attr_weight_new(Pango.Weight.BOLD)
        weight.start_index = len("Go 🦊 ".encode())
        attrs.insert(weight)
        attrs.insert(Pango.attr_size_new(14*Pango.SCALE))
        attrs.insert(Pango.attr_foreground_new(0x1212,0x3434,0xabab))
        attrs.insert(Pango.attr_underline_new(Pango.Underline.SINGLE))
        attrs.insert(Pango.attr_style_new(Pango.Style.ITALIC))
        attrs.insert(Pango.attr_strikethrough_new(True))
        entry.set_attributes(attrs)
    def changed(field: Gtk.Entry) -> None:
        if field.get_text()=="mask-request":
            field.set_visibility(False)
            field.set_text("never-return-this")
            return
        if field.get_visibility():
            print("value="+field.get_text(),flush=True)
    entry.connect("changed",changed)
    box.add(entry)
    locked = Gtk.Entry()
    locked.set_editable(False)
    locked.get_accessible().set_name("Read only")
    box.add(locked)
if "--choices" in sys.argv:
    def changed(control: Gtk.CheckButton) -> None:
        print(control.get_active(),flush=True)
    def revert(control: Gtk.CheckButton) -> None:
        if control.get_active():
            print("reverted",flush=True)
            control.set_active(False)
    for label in ("Remember","Unavailable choice","Reverts"):
        choice = Gtk.CheckButton(label=label)
        choice.set_active(label=="Unavailable choice")
        choice.set_sensitive(label!="Unavailable choice")
        if label == "Unavailable choice":
            unavailable = choice
        choice.connect("toggled",revert if label=="Reverts" else changed)
        box.add(choice)
    def enable_choice(control: Gtk.Button) -> None:
        GLib.timeout_add(450,lambda: unavailable.set_sensitive(True))
    enable = Gtk.Button(label="Enable choice")
    enable.connect("clicked",enable_choice)
    box.add(enable)
if "--disclosures" in sys.argv:
    def changed_expansion(control: Gtk.Expander, prop: object) -> None:
        print(control.get_expanded(),flush=True)
    def revert_expansion(control: Gtk.Expander, prop: object) -> None:
        if control.get_expanded():
            control.set_expanded(False)
            print("reverted",flush=True)
    for name in ("Details","Reverting options","Locked options"):
        expander = Gtk.Expander.new(name)
        expander.get_accessible().set_name(name)
        expander.add(Gtk.Label(label="Contents"))
        expander.set_sensitive(name!="Locked options")
        expander.connect("notify::expanded",revert_expansion if name=="Reverting options" else changed_expansion)
        box.add(expander)
    def schedule_enable(control: Gtk.Button) -> None:
        GLib.timeout_add(450,lambda: expander.set_sensitive(True))
    unlock = Gtk.Button(label="Enable options")
    unlock.connect("clicked",schedule_enable)
    box.add(unlock)
if "--shape" in sys.argv:
    box.add(Gtk.Label(label="Passive status"))
    parent = box
    for level in ("Outer","Middle","Inner"):
        group = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        group.get_accessible().set_name(level)
        parent.add(group)
        parent = group
    parent.add(Gtk.Button(label="Deep"))
    after = Gtk.Button(label="After")
    after.connect("clicked",clicked)
    box.add(after)
password = Gtk.Entry()
password.set_visibility(False)
password.set_text("never-return-this")
password.get_accessible().set_name("Private field")
box.add(password)
if "--windows" in sys.argv:
    peer = Gtk.Window(title="Second window")
    peer.set_default_size(256,128)
    peer.move(500,200)
    def close_peer(control: Gtk.Button) -> None:
        if "--rename-window" in sys.argv:
            peer.set_title("Renamed")
            GLib.timeout_add(350,peer.destroy)
        else:
            peer.destroy()
        print("second closed",flush=True)
    twin = Gtk.Button(label="Search café")
    twin.connect("clicked",close_peer)
    peer.add(twin)
    peer.show_all()
    if "--minimize-peer" in sys.argv: GLib.timeout_add(100,peer.iconify)
if "--deep-inventory" in sys.argv:
    parent = box
    for _ in range(56):
        child = Gtk.Box()
        parent.add(child)
        parent = child
    parent.add(Gtk.Label(label="Beyond traversal budget"))
if "--surface" in sys.argv:
    file_item = Gtk.MenuButton(label="File")
    menu = Gtk.Menu()
    menu.append(Gtk.MenuItem(label="Print"))
    file_item.set_popup(menu)
    menu.show_all()
    box.add(file_item)
    dialog = Gtk.Dialog(title="Confirm café",transient_for=window,modal=True)
    dialog.set_default_size(250,120)
    def command(source: object, condition: GLib.IOCondition) -> bool:
        msg = sys.stdin.readline().strip()
        if msg == "menu":
            file_item.set_active(True)
        elif msg == "sheet":
            dialog.show_all()
        elif msg == "hide":
            menu.popdown()
            dialog.hide()
        else:
            return False
        return True
    GLib.io_add_watch(sys.stdin,GLib.IO_IN,command)
if "--scroll" in sys.argv:
    viewport = Gtk.ScrolledWindow()
    viewport.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.ALWAYS)
    viewport.set_size_request(260,170)
    column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    for index in range(26):
        column.add(Gtk.Button(label=f"Product {index}"))
    if "--wheel" in sys.argv:
        viewport.set_policy(Gtk.PolicyType.ALWAYS,Gtk.PolicyType.ALWAYS)
        column.set_size_request(1000,1000)
        wheel: list[str] = []
        if os.environ.get("FERRO_PRIVATE_XVFB") == "1":
            # A previous test may have left the pointer over a blue GTK selection.
            window.get_display().get_default_seat().get_pointer().warp(window.get_screen(),108,128)
        positions: set[tuple[int,int]] = set()
        def sample_pointer() -> bool:
            pointer = window.get_display().get_default_seat().get_pointer()
            _,px,py = pointer.get_position()
            positions.add((px,py))
            if "--takeover" in sys.argv and len(positions)==5:
                pointer.warp(window.get_screen(),19,21)
            return True
        GLib.timeout_add(10,sample_pointer)
        def wheel_event(widget: Gtk.Widget, event: object) -> bool:
            wheel.append("tick")
            if "--interrupt" in sys.argv and len(wheel)==1:
                pointer = window.get_display().get_default_seat().get_pointer()
                pointer.warp(window.get_screen(),19,21)
            return False
        viewport.connect("scroll-event",wheel_event)
        cover = Gtk.Window(type=Gtk.WindowType.POPUP)
        def inspect_scroll(source: object, condition: GLib.IOCondition) -> bool:
            command = sys.stdin.readline().strip()
            if not command:
                return False
            if command=="path":
                print("state",len(positions),flush=True)
                return True
            if command=="glow":
                from gi.repository import Gdk
                root = Gdk.get_default_root_window()
                _,px,py = window.get_display().get_default_seat().get_pointer().get_position()
                def blue(x: int, y: int, width: int) -> int:
                    image = Gdk.pixbuf_get_from_window(root,x,y,width,1)
                    pixels = image.get_pixels()
                    return sum(pixels[i+2]>205 and pixels[i+2]-pixels[i]>75
                               for i in range(0,width*image.get_n_channels(),image.get_n_channels()))
                print("state",blue(0,root.get_height()//2,8),blue(px-33,py,26),flush=True)
                return True
            if command=="cover":
                _,x,y = window.get_window().get_origin()
                cover.move(x,y)
                cover.set_default_size(window.get_allocated_width(),window.get_allocated_height())
                cover.show_all()
            _,px,py = window.get_display().get_default_seat().get_pointer().get_position()
            print("state",round(viewport.get_hadjustment().get_value()),round(viewport.get_vadjustment().get_value()),
                  len(wheel),px,py,int(window.is_active()),flush=True)
            return True
        GLib.io_add_watch(sys.stdin,GLib.IO_IN,inspect_scroll)
    viewport.add(column)
    box.add(viewport)
    def moved(adjustment: Gtk.Adjustment) -> None:
        if adjustment.get_value()+adjustment.get_page_size() >= adjustment.get_upper()-1:
            window.set_title("Last product visible")
    viewport.get_vadjustment().connect("value-changed",moved)
if "--negative-origin" in sys.argv:
    GLib.timeout_add(160,lambda: window.move(-40,-20))
if "--clipboard" in sys.argv:
    from gi.repository import Gdk
    clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    payload = 'private "雪" 🌐\n'
    if "--empty" in sys.argv: payload = ""
    if "--large" in sys.argv: payload = "雪" * 6000000
    if "--over-limit" in sys.argv: payload = "x" * (64 * 1024 * 1024 + 1)
    if "--target" in sys.argv:
        target = sys.argv[sys.argv.index("--target")+1]
        atom = Gdk.Atom.intern(target,False)
        def transfer(widget: Gtk.Widget, data: Gtk.SelectionData, info: int, timestamp: int) -> None:
            if "--trace-selection" in sys.argv: print("text requested",flush=True)
            raw = "café".encode("latin1" if target == "STRING" else "utf8")
            if target=="image/png":
                import base64
                raw = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
                if "--bad-png" in sys.argv: raw = raw[:-1]+b"\0"
            if target in ("text/uri-list","x-special/gnome-copied-files"):
                raw = (b"# local\r\nfile:///tmp/caf%C3%A9%20%23.txt\r\nfile://remote/tmp/private\n"
                       b"https://example.invalid/\nfile://LOCALHOST/tmp/second+item\n")
                if "--malformed" in sys.argv: raw += b"file:///tmp/%GX"
                if "--remote" in sys.argv: raw = b"file://remote/tmp/private"
                if target.startswith("x-special/"): raw = b"cut\n"+raw
            data.set(atom,8,raw)
        window.realize()
        window.connect("selection-get",transfer)
        Gtk.selection_add_target(window,Gdk.SELECTION_CLIPBOARD,atom,1)
        assert Gtk.selection_owner_set(window,Gdk.SELECTION_CLIPBOARD,Gdk.CURRENT_TIME)
    else:
        clipboard.set_text(payload,-1)
window.show_all()
window.get_accessible().get_parent().set_name("Decoy accessibility title")
GLib.timeout_add(300, lambda: print("ready", flush=True))
Gtk.main()
