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


### Classe che legge i tag da un file audio ###
class TagFinder:

	def __init__(self, uri):
		res = discover(uri)
		self.__taglist = res.tags
		self.__duration = res.duration

	# Restituisce i tag letti (dizionario, vuoto se non ce ne sono)
	def get_tags(self):
		return self.__taglist

	# Restituisce la durata in secondi (None se sconosciuta)
	def get_duration(self):
		return self.__duration
