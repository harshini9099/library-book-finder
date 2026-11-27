import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from app import create_app
from book_api import BookSearch, BookServiceError


class BookApiTests(unittest.TestCase):
    def response(self, payload):
        return io.BytesIO(json.dumps(payload).encode())

    def test_metadata_missing_fields_and_cache(self):
        service = BookSearch()
        payload = {"items": [{"id": "abc", "volumeInfo": {"title": "A real title", "description": "<b>About</b> friendship"}}, {"id": "missing", "volumeInfo": {"title": "Another"}}, None]}
        with patch('book_api.urlopen', return_value=self.response(payload)) as fetch:
            books = service.search('Mystery', 'friendship')
            self.assertEqual(books[0]['summary'], 'About  friendship')
            self.assertEqual(books[0]['author'], 'Author not provided')
            self.assertIn('No description supplied', books[1]['summary'])
            self.assertEqual(service.search('Mystery', 'friendship'), books)
            self.assertEqual(fetch.call_count, 1)
            self.assertIn('subject%3A%22Mystery%22', fetch.call_args.args[0].full_url)
            self.assertEqual(fetch.call_args.kwargs['timeout'], 6)

    def test_bad_responses_and_network_failure(self):
        for payload in ({'error': {}}, {'items': None}, []):
            with patch('book_api.urlopen', return_value=self.response(payload)):
                with self.assertRaises(BookServiceError):
                    BookSearch().search('Nature', '')
        with patch('book_api.urlopen', side_effect=URLError('offline')):
            with self.assertRaises(BookServiceError):
                BookSearch().search('Nature', '')

    def test_live_page_success_empty_error_and_no_unprompted_request(self):
        with tempfile.TemporaryDirectory() as directory:
            app = create_app({'TESTING': True, 'DATABASE': Path(directory) / 'test.db'})
            client = app.test_client()
            service = app.extensions['book_search']
            with patch.object(service, 'search', return_value=[]) as search:
                client.get('/discover')
                search.assert_not_called()
                page = client.get('/discover?source=google&live_interest=Cooking').get_data(as_text=True)
                self.assertIn('No Google Books results', page)
                search.assert_called_once_with('Cooking', '')
            with patch.object(service, 'search', return_value=[{'title': '<script>oops</script>', 'author': 'Author', 'summary': 'Description', 'source': 'https://books.google.com/books?id=abc'}]):
                page = client.get('/discover?source=google&keywords=test').get_data(as_text=True)
                self.assertIn('&lt;script&gt;oops&lt;/script&gt;', page)
                self.assertIn('View on Google Books', page)
                self.assertIn('sdcl.bibliocommons.com/v2/search?', page)
            with patch.object(service, 'search', side_effect=BookServiceError):
                page = client.get('/discover?source=google&keywords=test').get_data(as_text=True)
                self.assertIn('unavailable or its request limit', page)
                self.assertIn('Curated starter shelf', page)
            with patch.object(service, 'search') as search:
                client.get('/discover?source=google&live_interest=invalid')
                client.get('/discover?source=google')
                search.assert_not_called()

    def test_safe_http_diagnostics(self):
        from urllib.error import HTTPError
        for code in (400, 401, 403, 429):
            with patch('book_api.urlopen', side_effect=HTTPError('https://example.test/?key=secret', code, 'secret', {}, None)):
                with self.assertRaises(BookServiceError) as caught:
                    BookSearch().search('Mystery', '')
                self.assertIn(str(code), str(caught.exception))
                self.assertNotIn('secret', str(caught.exception))
