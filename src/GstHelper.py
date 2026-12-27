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

"""Funzioni comuni per GStreamer 1.0.

Sostituisce l'uso di pygst/gst 0.10. Inizializza GStreamer una sola volta e
offre un accesso unico a GstPbutils.Discoverer, che rimpiazza i vecchi
TypeFinder/TagFinder/InfoFinder (basati su pipeline e main loop annidati).
"""

import os
import gi
gi.require_version("Gst", "1.0")
gi.require_version("GstPbutils", "1.0")
from gi.repository import Gst, GstPbutils, Gio, GLib

Gst.init(None)

# Timeout per il Discoverer (in nanosecondi)
DISCOVER_TIMEOUT = 10 * Gst.SECOND

_discoverer = None
_cache = {}


def to_gst_uri(uri):
    """Restituisce un URI valido per GStreamer.

    Il programma costruisce gli URI come "file://" + percorso, senza
    codificare spazi e caratteri speciali. GStreamer 1.x pretende URI
    corretti, quindi i percorsi vengono codificati qui.
    """
    if uri.startswith("file://"):
        return Gio.File.new_for_path(uri[7:]).get_uri()
    return uri


def make_element(factory, name=None):
    """Crea un elemento GStreamer o solleva un errore comprensibile."""
    el = Gst.ElementFactory.make(factory, name)
    if el is None:
        raise RuntimeError("GStreamer element '%s' not available. "
                           "Please install the corresponding plugin." % factory)
    return el


def link_many(*elements):
    """Collega in serie gli elementi (equivalente di gst.element_link_many)."""
    for a, b in zip(elements, elements[1:]):
        if not a.link(b):
            raise RuntimeError("Cannot link %s to %s" % (a.get_name(), b.get_name()))


def sample_to_bytes(sample):
    """Converte un Gst.Sample (es. una copertina) in bytes."""
    try:
        buf = sample.get_buffer()
        ok, info = buf.map(Gst.MapFlags.READ)
        if not ok:
            return None
        try:
            return bytes(info.data)
        finally:
            buf.unmap(info)
    except Exception:
        return None


def _date_to_year(value):
    """Ricava l'anno (int) da un Gst.DateTime o da un GLib.Date, o None."""
    try:
        if isinstance(value, Gst.DateTime):
            return value.get_year() if value.has_year() else None
        if isinstance(value, GLib.Date):
            return value.get_year() if value.valid() else None
    except Exception:
        pass
    return None


def taglist_to_dict(taglist):
    """Converte un Gst.TagList in un dizionario Python {nome_tag: valore}.

    Tutti i valori vengono copiati in tipi Python semplici (str, int, float,
    bool, bytes) finche' la TagList e' ancora valida: gli oggetti di GStreamer
    (GLib.Date, Gst.DateTime, Gst.Sample...) puntano alla memoria della
    TagList, che viene liberata appena finisce discover(), e usarli dopo causa
    un errore di segmentazione. Le copertine diventano bytes; le date diventano
    l'anno (int) sotto la stessa chiave (vedi year_from_tags).
    """
    tags = {}
    if taglist is None:
        return tags
    for i in range(taglist.n_tags()):
        name = taglist.nth_tag_name(i)
        if taglist.get_tag_size(name) < 1:
            continue
        try:
            value = taglist.get_value_index(name, 0)
        except Exception:
            continue
        if isinstance(value, Gst.Sample):
            value = sample_to_bytes(value)
            if value is None:
                continue
        elif isinstance(value, (Gst.DateTime, GLib.Date)):
            value = _date_to_year(value)
            if value is None:
                continue
        elif isinstance(value, bool):
            pass
        elif not isinstance(value, (str, int, float, bytes)):
            # Altri tipi di GStreamer: non servono al programma
            continue
        tags[name] = value
    return tags


def year_from_tags(tags):
    """Ricava l'anno dai tag "datetime" o "date". Solleva KeyError se manca."""
    for key in ("datetime", "date"):
        value = tags.get(key)
        if value is None:
            continue
        if not isinstance(value, int):
            value = _date_to_year(value)
        if value and value > 0:
            return value
    raise KeyError("date")


class DiscoverResult:
    """Informazioni su un file/URI ricavate con il Discoverer."""

    def __init__(self):
        self.ok = False
        self.duration = None        # secondi (float) o None
        self.tags = {}
        self.type = None            # nome delle caps di livello superiore
        self.n_channels = None
        self.framerate = None
        self.sampwidth_b = None
        self.bitrate = None
        self.max_bitrate = None     # bit/s: serve a riconoscere i file VBR


def discover(uri):
    """Analizza un URI e restituisce un DiscoverResult (mai None)."""
    global _discoverer

    result = DiscoverResult()
    guri = to_gst_uri(uri)

    # Cache per i file locali (valida finché il file non cambia)
    key = None
    if uri.startswith("file://"):
        try:
            st = os.stat(uri[7:])
            key = (uri, st.st_mtime_ns, st.st_size)
        except OSError:
            pass
        if key in _cache:
            return _cache[key]

    try:
        if _discoverer is None:
            _discoverer = GstPbutils.Discoverer.new(DISCOVER_TIMEOUT)
        info = _discoverer.discover_uri(guri)
    except GLib.Error as err:
        print("Discoverer error: %s" % err.message)
        return result

    if info.get_result() not in (GstPbutils.DiscovererResult.OK,
                                 GstPbutils.DiscovererResult.MISSING_PLUGINS):
        print("Discoverer result: %s" % info.get_result().value_nick)
        return result

    result.ok = True

    duration = info.get_duration()
    if duration and duration > 0:
        result.duration = float(duration) / Gst.SECOND

    result.tags = taglist_to_dict(info.get_tags())

    top = info.get_stream_info()
    if top is not None:
        caps = top.get_caps()
        if caps is not None and caps.get_size() > 0:
            result.type = caps.get_structure(0).get_name()

    audio = info.get_audio_streams()
    if audio:
        a = audio[0]
        result.n_channels = a.get_channels()
        result.framerate = a.get_sample_rate()
        depth = a.get_depth()
        result.sampwidth_b = depth if depth and depth > 0 else None
        result.bitrate = a.get_bitrate() or None
        result.max_bitrate = a.get_max_bitrate() or None

    if key is not None:
        _cache[key] = result
    return result
