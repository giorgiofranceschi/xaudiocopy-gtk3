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

import re
import urllib.parse
import urllib.request

try:
    import discid
except ImportError:
    discid = None

from Preferences import VERSION

# FreeDB e' stato chiuso nel 2020; GnuDB e' il suo successore compatibile
CDDB_URL = "http://gnudb.gnudb.org/~cddb/cddb.cgi"
CDDB_TIMEOUT = 15

NO_MATCH = {"disc_id": "", "category": "", "title": ""}


def _digit_sum(n):
    return sum(int(d) for d in str(n))


### Classe per leggere i dati del CD da GnuDB/FreeDB (protocollo CDDB su HTTP)
class CDDBReader():

    # Costruttore della classe
    def __init__(self):

        self.error = None
        self.is_audio_cd = False
        self.song_list = []
        if discid is None:
            raise ImportError("python-discid not available")

        try:
            disc = discid.read()
        except (discid.DiscError, OSError) as err:
            print("No CD", err)
            raise
        self.is_audio_cd = True

        # Calcolo del disc id CDDB dalla TOC (gli offset includono i 150 frame di pregap)
        offsets = [t.offset for t in disc.tracks]
        leadout = disc.sectors
        n = sum(_digit_sum(o // 75) for o in offsets)
        total = leadout // 75 - offsets[0] // 75
        cddb_id = ((n % 255) << 24) | (total << 8) | len(offsets)
        # Stesso formato della vecchia DiscID.disc_id():
        # [id, numero tracce, offset di ogni traccia..., durata totale in secondi]
        self.disc_id = [cddb_id, len(offsets)] + offsets + [leadout // 75]
        print("disc_id: ", self.disc_id)

        try:
            self.query_status, self.query_info = self.__query()
            print("query_status: ", self.query_status)
            print("query_info: ", self.query_info)
        except Exception as err:
            print("CDDB query error: ", err)
            self.query_status = 409
            self.query_info = dict(NO_MATCH)

    def __request(self, cmd):
        params = urllib.parse.urlencode({
            "cmd": cmd,
            "hello": "user localhost xaudiocopy " + VERSION,
            "proto": "6"})
        with urllib.request.urlopen(CDDB_URL + "?" + params, timeout=CDDB_TIMEOUT) as resp:
            text = resp.read().decode("utf-8", errors="replace")
        return text.splitlines()

    def __query(self):
        d = self.disc_id
        cmd = "cddb query %08x %d %s %d" % (
            d[0], d[1], " ".join(str(o) for o in d[2:2 + d[1]]), d[-1])
        lines = self.__request(cmd)
        if not lines:
            return 409, dict(NO_MATCH)
        status = int(lines[0][:3])

        def parse(line):
            category, disc_id, title = line.split(" ", 2)
            return {"category": category, "disc_id": disc_id, "title": title}

        if status == 200:
            return status, parse(lines[0][4:])
        if status in (210, 211):
            found = [parse(l) for l in lines[1:] if l.strip() and l.strip() != "."]
            if found:
                return status, found
        return 409, dict(NO_MATCH)

    def get_CDDB_tag(self, query_status, query_info):
        print("QUERY INFO: ", query_info)
        if not self.is_audio_cd:
            return

        if isinstance(query_info, list):
            query_info = query_info[0]
        lines = self.__request("cddb read %s %s" % (query_info["category"], query_info["disc_id"]))
        read_status = int(lines[0][:3]) if lines else 0
        read_info = {}
        for line in lines[1:]:
            if line.strip() == ".":
                break
            if "=" in line and not line.startswith("#"):
                key, value = line.split("=", 1)
                # I titoli lunghi possono essere spezzati su piu' righe con la stessa chiave
                read_info[key] = read_info.get(key, "") + value.rstrip("\r")
        print("read status: ", read_status)
        print("read info: ", read_info)

        self.song_list = []
        if query_status in [200, 210, 211] and read_status == 210:
            self.cddb_disc_id_b10 = self.disc_id[0]
            self.cddb_disc_id_b16 = query_info["disc_id"]
            self.total_tracks = self.disc_id[1]

            for i in range(self.disc_id[1]):
                title = read_info.get("TTITLE" + str(i), "")
                frame = self.disc_id[i + 2]
                self.song_list.append({"track_number": i + 1, "title": title, "num_frame": frame})
            print("Song_list: ", self.song_list)

            disc_title = read_info.get("DTITLE") or query_info["title"]
            if " / " in disc_title:
                self.artist, self.album = disc_title.split(" / ", 1)
            else:
                self.artist = self.album = disc_title
            if "," in self.artist:
                parts = self.artist.split(", ")
                if len(parts) == 2:
                    self.artist = parts[1].title() + " " + parts[0].title()
            self.disc_len = self.disc_id[2 + self.disc_id[1]]
            self.year = read_info.get("DYEAR", "")
            self.cddb_genre = read_info.get("DGENRE") or query_info["category"]
        else:
            self.error = read_status
