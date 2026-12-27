#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# X Audio Copy - Audio player for GTK and GNOME, featuring CD audio extraction and encoding into lossy and lossless audio formats.
# Copyright 2010 - 2013 Giorgio Franceschi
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
### Finestra di dialogo per la selezione dei CD da MusicBrainz ###
class MBDialog:

	# Costruttore della classe
	def __init__(self, main_window, MB_releases):

		self.main_window = main_window
		# Inizilizza la variabile
		self.selected_cd = None

		# Finestra di dialogo
		self.dlg = Gtk.Dialog(title="Select CD from MusicBrainz DB...", transient_for=self.main_window, modal=True, destroy_with_parent=True)
		self.dlg.set_default_size(610, 410)
		self.dlg.set_border_width(5)
		self.dlg.get_content_area().set_homogeneous(False)

		scroll = Gtk.ScrolledWindow()
		scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
		self.dlg.get_content_area().pack_start(scroll, True, True, 0)
		scroll.show()

		# Etichetta
		self.labelDiscID = Gtk.Label(label="""<span>{0}<i>{1}</i></span>""".format("Several exact matches found. Please select your CD.\nMusicBrainz Disc ID: ", MB_releases[0]["disc-id"]))
		self.labelDiscID.set_xalign(0)
		self.labelDiscID.set_yalign(0.5)
		self.labelDiscID.set_margin_start(10)
		self.labelDiscID.set_margin_end(10)
		self.labelDiscID.set_margin_top(10)
		self.labelDiscID.set_margin_bottom(10)
		self.labelDiscID.set_use_markup(True)
		self.dlg.get_content_area().pack_start(self.labelDiscID, False, True, 0)
		self.labelDiscID.show()

		# TreeView
		self.tvSelectCD = Gtk.TreeView()
		self.tvSelectCD.connect("row-activated", self.on_CD_selected)
		scroll.add(self.tvSelectCD)
		self.tvSelectCD.show()

		# Pulsante OK
		self.cmdOKCDDB = Gtk.Button(label="_Ok", use_underline=True)
		self.cmdOKCDDB.connect("clicked", self.on_CD_selected)
		self.dlg.add_action_widget(self.cmdOKCDDB, 1)
		self.cmdOKCDDB.show()

		# Pulsante Reject
		self.cmdReject = Gtk.Button(label="_Reject", use_underline=True)
		self.cmdReject.connect("clicked", self.on_Reject)
		self.dlg.add_action_widget(self.cmdReject, 1)
		self.cmdReject.show()

		# Pulsante Calcel
		self.cmdCancel = Gtk.Button(label="_Cancel", use_underline=True)
		self.cmdCancel.connect("clicked", self.on_Cancel)
		self.dlg.add_action_widget(self.cmdCancel, 1)
		self.cmdCancel.show()

		# Colonne del TreeView
		cell = Gtk.CellRendererText()
		column0 = Gtk.TreeViewColumn("Artist", cell, text=0)
		column1 = Gtk.TreeViewColumn("Title", cell, text=1)
		column2 = Gtk.TreeViewColumn("Catalog", cell, text=2)
		column3 = Gtk.TreeViewColumn("Date", cell, text=3)
		column4 = Gtk.TreeViewColumn("Country", cell, text=4)
		column5 = Gtk.TreeViewColumn("ID", cell, text=5)
		self.tvSelectCD.append_column(column0)
		self.tvSelectCD.append_column(column1)
		self.tvSelectCD.append_column(column2)
		self.tvSelectCD.append_column(column3)
		self.tvSelectCD.append_column(column4)
		self.tvSelectCD.append_column(column5)

		# Selezione
		self.selectCD = self.tvSelectCD.get_selection()

		# Crea il modello ListStore con il contenuto della tabella
		self.cdList = Gtk.ListStore(str, str, str, str, str, str)
		# Lo collega al TreeView
		self.tvSelectCD.set_model(self.cdList)

		for cd in MB_releases:
			# Popola di dati le righe
			self.cdList.append([cd["artist"], 
					cd["album-title"],
					cd["catalog"][0]["label"] + " " +cd["catalog"][0]["catalog-number"],
					cd["date"],
					cd["country"],
					cd["album-id"]])
		# Attiva e visualizza la finestra di dialogo
		self.dlg.run()

	def on_CD_selected(self, *args):

		model, row_iter = self.selectCD.get_selected()
		print("model: ", model)
		print("row: ", row_iter)
		if not row_iter:
			row_iter = self.cdList.get_iter_first()
		self.selected_cd = self.cdList.get_string_from_iter(row_iter)
		print(self.selected_cd)

		self.dlg.destroy()

	def on_Reject(self, *args):
		self.selected_cd = "reject"
		self.dlg.destroy()

	def on_Cancel(self, *args):
		self.selected_cd = None
		self.dlg.destroy()
