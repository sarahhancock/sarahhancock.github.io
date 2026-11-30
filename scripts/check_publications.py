"""Check publication destinations and DOI metadata without treating bot blocks as dead links."""
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from html import unescape
import json
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def fetch(url):
    try:
        request = Request(url, headers={"User-Agent": "SarahHancockWebsiteLinkCheck/1.0"})
        with urlopen(request, timeout=20) as response:
            return response.status, response.url, response.read()
    except HTTPError as error:
        return error.code, error.url, b""
    except Exception as error:
        return str(error), url, b""


def normalize(title):
    title = re.sub(r"<[^>]+>", "", unescape(title))
    return re.sub(r"[^a-z0-9]", "", title.lower())


def check(paper):
    doi = paper["doi"].removeprefix("https://doi.org/")
    status, destination, _ = fetch(paper.get("url", paper["doi"]))
    metadata_status, _, body = fetch("https://api.crossref.org/works/" + quote(doi, safe=""))
    metadata = json.loads(body)["message"] if metadata_status == 200 else {}
    title = metadata.get("title", [""])[0]
    similarity = SequenceMatcher(None, normalize(paper["title"]), normalize(title)).ratio()
    return {"doi": doi, "status": status, "destination": destination,
            "registered_title": title, "title_match": round(similarity, 3),
            "metadata_status": metadata_status}


if __name__ == "__main__":
    papers = json.loads((ROOT / "files/publications.json").read_text())
    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(check, papers):
            print(json.dumps(result), flush=True)
