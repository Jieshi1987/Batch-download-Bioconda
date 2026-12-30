"""Fetch a web page and save its HTTP(S) anchor links, one per line."""

from __future__ import annotations

import argparse
from html.parser import HTMLParser
import sys
from urllib.error import URLError
from urllib.parse import urldefrag, urljoin, urlsplit
from urllib.request import Request, urlopen


class _LinkParser(HTMLParser):
    """Collect href values from anchor elements."""

    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag.lower() == "a":
            for name, value in attrs:
                if name.lower() == "href" and value:
                    self.hrefs.append(value.strip())
                    break


def extract_links(html: str, page_url: str) -> list[str]:
    """Return unique HTTP(S) links found in anchor href attributes."""
    parser = _LinkParser()
    parser.feed(html)

    links: list[str] = []
    seen: set[str] = set()
    for href in parser.hrefs:
        if href.startswith("#"):
            continue
        absolute_url = urldefrag(urljoin(page_url, href)).url
        parsed_url = urlsplit(absolute_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            continue
        if absolute_url not in seen:
            seen.add(absolute_url)
            links.append(absolute_url)
    return links


def fetch_links(page_url: str, timeout: float = 30) -> list[str]:
    """Fetch a page and return its HTTP(S) anchor links."""
    parsed_url = urlsplit(page_url)
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
        raise ValueError("URL must be an absolute HTTP or HTTPS URL.")

    request = Request(
        page_url,
        headers={"User-Agent": "download-links/1.0"},
    )
    with urlopen(request, timeout=timeout) as response:
        encoding = response.headers.get_content_charset() or "utf-8"
        html = response.read().decode(encoding, errors="replace")
        page_url = response.geturl()
    return extract_links(html, page_url)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract HTTP(S) links from a web page and save them to a file."
    )
    parser.add_argument("url", help="URL of the web page to read")
    parser.add_argument(
        "-o",
        "--output",
        default="download_links.txt",
        help="output file (default: download_links.txt)",
    )
    args = parser.parse_args()

    try:
        links = fetch_links(args.url)
        with open(args.output, "w", encoding="utf-8", newline="\n") as output_file:
            output_file.write("\n".join(links))
            if links:
                output_file.write("\n")
    except (OSError, URLError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Saved {len(links)} links to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
