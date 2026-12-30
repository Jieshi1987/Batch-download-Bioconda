import contextlib
import io
import os
import tempfile
import unittest
from unittest.mock import patch

import download_links


class ExtractLinksTests(unittest.TestCase):
    def test_resolves_relative_links_and_filters_non_http_links(self) -> None:
        html = """
        <a href="/packages/file.tar.bz2">package</a>
        <a href="../other/file.zip?mirror=1#download">other</a>
        <a href="https://example.com/absolute.whl">absolute</a>
        <a href="mailto:team@example.com">email</a>
        <a href="javascript:void(0)">script</a>
        <a href="#section">fragment</a>
        """

        self.assertEqual(
            download_links.extract_links(
                html, "https://example.com/channel/page.html"
            ),
            [
                "https://example.com/packages/file.tar.bz2",
                "https://example.com/other/file.zip?mirror=1",
                "https://example.com/absolute.whl",
            ],
        )

    def test_removes_duplicate_links_preserving_order(self) -> None:
        html = '<a href="/file">first</a><a href="https://example.com/file#top">again</a>'

        self.assertEqual(
            download_links.extract_links(html, "https://example.com/page"),
            ["https://example.com/file"],
        )

    def test_fetch_links_uses_final_url_after_redirect(self) -> None:
        class FakeResponse:
            headers = type(
                "Headers",
                (),
                {"get_content_charset": lambda self: "utf-8"},
            )()

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self) -> bytes:
                return b'<a href="file.tar.bz2">download</a>'

            def geturl(self) -> str:
                return "https://example.com/new/page.html"

        with patch("download_links.urlopen", return_value=FakeResponse()):
            self.assertEqual(
                download_links.fetch_links("https://example.com/old/page.html"),
                ["https://example.com/new/file.tar.bz2"],
            )

    def test_rejects_non_http_page_url(self) -> None:
        with self.assertRaises(ValueError):
            download_links.fetch_links("ftp://example.com/file")

    def test_main_writes_links_to_output_file(self) -> None:
        links = ["https://example.com/a", "https://example.com/b"]
        with tempfile.TemporaryDirectory() as directory:
            output_path = os.path.join(directory, "links.txt")
            with patch(
                "sys.argv",
                ["download_links.py", "https://example.com", "-o", output_path],
            ):
                with patch("download_links.fetch_links", return_value=links):
                    with contextlib.redirect_stdout(io.StringIO()):
                        result = download_links.main()

            with open(output_path, encoding="utf-8") as output_file:
                self.assertEqual(output_file.read(), "\n".join(links) + "\n")
            self.assertEqual(result, 0)


if __name__ == "__main__":
    unittest.main()
