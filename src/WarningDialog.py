#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# X Audio Copy - Audio player for GTK and GNOME, featuring CD audio extraction and encoding into lossy and lossless audio formats.
# Copyright 2010 Giorgio Franceschi
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; version 2 of the License or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the Free Software
# Foundation, Inc., 59 Temple Place, Suite 330, Boston, MA 02111-1307
# USA

import sys
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib, GObject, Pango
### Finestra di dialogo di avviso generica ###
class WarningDialog:

    # Costruttore della classe
    def __init__(self, main_window, title, message):

        dlg = Gtk.MessageDialog(transient_for=main_window, modal=True,
                message_type=Gtk.MessageType.WARNING,
                buttons=Gtk.ButtonsType.CLOSE, text=message)
        dlg.set_title(title)
        # Attiva e visualizza la finestra di dialogo
        dlg.run()
        dlg.destroy()