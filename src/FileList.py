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
import unicodedata

from AudioFile import *


# Chiavi di ordinamento dei brani

def _text_key(value):
    """Testo senza maiuscole e accenti; i valori vuoti vanno in fondo."""
    text = unicodedata.normalize("NFKD", str(value or "")).casefold()
    text = "".join(c for c in text if not unicodedata.combining(c)).strip()
    return (text == "", text)

def _number_key(value, missing):
    """Primo numero di un tag come "7", "07" o "7/12"; se manca vale 'missing'."""
    match = re.match(r"\s*(\d+)", str(value or ""))
    return int(match.group(1)) if match else missing

def _natural_key(text):
    """Ordine "naturale" dei nomi di file: 2 prima di 10."""
    parts = re.split(r"(\d+)", str(text or ""))
    return [int(t) if i % 2 else t.casefold() for i, t in enumerate(parts)]


### Classe per gestire una lista di file audio di classe AudioFile() ###
class FileList:

    # Costruttore della classe
    # La classe accetta come argomento una lista di file con percorso assoluto.
    def __init__(self, uris=None):

        self.purge()
        if uris:
                self.add_list(uris)

    # Aggiunge una lista di file
    def add_list(self, uris):
        try:
            for uri in uris:
                af = AudioFile(uri)
                self.filelist.append(af)
        except:
            self.filelist=[]
        # Elimina i duplicati
        self.filelist = self.uniq(self.filelist)
        #self.sort()

    # Aggiunge un singolo file audio tramite il suo uri
    def add(self, uri):
        af = AudioFile(uri)
        self.filelist.append(af)
        # Elimina i duplicati
        self.filelist = self.uniq(self.filelist)

    # Aggiunge un singolo file audio come oggetto
    def append(self, af):
        self.filelist.append(af)
        # Elimina i duplicati
        self.filelist = self.uniq(self.filelist)

    # Verifica l'unicità del file nella lista e riordina la lista
    def uniq(self, in_fl):
        out_fl = []
        out_fl_uri = []
        
        for x in in_fl:
            if x.get_uri() not in out_fl_uri:
                out_fl.append(x)
                out_fl_uri.append(x.get_uri())
            else:
                print("file duplicato")
        return out_fl
    
    # Ordina i brani per artista (se c'e' quello dell'album, altrimenti quello
    # del brano), anno, titolo dell'album, numero del disco e numero di traccia.
    # Come ultimo criterio si usa il nome del file. I valori mancanti vanno in fondo.
    def sort(self):
        if self.filelist:
            self.filelist.sort(key=self.sort_key)

    @staticmethod
    def sort_key(af):
        artist = af.get_tag("album_artist") or af.get_tag("artist")
        return (
            _text_key(artist),
            _number_key(af.get_tag("year"), 9999),
            _text_key(af.get_tag("album")),
            _number_key(af.get_tag("disc_number"), 0),
            _number_key(af.get_tag("track_number"), 9999),
            _natural_key(af.get_filename()),
        )
        
    # Rimuove un file dalla lista
    def remove(self, uri):
        newlist = self.filelist[:]
        i=-1
        for af in newlist:
            i=i+1
            if af.get_uri() == uri:
                del newlist[i]
        self.filelist = newlist[:]

    # Svuota la lista dei file
    def purge(self):
        self.filelist = []


            
        
