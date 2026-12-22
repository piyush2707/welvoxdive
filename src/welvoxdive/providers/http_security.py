"""Shared HTTP security helpers for AI providers."""

from __future__ import annotations

import urllib.request


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject HTTP redirects instead of following them."""

    def redirect_request(
        self,
        req,
        fp,
        code,
        msg,
        headers,
        newurl,
    ):
        return None


def build_provider_opener(*, local: bool = False):
    """Build an opener that never follows HTTP redirects.

    Local providers also bypass configured HTTP proxies.
    """

    handlers = [NoRedirectHandler()]

    if local:
        handlers.append(urllib.request.ProxyHandler({}))

    return urllib.request.build_opener(*handlers)
