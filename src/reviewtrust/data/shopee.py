"""Status of shopee.vn as a review source for VietTrust-Shopee-Extra v1 (decision D-40).

What was observed on 2026-10-24 (evidence kept privately in ``data/external/shopee/v1/probe/``):

* the search page made its own call to ``/api/v4/search/search_items`` with headers produced by Shopee's
  security script (``x-sap-sec``, ``x-sap-ri``, ``af-ac-enc-dat``, ``x-sz-sdk-version``) and then redirected a
  visitor who was not logged in to ``/verify/traffic/error?...is_logged_in=false&type=4`` ("Cần đăng nhập");
* the home page redirected to ``/verify/captcha?...&scene=crawler_item`` (slider CAPTCHA).

No product page, product API or review API response was observed, so this module defines **no** endpoint,
query parameter, cursor or response schema. :func:`shopee_source` therefore refuses to start: a plain HTTP
client would need forged or replayed security headers, and the browser path ends in a login wall or a CAPTCHA,
both of which are stop conditions of D-40. A future adapter must be written from observed traffic of a page
that loads without any challenge, and must pass through :class:`reviewtrust.data.access.GuardedFetcher`.
"""

from __future__ import annotations

from reviewtrust.data.access import AccessStopped
from reviewtrust.data.extra_pool import ReviewSource

OBSERVED_BLOCKS: tuple[dict[str, str], ...] = (
    {
        "page": "https://shopee.vn/search?keyword=…",
        "landed_on": "/verify/traffic/error?…is_logged_in=false&type=4",
        "outcome": "login_wall",
        "time": "2026-10-24T14:50:43+07:00",
    },
    {
        "page": "https://shopee.vn/",
        "landed_on": "/verify/captcha?…&scene=crawler_item",
        "outcome": "captcha",
        "time": "2026-10-24T14:52:18+07:00",
    },
)


def shopee_source() -> ReviewSource:
    """Refuse to build a Shopee source: access is stopped (D-40). Raises :class:`AccessStopped` without a
    request."""
    raise AccessStopped(
        "captcha",
        "shopee.vn showed a login wall on search and a CAPTCHA (scene=crawler_item) on the home page "
        "on 2026-10-24; "
        "D-40 stops the source and forbids solving challenges, logging in, proxies or forged signatures",
    )


PROBE_REQUESTS: dict[str, int] = {"robots_txt": 2, "page_loads": 2, "product_pages": 0, "review_requests": 0}
"""Active requests sent to shopee.vn on 2026-10-24. Each page load also triggered the page's own resource and
API calls (for example one ``search_items`` call); those are the site's behaviour, not requests written by
us."""
