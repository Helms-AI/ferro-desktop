"""Disposable GTK application on an isolated test bus."""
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
    control.set_label("Updated")

for name in ("Search café", "Unavailable"):
    button = Gtk.Button(label=name)
    button.set_sensitive(name != "Unavailable")
    button.connect("clicked", clicked)
    box.add(button)
password = Gtk.Entry()
password.set_visibility(False)
password.set_text("never-return-this")
password.get_accessible().set_name("Private field")
box.add(password)
window.show_all()
window.get_accessible().get_parent().set_name("Decoy accessibility title")
GLib.timeout_add(300, lambda: print("ready", flush=True))
Gtk.main()
