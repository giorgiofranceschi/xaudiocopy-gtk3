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

import os

import sys
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib, GObject, Pango
try:
	from PIL import Image
	IMAGE = True
except:
	print("Image (PIL) not available")
	IMAGE = False

from Preferences import XACHOME

### Finestra di dialogo per le proprietà della canzone ###
class PropertyDialog:

	# Costruttore della classe
	def __init__(self, mainapp, main_window, sel):

		self.mainapp = mainapp
		self.main_window = main_window

		# Finestra di dialogo
		self.dlg = Gtk.Dialog(title="Property...", transient_for=self.main_window, modal=True, destroy_with_parent=True)
		self.dlg.set_default_size(50, 400)
		self.dlg.set_border_width(5)
		self.dlg.get_content_area().set_homogeneous(False)
		self.dlg.set_resizable(True)
		self.dlg.get_content_area().set_spacing(5)

		# Pulsanti precedente/prossimo
		buttonPrev = Gtk.Button.new_from_icon_name("media-skip-backward-symbolic", Gtk.IconSize.BUTTON)
		buttonPrev.connect("clicked", self.on_Previous)
		self.dlg.action_area.pack_start(buttonPrev, False, True, 0)
		buttonPrev.show()

		buttonNext = Gtk.Button.new_from_icon_name("media-skip-forward-symbolic", Gtk.IconSize.BUTTON)
		buttonNext.connect("clicked", self.on_Next)
		self.dlg.action_area.pack_start(buttonNext, False, True, 0)
		buttonNext.show()
	   
		# Pulsante OK
		self.cmdOK = Gtk.Button(label="_Ok", use_underline=True)
		self.cmdOK.connect("clicked", self.on_Ok)
		self.dlg.add_action_widget(self.cmdOK, 2)
		self.cmdOK.show()
		self.dlg.set_focus(self.cmdOK)

		self.load_tags(sel)

	# Carica i tag del brano selezionato
	def load_tags(self, sel):

		af = sel[0]
		it = sel[1]

		fl = lambda x : x=="" and "Unknown album" or x
		ft = lambda x : x=="" and "Unknown title" or x
		fa = lambda x : x=="" and "Unknown artist" or x
		fg = lambda x : x=="" and "Unknown genre" or x
		fy = lambda x : x=="" and "Unknown year" or x 

		# Label testata (artista e titolo)
		hboxSubject = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
		hboxSubject.set_homogeneous(False)
		self.dlg.get_content_area().pack_start(hboxSubject, False, True, 0)
		hboxSubject.show()
		labelSubject = Gtk.Label()
		labelSubject.set_use_markup(True)
		labelSubject.set_justify(Gtk.Justification.LEFT)
		labelSubject.set_xalign(0)
		labelSubject.set_halign(Gtk.Align.START)
		labelSubject.set_line_wrap(True)
		labelSubject.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
		labelSubject.set_label("""<span size='x-large'><b>{0}
<i>{1}</i></b> </span>""".format(fa(af.get_tag("artist")), ft(af.get_tag("title"))))
		labelSubject.set_margin_start(0)
		labelSubject.set_margin_end(0)
		labelSubject.set_margin_top(10)
		labelSubject.set_margin_bottom(10)
		hboxSubject.pack_start(labelSubject, False, True, 20)
		labelSubject.show()
	
		# Box per copertina e tag
		hboxDisc = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
		hboxDisc.set_homogeneous(False)
		self.dlg.get_content_area().pack_start(hboxDisc, False, True, 0)
		hboxDisc.show()

		labelSpazio = Gtk.Label(label="")
		labelSpazio.set_use_markup(True)
		labelSpazio.set_justify(Gtk.Justification.LEFT)
		labelSpazio.set_xalign(0)
		labelSpazio.set_halign(Gtk.Align.START)
		hboxDisc.pack_start(labelSpazio, False, True, 10)
		labelSpazio.show()

		# Copertina (se esiste nel file e se è installato il modulo PIL)
		imgCover = Gtk.Image()
		if af.get_tag("cover") and IMAGE:
			covers = []
			if isinstance(af.get_tag("cover"), list):
				for cov in af.get_tag("cover"):
					covers.append(cov)
			else:
				covers.append(af.get_tag("cover"))
			covers_file = []
			imgCovers = []
			print(range(len(covers)))
			for i in range(len(covers)):
				print(i)
				covers_file.append(open(XACHOME + "/cover" + str(i) + ".jpg", "wb"))
				covers_file[i].write(covers[i])
				covers_file[i].close()
				img = Image.open(XACHOME + "/cover" + str(i) + ".jpg")
				new_size = 100, 100
				img.convert("RGB").resize(new_size, Image.LANCZOS).save(XACHOME + "/cover_resized" + str(i) + ".jpg", "JPEG")
				imgres = Image.open(XACHOME + "/cover_resized" + str(i) + ".jpg")
				imgCovers.append(Gtk.Image())
				imgCovers[i].set_from_file(imgres.filename)
				hboxDisc.pack_start(imgCovers[i], False, True, 5)
				imgCovers[i].show()
				try:
					os.remove(XACHOME + "/cover" + str(i) + ".jpg")
					os.remove(XACHOME + "/cover_resized" + str(i) + ".jpg")
				except: pass
		else:
			imgCover.set_from_icon_name("dialog-information", Gtk.IconSize.DIALOG)
			hboxDisc.pack_start(imgCover, False, True, 20)
			imgCover.show()

		# Tag
		vboxDisc = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
		vboxDisc.set_homogeneous(False)
		hboxDisc.pack_start(vboxDisc, False, True, 10)
		vboxDisc.set_spacing(5)
		vboxDisc.show()

		hboxAlbum = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
		hboxAlbum.set_homogeneous(False)
		vboxDisc.pack_start(hboxAlbum, False, True, 0)
		hboxAlbum.show()
		labelAlbum = Gtk.Label(label="""<span size='small'>Album:   <i>{0}</i> </span>""".format(fl(af.get_tag("album"))))
		labelAlbum.set_use_markup(True)
		labelAlbum.set_justify(Gtk.Justification.LEFT)
		labelAlbum.set_xalign(0)
		labelAlbum.set_halign(Gtk.Align.START)
		labelAlbum.set_line_wrap(True)
		labelAlbum.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
		hboxAlbum.pack_start(labelAlbum, False, True, 0)
		labelAlbum.show()

		if af.get_tag("disc_number") and len(str(af.get_tag("disc_number"))) > 0:
			hboxDiscNumber = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxDiscNumber.set_homogeneous(False)
			vboxDisc.pack_start(hboxDiscNumber, False, True, 0)
			hboxDiscNumber.show()
			labelDiscNumber = Gtk.Label(label="""<span size='small'>Disc:   {0} </span>""".format(af.get_tag("disc_number")))
			labelDiscNumber.set_use_markup(True)
			labelDiscNumber.set_justify(Gtk.Justification.LEFT)
			labelDiscNumber.set_xalign(0)
			labelDiscNumber.set_halign(Gtk.Align.START)
			labelDiscNumber.set_line_wrap(True)
			labelDiscNumber.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxDiscNumber.pack_start(labelDiscNumber, False, True, 0)
			labelDiscNumber.show()

		if af.get_tag("track_number")and len(str(af.get_tag("track_number"))) > 0:
			hboxTrackNumber = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxTrackNumber.set_homogeneous(False)
			vboxDisc.pack_start(hboxTrackNumber, False, True, 0)
			hboxTrackNumber.show()
			if len(af.get_tag("track_count")) > 0:
				labelTrackNumber = Gtk.Label(label="""<span size='small'>Track number:   {0}/{1} </span>""".format(af.get_tag("track_number"), af.get_tag("track_count")))
			else:
				labelTrackNumber = Gtk.Label(label="""<span size='small'>Track number:   {0} </span>""".format(af.get_tag("track_number")))
			labelTrackNumber.set_use_markup(True)
			labelTrackNumber.set_justify(Gtk.Justification.LEFT)
			labelTrackNumber.set_xalign(0)
			labelTrackNumber.set_halign(Gtk.Align.START)
			labelTrackNumber.set_line_wrap(True)
			labelTrackNumber.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxTrackNumber.pack_start(labelTrackNumber, False, True, 0)
			labelTrackNumber.show()

		hboxYear = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
		hboxYear.set_homogeneous(False)
		vboxDisc.pack_start(hboxYear, False, True, 0)
		hboxYear.show()
		labelYear = Gtk.Label(label="""<span size='small'>Year:   {0} </span>""".format(fy(af.get_tag("year"))))
		labelYear.set_use_markup(True)
		labelYear.set_justify(Gtk.Justification.LEFT)
		labelYear.set_xalign(0)
		labelYear.set_halign(Gtk.Align.START)
		labelYear.set_line_wrap(True)
		labelYear.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
		hboxYear.pack_start(labelYear, False, True, 0)
		labelYear.show()

		hboxGenre = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
		hboxGenre.set_homogeneous(False)
		vboxDisc.pack_start(hboxGenre, False, True, 0)
		hboxGenre.show()
		labelGenre = Gtk.Label(label="""<span size='small'>Genre:   {0} </span>""".format(fg(af.get_tag("genre"))))
		labelGenre.set_use_markup(True)
		labelGenre.set_justify(Gtk.Justification.LEFT)
		labelGenre.set_xalign(0)
		labelGenre.set_halign(Gtk.Align.START)
		labelGenre.set_line_wrap(True)
		labelGenre.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
		hboxGenre.pack_start(labelGenre, False, True, 0)
		labelGenre.show()

		if af.get_tag("composer") and len(af.get_tag("composer")) > 0:
			hboxComposer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxComposer.set_homogeneous(False)
			vboxDisc.pack_start(hboxComposer, False, True, 0)
			hboxComposer.show()
			labelComposer = Gtk.Label(label="""<span size='small'>Composer:   {0} </span>""".format(af.get_tag("composer")))
			labelComposer.set_use_markup(True)
			labelComposer.set_justify(Gtk.Justification.LEFT)
			labelComposer.set_xalign(0)
			labelComposer.set_halign(Gtk.Align.START)
			labelComposer.set_line_wrap(True)
			labelComposer.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxComposer.pack_start(labelComposer, False, True, 0)
			labelComposer.show()

		if af.get_tag("album_artist") and len(af.get_tag("album_artist")) > 0:
			hboxAlbumArtist = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxAlbumArtist.set_homogeneous(False)
			vboxDisc.pack_start(hboxAlbumArtist, False, True, 0)
			hboxAlbumArtist.show()
			labelAlbumArtist = Gtk.Label(label="""<span size='small'>Album artist:   {0} </span>""".format(af.get_tag("album_artist")))
			labelAlbumArtist.set_use_markup(True)
			labelAlbumArtist.set_justify(Gtk.Justification.LEFT)
			labelAlbumArtist.set_xalign(0)
			labelAlbumArtist.set_halign(Gtk.Align.START)
			labelAlbumArtist.set_line_wrap(True)
			labelAlbumArtist.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxAlbumArtist.pack_start(labelAlbumArtist, False, True, 0)
			labelAlbumArtist.show()

		if af.get_tag("comment") and len(af.get_tag("comment")) > 0:
			hboxComment = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxComment.set_homogeneous(False)
			vboxDisc.pack_start(hboxComment, False, True, 0)
			hboxComment.show()
			labelComment = Gtk.Label(label="""<span size='small'>Comment:   {0} </span>""".format(af.get_tag("comment")))
			labelComment.set_use_markup(True)
			labelComment.set_justify(Gtk.Justification.LEFT)
			labelComment.set_xalign(0)
			labelComment.set_halign(Gtk.Align.START)
			labelComment.set_line_wrap(True)
			labelComment.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxComment.pack_start(labelComment, False, True, 0)
			labelComment.show()

		# Dati sul file (posizione e dimensione)
		hboxLocation = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
		hboxLocation.set_homogeneous(False)
		self.dlg.get_content_area().pack_start(hboxLocation, False, True, 0)
		hboxLocation.show()
		labelLocation = Gtk.Label(label="""<b>Location</b>""")
		labelLocation.set_use_markup(True)
		labelLocation.set_margin_start(0)
		labelLocation.set_margin_end(0)
		labelLocation.set_margin_top(5)
		labelLocation.set_margin_bottom(5)
		labelLocation.set_justify(Gtk.Justification.LEFT)
		labelLocation.set_xalign(0)
		labelLocation.set_halign(Gtk.Align.START)
		hboxLocation.pack_start(labelLocation, False, True, 20)
		labelLocation.show()

		if af.get_filename() and len(af.get_filename()) > 0:
			hboxFilename = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxFilename.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxFilename, False, True, 0)
			hboxFilename.show()
			labelFilename = Gtk.Label(label="""<span size='small'>File name:   {0} </span>""".format(af.get_filename()))
			labelFilename.set_use_markup(True)
			labelFilename.set_justify(Gtk.Justification.LEFT)
			labelFilename.set_xalign(0)
			labelFilename.set_halign(Gtk.Align.START)
			labelFilename.set_line_wrap(True)
			labelFilename.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxFilename.pack_start(labelFilename, False, True, 20)
			labelFilename.show()

		if af.get_foldername() and len(af.get_foldername()) > 0:
			hboxFoldername = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxFoldername.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxFoldername, False, True, 0)
			hboxFoldername.show()
			labelFoldername = Gtk.Label(label="""<span size='small'>Folder name:   {0} </span>""".format(af.get_foldername()))
			labelFoldername.set_use_markup(True)
			labelFoldername.set_justify(Gtk.Justification.LEFT)
			labelFoldername.set_xalign(0)
			labelFoldername.set_halign(Gtk.Align.START)
			labelFoldername.set_line_wrap(True)
			labelFoldername.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxFoldername.pack_start(labelFoldername, False, True, 20)
			labelFoldername.show()

		'''if len(af.get_filepath()) > 0:
			hboxFilepath = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxFilepath.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxFilepath, expand=False)
			hboxFilepath.show()
			labelFilepath = Gtk.Label(label="""<span size='small'>File path:   {0} </span>""".format(af.get_filepath()))
			labelFilepath.set_use_markup(True)
			labelFilepath.set_justify(Gtk.Justification.LEFT)
			labelFilepath.set_xalign(0)
			labelFilepath.set_halign(Gtk.Align.START)
			hboxFilepath.pack_start(labelFilepath, expand=False, padding=20)
			labelFilepath.show()'''

		if af.get_filesize() and af.get_filesize() > 0:
			hboxFilesize = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxFilesize.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxFilesize, False, True, 0)
			hboxFilesize.show()
			labelFilesize = Gtk.Label(label="""<span size='small'>File size:   %0.2f MB (%0.0f bytes) </span>""" %(float(af.get_filesize())/1048576, af.get_filesize()))
			labelFilesize.set_use_markup(True)
			labelFilesize.set_justify(Gtk.Justification.LEFT)
			labelFilesize.set_xalign(0)
			labelFilesize.set_halign(Gtk.Align.START)
			labelFilesize.set_line_wrap(True)
			labelFilesize.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxFilesize.pack_start(labelFilesize, False, True, 20)
			labelFilesize.show()

		if af.get_mime_type() and  len(af.get_mime_type())> 0:
			hboxMime = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxMime.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxMime, False, True, 0)
			hboxMime.show()
			labelMine = Gtk.Label(label="""<span size='small'>File type:   %s </span>""" %(af.get_mime_type()))
			labelMine.set_use_markup(True)
			labelMine.set_justify(Gtk.Justification.LEFT)
			labelMine.set_xalign(0)
			labelMine.set_halign(Gtk.Align.START)
			labelMine.set_line_wrap(True)
			labelMine.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxMime.pack_start(labelMine, False, True, 20)
			labelMine.show()

		# Dati sull'audio
		hboxAudio = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
		hboxAudio.set_homogeneous(False)
		self.dlg.get_content_area().pack_start(hboxAudio, False, True, 0)
		hboxAudio.show()
		if af.get_video_codec() and len(af.get_video_codec()) > 0:
			labelAudio = Gtk.Label(label="""<b>Audio/Video</b>""")
		else:
			labelAudio = Gtk.Label(label="""<b>Audio</b>""")
		labelAudio.set_use_markup(True)
		labelAudio.set_margin_start(0)
		labelAudio.set_margin_end(0)
		labelAudio.set_margin_top(5)
		labelAudio.set_margin_bottom(5)
		labelAudio.set_justify(Gtk.Justification.LEFT)
		labelAudio.set_xalign(0)
		labelAudio.set_halign(Gtk.Align.START)
		hboxAudio.pack_start(labelAudio, False, True, 20)
		labelAudio.show()

		# Durata
		if af.get_duration() and af.get_duration() > 0:
			hboxDuration = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxDuration.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxDuration, False, True, 0)
			hboxDuration.show()
			labelDuration = Gtk.Label(label="""<span size='small'>Duration:   %s (%0.2f s) </span>""" %(af.get_duration_mm_ss(), af.get_duration()))
			labelDuration.set_use_markup(True)
			labelDuration.set_justify(Gtk.Justification.LEFT)
			labelDuration.set_xalign(0)
			labelDuration.set_halign(Gtk.Align.START)
			labelDuration.set_line_wrap(True)
			labelDuration.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxDuration.pack_start(labelDuration, False, True, 20)
			labelDuration.show()

		# Codec
		if af.get_audio_codec() and len(af.get_audio_codec()) > 0:
			hboxCodec = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxCodec.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxCodec, False, True, 0)
			hboxCodec.show()
			labelCodec = Gtk.Label(label="""<span size='small'>Codec:   %s</span>""" %(af.get_audio_codec()))
			labelCodec.set_use_markup(True)
			labelCodec.set_justify(Gtk.Justification.LEFT)
			labelCodec.set_xalign(0)
			labelCodec.set_halign(Gtk.Align.START)
			labelCodec.set_line_wrap(True)
			labelCodec.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxCodec.pack_start(labelCodec, False, True, 20)
			labelCodec.show()

		# Eventuale codec video
		if af.get_video_codec() and len(af.get_video_codec()) > 0:
			hboxVideoCodec = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxVideoCodec.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxVideoCodec, False, True, 0)
			hboxVideoCodec.show()
			labelVideoCodec = Gtk.Label(label="""<span size='small'>Video codec:   %s</span>""" %(af.get_video_codec()))
			labelVideoCodec.set_use_markup(True)
			labelVideoCodec.set_justify(Gtk.Justification.LEFT)
			labelVideoCodec.set_xalign(0)
			labelVideoCodec.set_halign(Gtk.Align.START)
			labelVideoCodec.set_line_wrap(True)
			labelVideoCodec.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxVideoCodec.pack_start(labelVideoCodec, False, True, 20)
			labelVideoCodec.show()

		# Container
		if af.get_container() and len(af.get_container()) > 0 and not af.get_container() == "Tag ID3":
			hboxContainer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxContainer.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxContainer, False, True, 0)
			hboxContainer.show()
			labelContainer = Gtk.Label(label="""<span size='small'>Container:   %s</span>""" %(af.get_container()))
			labelContainer.set_use_markup(True)
			labelContainer.set_justify(Gtk.Justification.LEFT)
			labelContainer.set_xalign(0)
			labelContainer.set_halign(Gtk.Align.START)
			labelContainer.set_line_wrap(True)
			labelContainer.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxContainer.pack_start(labelContainer, False, True, 20)
			labelContainer.show()

		# Encoder
		# Se l'encoder non e' ricavabile si scrive "unknown" (non per i file wav/PCM, che non hanno encoder)
		if af.get_encoder() and len(af.get_encoder()) > 0:
			encoder_text = str(af.get_encoder())
		elif af.get_mime_type() != "audio/x-wav":
			encoder_text = "unknown"
		else:
			encoder_text = ""
		if encoder_text:
			hboxEncoder = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxEncoder.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxEncoder, False, True, 0)
			hboxEncoder.show()
			labelEncoder = Gtk.Label(label="""<span size='small'>Encoder:   %s</span>""" %(GLib.markup_escape_text(encoder_text)))
			labelEncoder.set_use_markup(True)
			labelEncoder.set_justify(Gtk.Justification.LEFT)
			labelEncoder.set_xalign(0)
			labelEncoder.set_halign(Gtk.Align.START)
			labelEncoder.set_line_wrap(True)
			labelEncoder.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxEncoder.pack_start(labelEncoder, False, True, 20)
			labelEncoder.show()

		# Bitrate
		if af.get_bitrate() and af.get_bitrate() > 0:
			hboxBitrate = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxBitrate.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxBitrate, False, True, 0)
			hboxBitrate.show()
			mode = af.get_bitrate_mode()
			mode_text = " (%s)" % mode if mode in ("CBR", "VBR", "ABR") else ""
			labelBitrate = Gtk.Label(label="""<span size='small'>Bitrate:   %s kbit/s%s </span>""" %(int(round(af.get_bitrate() / 1000)), mode_text))
			labelBitrate.set_use_markup(True)
			labelBitrate.set_justify(Gtk.Justification.LEFT)
			labelBitrate.set_xalign(0)
			labelBitrate.set_halign(Gtk.Align.START)
			labelBitrate.set_line_wrap(True)
			labelBitrate.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxBitrate.pack_start(labelBitrate, False, True, 20)
			labelBitrate.show()

		# Canali
		if af.get_num_channels() and af.get_num_channels() > 0:
			hboxChannels = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxChannels.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxChannels, False, True, 0)
			hboxChannels.show()
			if af.get_channel_mode() and len(af.get_channel_mode()) > 0:
				labelChannels = Gtk.Label(label="""<span size='small'>Channels:   %s (%s)</span>""" %(af.get_num_channels(), af.get_channel_mode()))
			else:
				labelChannels = Gtk.Label(label="""<span size='small'>Channels:   %s </span>""" %(af.get_num_channels()))
			labelChannels.set_use_markup(True)
			labelChannels.set_justify(Gtk.Justification.LEFT)
			labelChannels.set_xalign(0)
			labelChannels.set_halign(Gtk.Align.START)
			labelChannels.set_line_wrap(True)
			labelChannels.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxChannels.pack_start(labelChannels, False, True, 20)
			labelChannels.show()

		# Dimensione del campione
		if af.get_sampwidth_b() and af.get_sampwidth_b() > 0:
			hboxSampleWidth = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxSampleWidth.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxSampleWidth, False, True, 0)
			hboxSampleWidth.show()
			labelSampleWidth = Gtk.Label(label="""<span size='small'>Sample width:   %s bit </span>""" %(af.get_sampwidth_b()))
			labelSampleWidth.set_use_markup(True)
			labelSampleWidth.set_justify(Gtk.Justification.LEFT)
			labelSampleWidth.set_xalign(0)
			labelSampleWidth.set_halign(Gtk.Align.START)
			labelSampleWidth.set_line_wrap(True)
			labelSampleWidth.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxSampleWidth.pack_start(labelSampleWidth, False, True, 20)
			labelSampleWidth.show()

		# Frequenza di campionamento
		if af.get_framerate() and af.get_framerate() > 0:
			hboxSampleRate = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
			hboxSampleRate.set_homogeneous(False)
			self.dlg.get_content_area().pack_start(hboxSampleRate, False, True, 0)
			hboxSampleRate.show()
			labelSampleRate = Gtk.Label(label="""<span size='small'>Sample rate:   %s Hz </span>""" %(af.get_framerate()))
			labelSampleRate.set_use_markup(True)
			labelSampleRate.set_justify(Gtk.Justification.LEFT)
			labelSampleRate.set_xalign(0)
			labelSampleRate.set_halign(Gtk.Align.START)
			labelSampleRate.set_line_wrap(True)
			labelSampleRate.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
			hboxSampleRate.pack_start(labelSampleRate, False, True, 20)
			labelSampleRate.show()
   
	# Attiva e visualizza la finestra di dialogo
	def show(self, *args):

		self.dlg.run()
		self.dlg.destroy()

	# Rimuove i widget dei tag, lasciando la barra dei pulsanti (action area)
	def clear_content(self):

		area = self.dlg.get_content_area()
		# Pulsantiera del dialogo: e' il contenitore del pulsante OK
		action_area = self.cmdOK.get_parent()
		for w in area.get_children():
			# In GTK 3 la pulsantiera puo' essere dentro un contenitore intermedio:
			# si salta il widget che la e' o che la contiene
			if w is action_area or action_area.is_ancestor(w):
				continue
			area.remove(w)

	# Carica i tag del brano successivo
	def on_Next(self, *args):

		self.clear_content()

		model, pathlist = self.mainapp.FileTable.tvSelection.get_selected_rows()
		rowpath = pathlist[0]
		self.mainapp.FileTable.tvSelection.unselect_all()
		it = self.mainapp.FileTable.listStore.get_iter(rowpath)
		root_it = self.mainapp.FileTable.listStore.get_iter_first()
		next_it = self.mainapp.FileTable.listStore.iter_next(it)
		if next_it:
			self.mainapp.FileTable.tvSelection.select_iter(next_it)
		else:
			try:
				self.mainapp.FileTable.tvSelection.select_iter(root_it)
			except:
				pass
		self.load_tags(self.mainapp.Selection(self.mainapp.FileTable)[0])

	# Carica i tag del brano precedente
	def on_Previous(self, *args):

		self.clear_content()

		model, pathlist = self.mainapp.FileTable.tvSelection.get_selected_rows()
		if len(pathlist) > 0:
			rowpath = pathlist[0]
			self.mainapp.FileTable.tvSelection.unselect_all()
			prev_pointer = 0
			prev_it = None
			curr_it = self.mainapp.FileTable.listStore.get_iter(rowpath)
			for af in self.mainapp.audioFileList.filelist:
				if str(af.pointer) == model.get_string_from_iter(curr_it):
					prev_pointer = af.pointer - 1
			if prev_pointer > -1:
				self.mainapp.FileTable.tvSelection.select_all()
				model, pathlist = self.mainapp.FileTable.tvSelection.get_selected_rows()

				if pathlist:
					iterlist = []
					for rowpath in pathlist:
						try:
							iterlist.append(model.get_iter(rowpath))
						except ValueError:
							pass
					for it in iterlist:
						if str(prev_pointer) == model.get_string_from_iter(it):
							prev_it = it
					if prev_it:
						self.mainapp.FileTable.tvSelection.unselect_all()
						self.mainapp.FileTable.tvSelection.select_iter(prev_it)
					else:
						self.mainapp.FileTable.tvSelection.unselect_all()
						self.mainapp.FileTable.tvSelection.select_iter(self.mainapp.FileTable.listStore.get_iter_first())
			else:
				self.mainapp.FileTable.tvSelection.select_iter(self.mainapp.FileTable.listStore.get_iter_first())
		else:
			self.mainapp.FileTable.tvSelection.select_iter(self.mainapp.FileTable.listStore.get_iter_first())

		self.load_tags(self.mainapp.Selection(self.mainapp.FileTable)[0])

	# Chiude e salva tutte le preferenze
	def on_Ok(self, *args):

		self.dlg.destroy()
