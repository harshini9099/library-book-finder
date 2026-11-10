"""Run with python -m unittest discover -s tests -v."""

import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app import create_app
from database import SEED_FILE


class LibraryFinderTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "instance" / "library.db"
        self.config = {"TESTING": True, "DATABASE": self.database}
        self.client = create_app(self.config).test_client()

    def page(self, **filters):
        response = self.client.get("/", query_string=filters)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_database_is_created_and_seeded_once(self):
        self.assertTrue(self.database.is_file())
        create_app(self.config)
        with closing(sqlite3.connect(self.database)) as connection:
            count = connection.execute("SELECT COUNT(*) FROM holdings").fetchone()[0]
        self.assertEqual(count, len(json.loads(SEED_FILE.read_text(encoding="utf-8"))))

    def test_first_visit_defaults_to_san_marcos(self):
        page = self.page()
        self.assertIn("Demo data", page)
        self.assertIn('value="San Marcos" selected', page)
        self.assertIn("8 matches", page)
        self.assertNotIn("Vista · Hardcover", page)

    def test_blank_branch_shows_all_holdings(self):
        self.assertIn("16 matches", self.page(branch=""))

    def test_search_by_title_and_author(self):
        for search in ("hobBIT", "  tOlKiEn  "):
            with self.subTest(search=search):
                page = self.page(q=search)
                self.assertEqual(page.count("<h3>The Hobbit</h3>"), 2)
                self.assertNotIn("<h3>Pride and Prejudice</h3>", page)

    def test_filters_combine_with_search(self):
        filters = {
            "q": "westing",
            "branch": "Vista",
            "genre": "Mystery",
            "format": "Hardcover",
            "availability": "On hold",
        }
        page = self.page(**filters)
        self.assertIn("1 match", page)
        self.assertIn("<h3>The Westing Game</h3>", page)
        self.assertIn("Vista · Hardcover", page)
        self.assertIn("Demo · On hold", page)

        alternatives = {
            "q": "Hobbit",
            "branch": "San Marcos",
            "genre": "Fantasy",
            "format": "Paperback",
            "availability": "Available",
        }
        for key, value in alternatives.items():
            with self.subTest(filter=key):
                self.assertIn("No sample holdings match", self.page(**(filters | {key: value})))

    def test_wildcards_and_sql_fragments_are_literal(self):
        for search in ("%", "' OR 1=1 --"):
            with self.subTest(search=search):
                self.assertIn("No sample holdings match", self.page(q=search))

    def test_result_links_to_official_title_search(self):
        page = self.page(q="The Hobbit")
        self.assertIn('href="https://sdcl.bibliocommons.com"', page)
        self.assertIn(
            'href="https://sdcl.bibliocommons.com/v2/search?query=The+Hobbit&amp;searchType=title"',
            page,
        )

    def test_static_assets_are_served(self):
        for asset in ("css/style.css", "js/app.js"):
            with self.subTest(asset=asset):
                with self.client.get(f"/static/{asset}") as response:
                    self.assertEqual(response.status_code, 200)
