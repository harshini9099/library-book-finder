"""Discovery is independent of simulated branch availability."""
import tempfile
import unittest
from pathlib import Path

from app import create_app


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.client = create_app({"TESTING": True, "DATABASE": Path(directory.name) / "test.db"}).test_client()

    def test_collection_and_provenance(self):
        response = self.client.get('/discover')
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn('4 suggestions', page)
        self.assertIn('original spoiler-free summaries', page)
        self.assertIn('Demo data', page)
        self.assertIn('https://www.gutenberg.org/ebooks/1342', page)
        self.assertIn('Check availability in official SDCL catalog', page)
        self.assertNotIn('Demo · Available', page)

    def test_combined_preferences_and_catalog_link(self):
        page = self.client.get('/discover', query_string={
            'interest': 'Mystery', 'mood': 'Suspenseful', 'length': 'Short stories'
        }).get_data(as_text=True)
        self.assertIn('1 suggestion', page)
        self.assertIn('<h3>The Adventures of Sherlock Holmes</h3>', page)
        self.assertNotIn('<h3>Pride and Prejudice</h3>', page)
        self.assertIn('https://sdcl.bibliocommons.com/v2/search?query=The+Adventures+of+Sherlock+Holmes&amp;searchType=title', page)

    def test_no_matches_and_unknown_input(self):
        for filters in ({'interest': 'Mystery', 'mood': 'Hopeful'}, {'interest': '<script>alert(1)</script>'}):
            page = self.client.get('/discover', query_string=filters).get_data(as_text=True)
            self.assertIn('No books in this small starter collection', page)
            self.assertNotIn('<script>alert(1)</script>', page)
