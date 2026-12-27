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

import sys, os
import time
from gi.repository import GLib
from GstHelper import Gst, make_element, to_gst_uri
from AudioFile import *


### Riproduttore di file audio ###
class Player:
	"""La classe accetta come argomento un file audio di classe AudioFile 
	e gli stati "play", "stop", "forward", "rewind", "pause", "carry_on" e il livello del volume."""
	
	# Costruttore della classe
	def __init__(self, audiofile, mainapp):
		
		self.__audiofile = audiofile
		self.__mainapp = mainapp
		self.timer_id = None
		self.duration = 0
		self.duration_str = "00:00"

		self.player = make_element("playbin", "player")
		self.player.set_property("video-sink", make_element("fakesink", "fakesink"))
		bus = self.player.get_bus()
		bus.add_signal_watch()
		bus.connect("message", self.on_message)
		self.bus = bus
		self.player.set_state(Gst.State.READY)
		self.state = "ready"

	def __remove_timer(self):
		if self.timer_id is not None:
			GLib.source_remove(self.timer_id)
			self.timer_id = None
	
	def play(self, audiofile):
		print("PLAYING")
		self.player.set_state(Gst.State.NULL)
		self.player.set_property("uri", to_gst_uri(audiofile.get_uri()))
		self.duration = int((audiofile.get_duration() or 0) * Gst.SECOND)
		self.duration_str = self.convert_ns(self.duration)
		self.player.set_state(Gst.State.PLAYING)
		self.state = "playing"
		# Aggiorna il tempo di riproduzione nel thread principale (niente thread)
		self.__remove_timer()
		if self.__mainapp:
			self.timer_id = GLib.timeout_add(500, self.__mainapp.update_play_time)

	def pause(self):
		print("PAUSE")
		self.player.set_state(Gst.State.PAUSED)
		self.state = "paused"

	def carry_on(self):
		print("CARRY ON")
		try:
			self.player.set_state(Gst.State.PLAYING)
			self.state = "playing"
		except: pass
	
	def stop(self):
		try:
			self.player.set_state(Gst.State.NULL)
			self.state = "ready"
		except: pass
		self.__remove_timer()

	def set_volume(self, value):
		if value <= 1:
			self.player.set_property("volume", value)

	def get_position(self):
		"""Posizione in ns, oppure None se la query fallisce."""
		ok, pos = self.player.query_position(Gst.Format.TIME)
		return pos if ok else None

	def forward(self):
		position_ns = self.get_position()
		if position_ns is None:
			return
		if (position_ns + (5 * Gst.SECOND)) > self.duration:
			seek_ns = position_ns
		else:
			seek_ns = position_ns + (5 * Gst.SECOND)
		self.player.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH, seek_ns)

	def rewind(self):
		position_ns = self.get_position()
		if position_ns is None:
			return
		if position_ns > (5 * Gst.SECOND):
			seek_ns = position_ns - (5 * Gst.SECOND)
		else:
			seek_ns = 0
		self.player.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH, seek_ns)

	def change_position(self, pos):
		seek_ns = int(float(pos) * float(self.duration))
		self.player.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH, seek_ns)

	def on_message(self, bus, message):
		
		t = message.type

		if t == Gst.MessageType.EOS:
			print("FINITO")
			self.player.set_state(Gst.State.NULL)
			self.state = "ready"
			self.__remove_timer()
			
		elif t == Gst.MessageType.ERROR:
			self.player.set_state(Gst.State.NULL)
			err, debug = message.parse_error()
			print("Error: %s" % err.message, debug)
			self.state = "ready"
			self.__remove_timer()

	def convert_ns(self, t):
		s, ns = divmod(int(t), Gst.SECOND)
		m, s = divmod(s, 60)

		if m < 60:
			return "%02i:%02i" %(m, s)
		else:
			h, m = divmod(m, 60)
			return "%i:%02i:%02i" %(h, m, s)
