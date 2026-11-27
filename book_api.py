"""Public Google Books metadata; never a source of SDCL availability."""
import json
import re
import ssl
import time
from collections import OrderedDict
from html import unescape
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

INTERESTS = {
    "Adventure": "Adventure", "Fantasy": "Fantasy", "Mystery": "Mystery",
    "Romance": "Romance", "Science fiction": "Science Fiction",
    "History": "History", "Science": "Science", "Nature": "Nature",
    "Personal growth": "Self-Help", "Biography": "Biography & Autobiography",
    "Cooking": "Cooking", "Travel": "Travel", "Poetry": "Poetry",
}


class BookServiceError(Exception):
    pass


def plain_text(value):
    return unescape(re.sub(r"<[^>]*>", " ", value)).strip() if isinstance(value, str) else ""


class BookSearch:
    def __init__(self, api_key=""):
        self.api_key = api_key
        self.cache = OrderedDict()

    def search(self, interest, keywords):
        cache_key = (interest, keywords)
        cached = self.cache.get(cache_key)
        if cached and time.monotonic() - cached[0] < 600:
            return cached[1]
        terms = []
        if interest in INTERESTS:
            terms.append('subject:"' + INTERESTS[interest] + '"')
        if keywords:
            terms.append(keywords)
        if not terms:
            return []
        params = {"q": " ".join(terms), "maxResults": 12, "printType": "books", "langRestrict": "en"}
        if self.api_key:
            params["key"] = self.api_key
        request = Request("https://www.googleapis.com/books/v1/volumes?" + urlencode(params),
                          headers={"User-Agent": "LibraryBookFinder/1.0", "Accept": "application/json"})
        try:
            with urlopen(request, timeout=6) as response:
                payload = json.loads(response.read(2_000_001))
            if not isinstance(payload, dict) or "error" in payload:
                raise ValueError("Invalid response")
            items = payload.get("items", [])
            if not isinstance(items, list):
                raise ValueError("Invalid items")
        except HTTPError as error:
            messages = {
                400: "Google Books rejected the request (HTTP 400). Check that your replacement API key was entered correctly.",
                401: "Google Books could not authenticate the request (HTTP 401). Check your API key.",
                403: "Google Books denied access (HTTP 403). Check that Books API is enabled in the key’s project, the key allows Books API, and the project has quota available.",
                429: "Google Books request limit reached (HTTP 429). Try again later or check your project’s API quotas.",
            }
            raise BookServiceError(messages.get(error.code,
                "Google Books returned a service error. Try again later.")) from None
        except URLError as error:
            if isinstance(error.reason, ssl.SSLCertVerificationError):
                message = "Python could not verify Google’s HTTPS certificate. The Python certificate configuration needs repair."
            else:
                message = "Cannot connect to Google Books. Check your internet connection, DNS, VPN, or firewall."
            raise BookServiceError(message) from None
        except (OSError, ValueError):
            raise BookServiceError("Google Books timed out or returned an unreadable response. Try again later.") from None
        books = []
        for item in items[:12]:
            if not isinstance(item, dict):
                continue
            info = item.get("volumeInfo")
            if not isinstance(info, dict):
                continue
            title = plain_text(info.get("title"))
            volume_id = item.get("id")
            if not title or not isinstance(volume_id, str):
                continue
            authors = info.get("authors", [])
            authors = [plain_text(a) for a in authors if isinstance(a, str)] if isinstance(authors, list) else []
            description = plain_text(info.get("description"))
            books.append({"title": title, "author": ", ".join(authors) or "Author not provided",
                          "summary": description[:1200] + ("…" if len(description) > 1200 else "") if description else "No description supplied by Google Books.",
                          "source": "https://books.google.com/books?" + urlencode({"id": volume_id})})
        self.cache[cache_key] = (time.monotonic(), books)
        self.cache.move_to_end(cache_key)
        while len(self.cache) > 64:
            self.cache.popitem(last=False)
        return books
