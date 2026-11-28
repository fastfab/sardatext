"""Errori condivisi della pipeline."""

from __future__ import annotations


class SardatextError(Exception):
    """Errore base della pipeline."""


class SourceError(SardatextError):
    """La fonte non è raggiungibile o ha risposto in modo inatteso."""


class ParseError(SardatextError):
    """La pagina è raggiungibile ma non contiene i dati attesi."""


class ValidationError(SardatextError):
    """I dati estratti non rispettano il contratto dello snapshot."""
