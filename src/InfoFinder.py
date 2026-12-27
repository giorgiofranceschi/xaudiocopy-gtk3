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

from GstHelper import discover


### Classe che legge le informazioni audio di un file ###
class InfoFinder:

	def __init__(self, uri, gst_type=None):
		res = discover(uri)
		self.__n_channels = res.n_channels
		self.__framerate = res.framerate
		self.__bitrate = res.bitrate
		self.__max_bitrate = res.max_bitrate
		depth = res.sampwidth_b or 16
		self.__sampwidth_b = depth
		self.__sampwidth_B = depth // 8
		if res.duration and res.framerate:
			self.__n_frames = int(res.duration * res.framerate)
		else:
			self.__n_frames = None

	def get_info(self):
		return {"n_channels": self.__n_channels,
			"sampwidth_B": self.__sampwidth_B,
			"sampwidth_b": self.__sampwidth_b,
			"framerate": self.__framerate,
			"n_frames": self.__n_frames,
			"bitrate": self.__bitrate,
			"max_bitrate": self.__max_bitrate}
