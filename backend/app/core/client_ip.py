"""Resolve the visitor's address, trusting forwarding headers only from known proxies.

``X-Forwarded-For`` can be written by anyone, so it is read only when the direct peer is
listed in ``TRUSTED_PROXIES``. The list is walked from the right (the entry added by our
own proxy) and the first address that is not itself a trusted proxy is the visitor.
"""

from __future__ import annotations

from ipaddress import IPv4Address, IPv4Network, IPv6Address, IPv6Network, ip_address

from fastapi import Request

from app.core.config import Settings


def _parse(value: str) -> IPv4Address | IPv6Address | None:
    try:
        return ip_address(value.strip())
    except ValueError:
        return None


def _is_trusted(
    address: IPv4Address | IPv6Address | None, networks: list[IPv4Network | IPv6Network]
) -> bool:
    return address is not None and any(address in network for network in networks)


def client_ip(request: Request) -> str | None:
    if request.client is None:
        return None
    peer = request.client.host
    settings: Settings = request.app.state.settings
    networks = settings.trusted_proxy_networks
    if not _is_trusted(_parse(peer), networks):
        return peer
    hops = [part for header in request.headers.getlist("x-forwarded-for") for part in header.split(",")]
    for hop in reversed(hops):
        address = _parse(hop)
        if address is None:
            # A malformed entry means nothing to its left can be relied on.
            return peer
        if not _is_trusted(address, networks):
            return str(address)
    return peer
