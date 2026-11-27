"""Flask entry point for the Library Book Availability Finder."""

import json
import os
from pathlib import Path
from urllib.parse import urlencode

from flask import Flask, render_template, request
from dotenv import load_dotenv

from book_api import BookSearch, BookServiceError, INTERESTS
from database import FILTERS, filter_options, find_holdings, initialize

CATALOG = "https://sdcl.bibliocommons.com"
DEFAULT_BRANCH = "San Marcos"


def catalog_search(title):
    query = urlencode({"query": title, "searchType": "title"})
    return f"{CATALOG}/v2/search?{query}"


def create_app(test_config=None):
    load_dotenv(Path(__file__).resolve().parent / ".env", override=False)
    app = Flask(__name__)
    app.config.from_mapping(DATABASE=Path(app.instance_path) / "library.db",
                            GOOGLE_BOOKS_API_KEY=os.environ.get("GOOGLE_BOOKS_API_KEY", ""))
    if test_config:
        app.config.update(test_config)

    database_path = Path(app.config["DATABASE"])
    initialize(database_path)
    options = filter_options(database_path)

    discovery_books = json.loads(
        (Path(__file__).parent / "data" / "discovery_books.json").read_text(encoding="utf-8")
    )
    discovery_fields = {"interest": "Interest", "mood": "Mood", "length": "Reading length", "style": "Writing style"}

    book_search = BookSearch(app.config["GOOGLE_BOOKS_API_KEY"])
    app.extensions["book_search"] = book_search

    @app.get("/discover")
    def discover():
        choices = {field: sorted({book[field] for book in discovery_books}) for field in discovery_fields}
        selected = {field: request.args.get(field, "") for field in discovery_fields}
        books = [book for book in discovery_books if all(
            not value or book[field] == value for field, value in selected.items()
        )]
        live_interest = request.args.get("live_interest", "")[:80]
        keywords = request.args.get("keywords", "").strip()[:120]
        live_requested = request.args.get("source") == "google"
        live_books, live_error = [], ""
        if live_requested:
            if live_interest and live_interest not in INTERESTS:
                live_error = "Please choose an interest from the list."
            elif not live_interest and not keywords:
                live_error = "Choose an interest or enter a topic to search Google Books."
            else:
                try:
                    live_books = book_search.search(live_interest, keywords)
                except BookServiceError as error:
                    live_error = str(error) or "Google Books is unavailable or its request limit was reached. Try again later, or browse the curated books below."
        return render_template(
            "discover.html", live_interests=INTERESTS, live_interest=live_interest,
            keywords=keywords, live_requested=live_requested, live_books=live_books, live_error=live_error, books=books, choices=choices, selected=selected,
            fields=discovery_fields, catalog=CATALOG, catalog_search=catalog_search,
        )

    @app.get("/")
    def index():
        search = request.args.get("q", "").strip()[:120]
        filters = {field: request.args.get(field, "") for field in FILTERS}
        # On the first visit, feature San Marcos. An explicit blank means all branches.
        if not request.args:
            filters["branch"] = DEFAULT_BRANCH
        holdings = find_holdings(database_path, search, filters)
        return render_template(
            "index.html",
            search=search,
            filters=filters,
            options=options,
            holdings=holdings,
            catalog=CATALOG,
            catalog_search=catalog_search,
        )

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
