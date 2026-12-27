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

import os, time
from GstHelper import Gst, make_element, link_many


### Pipeline per convertire i file audio ###
class Pipeline:

	def __init__(self, input_path, format, mode, qual, bitrate, output_path):

		self.finished = False
		self.error = None
		self.duration = None
		self.pipe = None

		if not os.path.exists(input_path):
			print("Track not found")
			self.error = "Track not found"
			self.finished = True
			return

		try:
			self.__build(input_path, format, mode, qual, bitrate, output_path)
		except Exception as e:
			print("Pipeline error: %s" % e)
			self.error = str(e)
			self.finished = True
			if self.pipe:
				self.pipe.set_state(Gst.State.NULL)

	def __build(self, input_path, format, mode, qual, bitrate, output_path):

		self.pipe = Gst.Pipeline.new("pipe")

		# File sorgente e decoder (decodebin2 -> decodebin)
		source = make_element("filesrc", "file-source")
		source.set_property("location", input_path)
		decoder = make_element("decodebin", "decoder")
		decoder.connect("pad-added", self.on_pad)
		self.pipe.add(source)
		self.pipe.add(decoder)
		link_many(source, decoder)

		# Audioconverter
		self.converter = make_element("audioconvert", "converter")
		chain = [self.converter]

		if format == "wav":
			# Formato grezzo a 16 bit
			capsfilter = make_element("capsfilter", "filter")
			capsfilter.set_property("caps", Gst.Caps.from_string("audio/x-raw, format=S16LE"))
			chain += [capsfilter, make_element("wavenc", "wavencoder")]
		elif format == "ogg":
			encoder = make_element("vorbisenc", "vorbisencoder")
			encoder.set_property("quality", float(qual) / 10)
			chain += [encoder, make_element("oggmux", "muxer")]
		elif format == "mp3":
			encoder = make_element("lamemp3enc", "lameencoder")
			if mode == "CBR":
				Gst.util_set_object_arg(encoder, "target", "bitrate")
				encoder.set_property("bitrate", int(bitrate))
				encoder.set_property("cbr", True)
			elif mode == "ABR":
				Gst.util_set_object_arg(encoder, "target", "bitrate")
				encoder.set_property("bitrate", int(bitrate))
			elif mode == "VBR":
				Gst.util_set_object_arg(encoder, "target", "quality")
				encoder.set_property("quality", float(qual))
			chain.append(encoder)
			# L'header Xing e' facoltativo: se il plugin manca si prosegue senza
			xing = Gst.ElementFactory.make("xingmux", "xingmuxer")
			if xing is not None:
				chain.append(xing)
		elif format == "flac":
			encoder = make_element("flacenc", "flacencoder")
			Gst.util_set_object_arg(encoder, "quality", str(qual))
			chain.append(encoder)
		else:
			raise RuntimeError("Unsupported output format: %s" % format)

		# File risultato
		dest = make_element("filesink", "file-dest")
		dest.set_property("location", output_path + "." + format)
		chain.append(dest)
		print(dest.get_property("location"))

		for el in chain:
			self.pipe.add(el)
		link_many(*chain)

		self.bus = self.pipe.get_bus()

		# Esegue la pipeline
		if self.pipe.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
			raise RuntimeError("Cannot start the pipeline")

		# Durata della pipeline (disponibile solo dopo il preroll)
		for i in range(200):
			ok, dur = self.pipe.query_duration(Gst.Format.TIME)
			if ok and dur > 0:
				self.duration = dur
				break
			self.poll(0.02)
			if self.finished:
				break
		print("DURATION", self.duration)

	# Evento "pad-added" di decodebin
	def on_pad(self, dbin, pad):

		sinkpad = self.converter.get_static_pad("sink")
		if sinkpad.is_linked():
			return
		caps = pad.get_current_caps() or pad.query_caps(None)
		if caps.get_size() > 0 and not caps.get_structure(0).get_name().startswith("audio/"):
			return
		pad.link(sinkpad)

	# Legge il bus per al massimo "timeout" secondi e gestisce fine/errore
	def poll(self, timeout=0.1):

		if self.finished or not self.pipe:
			return
		msg = self.bus.timed_pop_filtered(int(timeout * Gst.SECOND),
				Gst.MessageType.EOS | Gst.MessageType.ERROR)
		if msg is None:
			return
		if msg.type == Gst.MessageType.ERROR:
			err, debug = msg.parse_error()
			self.error = err.message
			print("Error: %s" % err.message, debug)
		self.pipe.set_state(Gst.State.NULL)
		self.finished = True

	# Avanzamento da 0 a 1
	def progress(self):

		if self.finished:
			return 1.0
		if not self.duration:
			return 0.0
		ok, pos = self.pipe.query_position(Gst.Format.TIME)
		if not ok:
			return 0.0
		perc = float(pos) / self.duration
		return perc if perc <= 1 else 0.0
