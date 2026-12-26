"""Each page's security policy must let the contact form reach its endpoint.

The form POSTs to site.contact_endpoint with fetch, which connect-src in
index.html and api/index.html governs. Setting an endpoint without adding its origin there would
leave a form that fails on every send.
"""
import os, re, sys
from urllib.parse import urlsplit
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def connect_src(html):
    """The sources connect-src allows, as written in the page's policy."""
    policy = re.search(r'http-equiv="Content-Security-Policy" content="([^"]*)"', html)[1]
    return re.search(r"connect-src ([^;]*)", policy)[1].split()


def allowed(endpoint, sources):
    """True if the endpoint is blank or its origin is among the sources."""
    if not endpoint:
        return True
    parts = urlsplit(endpoint)
    return f"{parts.scheme}://{parts.netloc}" in sources


def main():
    check("a blank endpoint needs nothing", allowed("", ["'self'"]), True)
    check("an endpoint's origin must be listed",
          allowed("https://formspree.io/f/abc", ["'self'"]), False)
    check("a listed origin is allowed",
          allowed("https://formspree.io/f/abc", ["'self'", "https://formspree.io"]), True)
    endpoint = C.SITE.get("contact_endpoint", "")
    for name in ("index.html", "api/index.html"):
        with open(C.p("docs", name), encoding="utf-8") as fh:
            sources = connect_src(fh.read())
        check(f"connect-src in {name} allows contact_endpoint {endpoint!r}",
              allowed(endpoint, sources), True)
    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
