"""Translate bundled interface text only, before adding any user data."""
from functools import lru_cache
import json
from pathlib import Path
import re


LANGUAGES = {"en": 0x09, "it": 0x10}  # The primary language that Windows reports for each one.


def windows_language():
    """Return the display language of Windows if PawDeck speaks it."""
    import ctypes
    found = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff
    return next((code for code, number in LANGUAGES.items() if number == found), "en")


class Language:
    def __init__(self, path, code):
        self.root = Path(path)
        self.code = code
        self.labels = {}
        if code == "it":
            self.labels = json.loads((self.root/"it.json").read_text("utf-8"))
            words = "|".join(re.escape(s) for s in sorted(self.labels,key=len,reverse=True))
            self.tokens = re.compile(r"""(['"])(""" + words + r""")\1|(?<=>)([ \t]*)(""" + words + r""")([ \t]*)(?=<)""")

    def __call__(self, text):
        if text not in self.labels:
            subject, colon, reason = text.partition(": ")  # An error can start with the name of a button.
            if reason in self.labels:
                return subject+colon+self.labels[reason]
        return self.labels.get(text,text)

    def replace(self, match):
        quote, literal, before, text, after = match.groups()
        if quote:
            return quote+self(literal).replace(quote,chr(92)+quote)+quote
        return before+self(text)+after

    @lru_cache(maxsize=12)
    def _render(self, name, stamp):
        text = (self.root/name).read_text("utf-8")
        if self.labels and name.endswith((".html",".js")):
            text = self.tokens.sub(self.replace,text)
            text = text.replace('lang="en"','lang="it"').replace("'Library</span>'","'Libreria</span>'")
        return text

    def page(self, name):
        return self._render(name,(self.root/name).stat().st_mtime_ns)
