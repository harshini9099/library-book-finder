"""Flask entry point for the Library Book Availability Finder."""

import os
from pathlib import Path
from urllib.parse import urlencode

from flask import Flask, render_template, request

from database import FILTERS, filter_options, find_holdings, initialize

CATALOG = "https://sdcl.bibliocommons.com"
DEFAULT_BRANCH = "San Marcos"


def catalog_search(title):
    query = urlencode({"query": title, "searchType": "title"})
    return f"{CATALOG}/v2/search?{query}"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(DATABASE=Path(app.instance_path) / "library.db")
    if test_config:
        app.config.update(test_config)

    database_path = Path(app.config["DATABASE"])
    initialize(database_path)
    options = filter_options(database_path)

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
