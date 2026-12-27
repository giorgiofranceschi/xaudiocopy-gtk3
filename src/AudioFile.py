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

import os, string, re, wave, mimetypes, time, sys

try:
	from GstHelper import Gst, year_from_tags
except Exception as e:
	print("Gstreamer 1.0 not available: %s" % e)
	sys.exit(1)

try:
	from mutagen.oggvorbis import OggVorbis
	from mutagen.flac import FLAC
	from mutagen.flac import Picture as FlacPicture
	from mutagen import id3
	from mutagen.id3 import ID3NoHeaderError
	from mutagen.id3 import ID3, TRCK, TIT2, TPE1, TALB, TDRC, TCON, COMM, TPE2, TCOM, TPOS, APIC
	MUTAGEN = True
except:
	print("mutagen not available")
	MUTAGEN = False

from TagFinder import *
from TypeFinder import *
from InfoFinder import *

# Bitrate (kbit/s) e frequenze di campionamento dei frame MPEG audio Layer III
MP3_BITRATES = {
	3: [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320], # MPEG 1
	2: [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160], # MPEG 2
	0: [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]} # MPEG 2.5
MP3_SAMPLE_RATES = {3: [44100, 48000, 32000], 2: [22050, 24000, 16000], 0: [11025, 12000, 8000]}

# Legge l'intestazione di un frame MPEG Layer III a data[i]: restituisce
# (bitrate in bit/s, lunghezza del frame in byte) oppure None se non e' valida.
def mp3_frame_header(data, i):

	if i < 0 or i + 4 > len(data) or data[i] != 0xFF:
		return None
	b1, b2 = data[i + 1], data[i + 2]
	if (b1 & 0xE0) != 0xE0:
		return None
	version = (b1 >> 3) & 3
	layer = (b1 >> 1) & 3
	br_idx = b2 >> 4
	sr_idx = (b2 >> 2) & 3
	# Solo Layer III (layer == 1), versione valida, bitrate e frequenza validi
	if version == 1 or layer != 1 or br_idx in (0, 15) or sr_idx == 3:
		return None
	bitrate = MP3_BITRATES[version][br_idx] * 1000
	rate = MP3_SAMPLE_RATES[version][sr_idx]
	length = (144 if version == 3 else 72) * bitrate // rate + ((b2 >> 1) & 1)
	return bitrate, length


# Scorre i primi frame di un MP3 e restituisce "CBR" se hanno tutti lo stesso bitrate,
# "VBR" se cambia, None se non si riesce a stabilirlo. Serve per i file senza
# intestazione Xing/Info, in cui la modalita' non e' dichiarata. Un frame vale solo se
# subito dopo ne segue un altro valido (cosi' i dati casuali non vengono scambiati per audio).
def scan_mp3_bitrate_mode(path, max_frames=3000, min_frames=50):

	try:
		with open(path, "rb") as fh:
			head = fh.read(10)
			pos = 0
			# Salta il tag ID3v2 iniziale
			if head[:3] == b"ID3" and len(head) == 10:
				size = ((head[6] & 0x7f) << 21) | ((head[7] & 0x7f) << 14) | ((head[8] & 0x7f) << 7) | (head[9] & 0x7f)
				pos = 10 + size + (10 if head[5] & 0x10 else 0)
			fh.seek(pos)
			data = fh.read(4 * 1024 * 1024)
	except OSError:
		return None

	counts = {}
	frames = 0
	i = 0
	n = len(data)
	while i + 4 <= n and frames < max_frames:
		hdr = mp3_frame_header(data, i)
		if hdr is not None:
			bitrate, length = hdr
			nxt = i + length
			if nxt + 4 > n or mp3_frame_header(data, nxt) is not None:
				counts[bitrate] = counts.get(bitrate, 0) + 1
				frames += 1
				i = nxt
				continue
		# Sincronizzazione persa: passa al prossimo possibile inizio di frame
		next_ff = data.find(b"\xff", i + 1)
		if next_ff < 0:
			break
		i = next_ff

	if frames < min_frames:
		return None
	# CBR se (quasi) tutti i frame hanno lo stesso bitrate
	return "CBR" if max(counts.values()) >= 0.99 * frames else "VBR"


# Legge dall'intestazione del file (con mutagen) la modalita' del bitrate e
# l'encoder e il bitrate (per gli MP3 VBR e' la media ricavata dall'intestazione
# Xing/LAME). Restituisce {"mode": "CBR"/"VBR"/"ABR"/None, "encoder": str/None,
# "bitrate": int (bit/s)/None}.
def read_file_encoder_info(path):

	found = {"mode": None, "encoder": None, "bitrate": None}
	if not MUTAGEN:
		return found
	try:
		import mutagen
		mf = mutagen.File(path)
		if mf is None:
			return found
		info = getattr(mf, "info", None)
		tags = getattr(mf, "tags", None)

		# Bitrate medio del file (bit/s)
		bitrate = getattr(info, "bitrate", None)
		if bitrate and bitrate > 0:
			found["bitrate"] = int(bitrate)

		# MP3: modalita' del bitrate (intestazione Xing/Info)
		try:
			from mutagen.mp3 import BitrateMode
			mode = getattr(info, "bitrate_mode", None)
			for label, const in (("CBR", BitrateMode.CBR), ("VBR", BitrateMode.VBR), ("ABR", BitrateMode.ABR)):
				if mode == const:
					found["mode"] = label
		except ImportError:
			pass
		# MP3 senza intestazione Xing/Info: si guardano i frame
		if found["mode"] is None and type(mf).__name__ == "MP3":
			found["mode"] = scan_mp3_bitrate_mode(path)

		# MP3: firma dell'encoder LAME nell'intestazione (es. "LAME 3.100.0+")
		name = (getattr(info, "encoder_info", "") or "").strip()
		settings = (getattr(info, "encoder_settings", "") or "").strip()
		if name:
			found["encoder"] = name + (" (%s)" % settings if settings else "")
			return found

		# Ogg Vorbis, Opus, FLAC: stringa "vendor" dei commenti Vorbis
		vendor = (getattr(tags, "vendor", "") or "").strip()
		if vendor:
			found["encoder"] = vendor
			return found

		# MP4/AAC: etichetta "Encoded by" (©too)
		if tags is not None and hasattr(tags, "get") and not hasattr(tags, "getall"):
			too = tags.get("\xa9too")
			if too:
				found["encoder"] = str(too[0]).strip()
				return found

		# ID3: frame TSSE (software/impostazioni usati per la codifica)
		if tags is not None and hasattr(tags, "getall"):
			for frame in tags.getall("TSSE"):
				text = " ".join(str(t) for t in frame.text).strip()
				if text:
					found["encoder"] = text
					break
	except Exception:
		pass
	return found


# Riconosce un file VBR dai dati di GStreamer: bitrate minimo/massimo (tag) oppure
# bitrate massimo del flusso maggiore di quello medio. Se minimo e massimo coincidono
# il bitrate e' costante. Restituisce "VBR", "CBR" o None.
def guess_bitrate_mode(tag_min, tag_max, bitrate, stream_max):

	MARGIN = 500 # bit/s
	if tag_min and tag_max and tag_min > 0 and tag_max > 0:
		return "VBR" if tag_max - tag_min > MARGIN else "CBR"
	if stream_max and bitrate and stream_max - bitrate > MARGIN:
		return "VBR"
	return None


# Sceglie la stringa dell'encoder: prima quella letta dal file, poi i tag di GStreamer
def choose_encoder(file_encoder, tag_name, tag_version):

	if file_encoder:
		return file_encoder
	if not tag_name:
		return None
	name = str(tag_name).strip()
	if tag_version and str(tag_version) not in name:
		name = "%s %s" % (name, tag_version)
	return name


# Estensioni valide
fileext = (".mp3", ".ogg", ".oga",".m4a", ".wav", ".aac", ".flac", ".ac3", ".ape", ".cda")

# MIME type dei formati audio validi
MIME_WHITE_LIST = (
	"audio/",
	"audio/x-wav",
	"audio/x-mpg",
	"audio/mpeg",
	"audio/ogg",
	"audio/flac",
	"audio/x-raw",
	"audio/x-raw-int",
	"audio/x-raw-float",
	"audio/x-raw",
	"video/",
	"video/x-matroska",
	"video/x-msvideo",
	"video/mp4"
	"application/ogg",
	"application/x-id3",
	"application/x-ape",
	"application/vnd.rn-realmedia",
	"application/x-pn-realaudio",
	"application/x-shockwave-flash",
	"application/x-3gp",
)

# Elenco delle chiavi per il dizionario dei tag
TAGS_KEY = [
	"track_number",
	"title",
	"artist",
	"album",
	"year",
	"genre",
	"comment",
	"album_artist",
	"composer",
	"track_count",
	"disc_number",
	"cover",
	]


### Classe per gestire un file audio ###
class AudioFile:

	# Costruttore della classe
	# Inizializza gli attributi passati come parametro
	# alla creazione dell'istanza
	def __init__(self, uri, pointer=None):

		print("\n==== Istanza di AudioFile ====\n")

		# Puntatore esterno
		self.pointer = pointer

		#Indirizzo da usare per la riproduzione ('gstreamer')
		self.__uri = uri

		# Nome del file con o senza path e path derivati dall'uri
		(self.__folderuri, self.__filename) = os.path.split(self.__uri)
		if self.__folderuri == "cdda:":
			self.__foldername = "Audio CD"
			self.__filepath = self.__uri
		elif ("cdda:" in self.__folderuri) and self.__filename.endswith(".wav"):
			self.__folderuri = "cdda:"
			res = re.compile(r'\d+').findall(self.__filename)
			self.__uri = self.__folderuri + "//" + "%.02d" % (int(res[0]))
			self.__foldername = "Audio CD"
			self.__filename = "Track " + "%.02d" % (int(res[0])) + ".wav"
			self.__filepath = self.__uri
		elif self.__folderuri.startswith("file://"):
			self.__foldername = self.__folderuri[7:]
			self.__filepath = self.__foldername + "/" + self.__filename
		else:
			self.__foldername = self.__folderuri
			self.__filepath = self.__uri

		print("Uri: ", self.__uri)
		print("Folder Uri: ", self.__folderuri)
		print("Folder name: ", self.__foldername)
		print("File name: ", self.__filename)
		print("File path: ", self.__filepath)

		# Inizializza i tag principali
		self.__tags_dict = {
			"track_number" : "",
			"title" : "",
			"artist" : "",
			"album" : "",
			"year" : "",
			"genre" : "",
			"comment" : "",
			"album_artist" : "",
			"composer" : "",
			"track_count": "",
			"disc_number" : "",
			"cover" : None,
			}

		# Inizializza altri attributi
		self.__filesize = None
		# Durata in secondi (float)
		self.__duration = None
		# Durata come stringa "h:mm:ss,mil"
		self.__duration_mm_ss = None
		# Inizio e fine in un CD
		self.__start_time = None
		self.__end_time = None
		# Mime type
		self.__mime_type = None
		# Numero di canali
		self.__n_channels = None
		# Byte per campione
		self.__sampwidth_B = None
		# Bit per campione
		self.__sampwidth_b = None
		# Frequenza di campionamento
		self.__framerate = None
		# Numero di campioni
		self.__n_frames = None
		# Tipo di compressione (none per i file wav)
		self.__comp_type = None
		# Tipo ricavato con gstreamer
		self.__gst_type = None
		# Dizionario con i tag ricavati con gstreamer
		self.__gst_tags = None
		# Formato del contenitore (es. ogg)
		self.__container_format = None
		# Codec audio (es. H.264/AVC Video)
		self.__audio_codec = None
		# Codec video (es. vorbis)
		self.__video_codec = None
		# Bitrate file compressi
		self.__bitrate = None
		# Bitrate nominale file compressi (Vorbis comment)
		self.__nominal_bitrate = None
		# Modalita' del bitrate: "VBR", "ABR" o None (CBR/sconosciuta)
		self.__bitrate_mode = None
		# Stere o join stereo
		self.__channel_mode = None
		# CRC
		self.__has_crc = None
		# Encoder e versione
		self.__encoder = None
		self.__encoder_version = None
		self.__private_frame = None
		# Flac
		self.__extended_comment = None

		# Dimensioni del file
		if os.path.exists(self.__filepath):
			self.__filesize = os.stat(self.__filepath).st_size
		print("self.__filesize: ", self.__filesize)
		# Trova il mimetype del file (usa il modulo "mimetypes")
		# Non funziona con i CD
		self.__mime_type = mimetypes.guess_type(self.__uri)[0]
		print("Mime type: ", self.__mime_type)
		# Dovrebbero già essere stati filtrati in sede di apertura,
		# ma è meglio verificare
		if str(self.__mime_type) in MIME_WHITE_LIST:
			print("Mime type valido")
		else:
			print("Mime type non valido")

		# Trova il tipo di file con gstreamer
		if "cdda:" in self.__folderuri:
			self.__gst_type = "audio/x-raw"
		else:
			typeFinder = TypeFinder(self.__uri)
			self.__gst_type = typeFinder.get_type()
		print("self.__gst_type: ", self.__gst_type)

		# Cerca i tag nel file con gst
		tagFinder = TagFinder(self.__uri)
		self.__gst_tags = tagFinder.get_tags()

		# Ricava la durata del brano in secondi
		self.__duration = tagFinder.get_duration()

		# Bitrate del flusso audio (bit/s): serve se non e' presente tra i tag
		stream_bitrate = None
		stream_max_bitrate = None

		#Inizializza i dati audio SOLO per file wav (usa il modulo "wave")
		if self.__mime_type == "audio/x-wav":
			w = wave.open(self.__filepath)	
			self.__n_channels = w.getnchannels()
			self.__sampwidth_B = w.getsampwidth()
			self.__sampwidth_b = self.__sampwidth_B * 8
			self.__framerate = w.getframerate()
			self.__n_frames = w.getnframes()
			w.close()
			# PCM non compresso: frequenza x canali x bit per campione
			stream_bitrate = self.__framerate * self.__n_channels * self.__sampwidth_b
		else:
			infoFinder = InfoFinder(self.__uri, self.__gst_type)
			info = infoFinder.get_info()
			self.__n_channels = info["n_channels"]
			self.__sampwidth_B = info["sampwidth_B"]
			self.__sampwidth_b = info["sampwidth_b"]
			self.__framerate = info["framerate"]
			self.__n_frames = info["n_frames"]
			stream_bitrate = info.get("bitrate")
			stream_max_bitrate = info.get("max_bitrate")

		print("n_channels: ", self.__n_channels)
		print("sampwidth_B: ",self.__sampwidth_B)
		print("sampwidth_b: ", self.__sampwidth_b)
		print("framerate: ", self.__framerate)
		print("n_frames: ", self.__n_frames)

		# Se gstreamer non è riuscito a calcolare la durata del brano
		if self.__duration == None:
			if self.__mime_type == "audio/x-wav":
			# Altrimenti prova a calcolare la durata per i file wav
				if self.__framerate and self.__n_frames:
					self.__duration = float(float(self.__n_frames)/float(self.__framerate))
					print("Duration from size: ", self.__duration)

		if not (self.__duration == None):
			self.__duration_h = int(self.__duration / 3600)
			self.__duration_m = int(self.__duration / 60) - self.__duration_h * 60
			self.__duration_s = int(self.__duration) - self.__duration_m * 60 - self.__duration_h * 3600
			self.__duration_mil = int(round(1000 * (self.__duration - int(self.__duration))))
			mm_ss = str(self.__duration_m) + ":" + '%(#)02d' %{"#": self.__duration_s} + "." + '%(#)03d' %{"#": self.__duration_mil}
			if not (self.__duration_h == 0):
				self.__duration_mm_ss = str(self.__duration_h) + "h " + mm_ss
			else:
				self.__duration_mm_ss = mm_ss
			print("duration_mm_ss: ", self.__duration_mm_ss)

		# Riempie i tag
		try:
			self.__tags_dict["track_number"] = self.__gst_tags["track-number"]
		except KeyError:
			# Se il tag "track-number" passato da gst è vuoto, cerca di
			# assegnare il numero di traccia se presente nel titolo come "nn" o "n".
			# Utile se i file sono tracce di CD o file nominati come
			# "Track nn.wav" oppure "Track nn.cda" oppure
			# "nn - Artist - Title.*" o simili.
			for ext in fileext:
				if self.__filename.endswith(ext):
					print("self.__filename[-4:]: ", self.__filename[-4:])
					if re.compile(r'\d+' + ext).findall(self.__filepath):
						res = re.compile(r'\d+' + ext).findall(self.__filepath)
						print("res: ", res)
						for e in res:
							print("e: ", e)
							res = re.compile(r'\d+').findall(e)
							for n in res:
								print("n: ", n)
								self.__tags_dict["track_number"] = n
				elif re.compile(r'\d+').findall(self.__filename[0:2]):
					res = re.compile(r'\d+').findall(self.__filename[0:2])
					self.__tags_dict["track_number"] = res[0]
		try:
			# Mette uno zero davanti al numero se manca
			self.__tags_dict["track_number"] = "%.02d" %(self.__tags_dict["track_number"])
		except:
			pass
		try:
			self.__tags_dict["title"] = self.__gst_tags["title"]
		except KeyError: pass
		try:
			self.__tags_dict["artist"] = self.__gst_tags["artist"]
		except KeyError: pass
		try:
			self.__tags_dict["album"] = self.__gst_tags["album"]
		except KeyError: pass
		try:
			self.__tags_dict["year"] = year_from_tags(self.__gst_tags)
		except KeyError: pass
		try:
			self.__tags_dict["genre"] = self.__gst_tags["genre"]
		except KeyError: pass
		try:
			self.__tags_dict["comment"] = self.__gst_tags["comment"]
		except KeyError: pass
		try:
			self.__tags_dict["album_artist"] = self.__gst_tags["album-artist"]
		except KeyError: pass
		try:
			self.__tags_dict["composer"] = self.__gst_tags["composer"]
		except KeyError: pass
		try:
			self.__tags_dict["track_count"] = str(self.__gst_tags["track-count"])
		except KeyError: pass
		try:
			self.__tags_dict["disc_number"] = self.__gst_tags["album-disc-number"]
		except KeyError: pass
		# Cover per mp3
		try:
			self.__tags_dict["cover"] = self.__gst_tags["image"]
		except KeyError: pass
		# Cover per ogg
		try:
			self.__tags_dict["cover"] = self.__gst_tags["preview-image"]
		except KeyError: pass

		# Altre proprietà del brano da gstreamer
		try:
			self.__container_format = self.__gst_tags["container-format"]
		except KeyError: pass
		try:
			self.__audio_codec = self.__gst_tags["audio-codec"]
		except KeyError: pass
		try:
			self.__video_codec = self.__gst_tags["video-codec"]
		except KeyError: pass
		try:
			self.__bitrate = self.__gst_tags["bitrate"]
		except KeyError: pass
		try:
			self.__nominal_bitrate = self.__gst_tags["nominal-bitrate"]
		except KeyError: pass
		# Dati letti dall'intestazione del file (bitrate, modalita' ed encoder)
		file_info = {"mode": None, "encoder": None, "bitrate": None}
		if os.path.isfile(self.__filepath):
			file_info = read_file_encoder_info(self.__filepath)
		# Bitrate: ha la precedenza quello del flusso audio letto da GStreamer, poi
		# quello del tag "bitrate", poi quello nominale; per i file in cui GStreamer
		# non lo fornisce (es. MP3 VBR) si usa quello letto dall'intestazione del file
		self.__bitrate = stream_bitrate or self.__bitrate or self.__nominal_bitrate or file_info["bitrate"]
		# VBR: prima l'intestazione del file (MP3), poi i dati di GStreamer
		self.__bitrate_mode = file_info["mode"]
		if not self.__bitrate_mode:
			self.__bitrate_mode = guess_bitrate_mode(self.__gst_tags.get("minimum-bitrate"),
													 self.__gst_tags.get("maximum-bitrate"),
													 self.__bitrate, stream_max_bitrate)
		try:
			self.__channel_mode = self.__gst_tags["channel-mode"]
		except KeyError: pass
		try:
			self.__has_crc = self.__gst_tags["has-crc"]
		except KeyError: pass
		try:
			self.__encoder = self.__gst_tags["encoder"]
		except KeyError: pass
		try:
			self.__encoder_version = self.__gst_tags["encoder-version"]
		except KeyError: pass
		# Encoder: nome e versione letti dal file, altrimenti dai tag di GStreamer
		self.__encoder = choose_encoder(file_info["encoder"], self.__encoder, self.__encoder_version)
		try:
			self.__private_frame = self.__gst_tags["private-id3v2-frame"]
		except KeyError: pass
		try:
			self.__extended_comment = self.__gst_tags["extended-comment"]
		except KeyError: pass


	# Scrive un tag come elemento del dizionario
	def set_tag(self, key, value):

		try:
			if key in TAGS_KEY:
				self.__tags_dict[key] = value
			else:
				raise KeyError
		except KeyError:
			print("'%s' is an invalid tag." %(key))

	# Restituisce un tag come elemento del dizionario
	def get_tag(self, key):

		try:
			return self.__tags_dict[key]
		except KeyError:
			print("'%s' is not a valid tag." %(key))

	# Scrive i tag passati come dizionario
	def set_tags_as_dict(self, tags_dict):

		try:
			for key in tags_dict:
				if key in TAGS_KEY:
					self.__tags_dict[key] = tags_dict[key]
				else:
					raise KeyError
		except KeyError:
			print("'%s' contains invalid tags." %(tags_dict))

	# Restituisce i tag come dizionario
	def get_tags_as_dict(self):
		return self.__tags_dict

	# Funzioni get/set per i vari attributi
	def get_uri(self):
		if self.__uri:
			return self.__uri

	def set_filename(self, filename):
		self.__filename = filename

	def get_filename(self):
		return self.__filename

	def set_filepath(self, filepath):
		self.__filepath = filepath

	def get_filepath(self):
		return self.__filepath

	def get_foldername(self):
		return self.__foldername

	def get_filesize(self):
		return self.__filesize

	def get_duration(self):
		return self.__duration

	def get_duration_mm_ss(self):
		return self.__duration_mm_ss

	def get_start_time(self):
		return self.__start_time

	def get_end_time(self):
		return self.__end_time

	def get_mime_type(self):
		return self.__mime_type

	def get_num_channels(self):
		return self.__n_channels

	def get_sampwidth_B(self):
		return self.__sampwidth_B

	def get_sampwidth_b(self):
		return self.__sampwidth_b

	def get_framerate(self):
		return self.__framerate

	def get_num_frame(self):
		return self.__n_frames

	def get_type(self):
		return self.__gst_type

	def get_container(self):
		return self.__container_format

	def get_audio_codec(self):
		return self.__audio_codec

	def get_video_codec(self):
		return self.__video_codec

	def get_bitrate(self):
		return self.__bitrate

	def get_channel_mode(self):
		return self.__channel_mode

	def get_has_crc(self):
		return self.__has_crc

	def get_encoder(self):
		return self.__encoder

	def get_bitrate_mode(self):
		return self.__bitrate_mode

	def get_extended_comment(self):
		return self.__extended_comment

	def get_private_frame(self):
		return self.__private_frame

	# Funzione che scrive i tag
	# ID3v1 e v2 per MP3, Vorbis Comment per Vorbis, FLAC Comment per FLAC
	# TODO: aggiungere APEv2, ecc.
	# TODO: aggiungere copertine
	# TODO: aggiungere metodo per ID3v1 senza mutagen
	def write_metadata(self):
		if MUTAGEN:
			if "mpeg" in self.__mime_type and "MP3" in self.__audio_codec:
				# Prima scrive i tag v1 e v2, poi rimuove i v2
				self.write_ID3v2()
				self.remove_ID3v2()
			elif "ogg" in self.__mime_type:
				tags = OggVorbis(self.__filepath)
				tags["tracknumber"] = str(int(self.get_tag("track_number")))
				tags["title"] = str(self.get_tag("title"))
				tags["artist"] = str(self.get_tag("artist"))
				tags["album"] = str(self.get_tag("album"))
				tags["date"] = str(self.get_tag("year"))
				tags["genre"] = str(self.get_tag("genre"))
				tags["comment"] = str(self.get_tag("comment"))
				tags["albumartist"] = str(self.get_tag("album_artist"))
				tags["composer"] = str(self.get_tag("composer"))
				tags["discnumber"] = str(self.get_tag("disc_number"))
				# TODO: Come salvare la copertina in un file Vorbis???
				# Questo non funziona:	
				#tags["coverart"] = [self.get_tag("cover")]
				
				tags.save(self.__filepath)
				
			elif "flac" in self.__mime_type:
				tags = FLAC(self.__filepath)
				tags["tracknumber"] = str(int(self.get_tag("track_number")))
				tags["title"] = str(self.get_tag("title"))
				tags["artist"] = str(self.get_tag("artist"))
				tags["album"] = str(self.get_tag("album"))
				tags["date"] = str(self.get_tag("year"))
				tags["genre"] = str(self.get_tag("genre"))
				tags["comment"] = str(self.get_tag("comment"))
				tags["albumartist"] = str(self.get_tag("album_artist"))
				tags["composer"] = str(self.get_tag("composer"))
				tags["discnumber"] = str(self.get_tag("disc_number"))
				# TODO: Come salvare la copertina in un file FLAC???
				# Questo non funziona:	
				#tags.add_picture(self.get_tag("cover"))
				
				tags.save(self.__filepath)

	# Funzione che scrive i tag ID3v2.4 per gli MP3
	# TODO: opzione per distinguere tra v2.3 e v2.4
	def write_ID3v2(self):
		if MUTAGEN:
			if "mpeg" in self.__mime_type and "MP3" in self.__audio_codec:
				try:
					tags = ID3(self.__filepath)
				except ID3NoHeaderError:
					tags = ID3()

				# Track number
				tags["TRCK"] = TRCK(encoding=3, text=str(self.get_tag("track_number")))
				# Title
				tags["TIT2"] = TIT2(encoding=3, text=str(self.get_tag("title")))
				# Artist
				tags["TPE1"] = TPE1(encoding=3, text=str(self.get_tag("artist")))
				# Album
				tags["TALB"] = TALB(encoding=3, text=str(self.get_tag("album")))
				# Year
				tags["TDRC"] = TDRC(encoding=3, text=str(self.get_tag("year")))
				# Genre
				tags["TCON"] = TCON(encoding=3, text=str(self.get_tag("genre")))
				# Comment
				tags["COMM"] = COMM(encoding=3, lang='eng', desc='desc', text=str(self.get_tag("comment")))
				#tags["COMM"] = COMM(encoding=3, text=str(self.get_tag("comment")))
				# Album artist
				tags["TPE2"] = TPE2(encoding=3, text=str(self.get_tag("album_artist")))
				# Composer 
				tags["TCOM"] = TCOM(encoding=3, text=str(self.get_tag("composer")))
				# Disc number
				tags["TPOS"] = TPOS(encoding=3, text=str(self.get_tag("disc_number")))
				# Cover
				if self.get_tag("cover"):
					tags["APIC"] = APIC(encoding=3, mime='image/jpeg', type=3, desc='Front cover', data=self.get_tag("cover"))
				
				#tags.update_to_v24()
				tags.save(self.__filepath, v1=2)

	# Rimuove tutti i tag
	# TODO: metodo senza mutagen
	def remove_metadata(self):
		if MUTAGEN:
			if "mpeg" in self.__mime_type and "MP3" in self.__audio_codec:
				try:
					tags = ID3(self.__filepath)
				except ID3NoHeaderError:
					return
				tags.delete(self.__filepath, delete_v1=True, delete_v2=True)
			elif "ogg" in self.__mime_type:
				tags = OggVorbis(self.__filepath)
				tags.delete()
			elif "flac" in self.__mime_type:
				tags = FLAC(self.__filepath)
				tags.delete()

	# Rimuove gli ID3v2 agli MP3
	def remove_ID3v2(self):
		if MUTAGEN:
			if "mpeg" in self.__mime_type and "MP3" in self.__audio_codec:
				try:
					tags = ID3(self.__filepath)
				except ID3NoHeaderError:
					return
				tags.delete(self.__filepath, delete_v1=False, delete_v2=True)
	
	# Rimuove gli ID3v1 agli MP3
	def remove_ID3v1(self):
		if MUTAGEN:
			if "mpeg" in self.__mime_type and "MP3" in self.__audio_codec:
				try:
					tags = ID3(self.__filepath)
				except ID3NoHeaderError:
					return
				tags.delete(self.__filepath, delete_v1=True, delete_v2=False)

