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
import shutil
import subprocess
import tempfile
import time
import glob


def is_available():
	"""True se cdparanoia e' installato."""
	return shutil.which("cdparanoia") is not None


### Estrazione delle tracce di un CD audio in file WAV ###
# Sostituisce morituri (non piu' mantenuto e solo per Python 2).
def rip_cd(output_dir, device=None, progress=None):
	"""Estrae tutte le tracce in output_dir come "NN.wav" (NN = numero di traccia).

	progress: funzione opzionale chiamata con il numero di tracce gia' avviate.
	Solleva RuntimeError se l'estrazione fallisce.
	Restituisce la lista dei file creati.
	"""
	exe = shutil.which("cdparanoia")
	if not exe:
		raise RuntimeError("cdparanoia is not available")

	cmd = [exe, "-B", "-q"]
	if device:
		cmd += ["-d", device]

	with tempfile.TemporaryFile() as errfile:
		proc = subprocess.Popen(cmd, cwd=output_dir, stdout=subprocess.DEVNULL, stderr=errfile)
		while proc.poll() is None:
			if progress:
				progress(len(glob.glob(os.path.join(output_dir, "track*.cdda.wav"))))
			time.sleep(0.2)
		if proc.returncode != 0:
			errfile.seek(0)
			msg = errfile.read().decode("utf-8", errors="replace").strip()
			raise RuntimeError(msg or "cdparanoia failed (exit code %d)" % proc.returncode)

	# trackNN.cdda.wav -> NN.wav
	files = []
	for f in sorted(glob.glob(os.path.join(output_dir, "track*.cdda.wav"))):
		number = os.path.basename(f)[len("track"):len("track") + 2]
		dest = os.path.join(output_dir, number + ".wav")
		os.rename(f, dest)
		files.append(dest)
	if not files:
		raise RuntimeError("No tracks were extracted")
	return files
