"""x402 payment-aware HTTP client for the research gateway."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any

import httpx

GATEWAY_BASE = "https://gateway.spraay.app"


@dataclass
class PaymentReceipt:
    """Receipt from a successful x402 payment."""

    tx_hash: str
    amount: str
    token: str
    chain: str


@dataclass
class X402Client:
    """HTTP client that handles x402 payment negotiation transparently.

    Supports two modes:
      1. **x402 auto-pay** — supply a funded wallet (CDP or private key).
         The client intercepts 402 responses, pays, and retries automatically.
      2. **API key / subscription** — bypass x402 entirely by passing an
         API key in the Authorization header.
    """

    gateway_url: str = GATEWAY_BASE
    api_key: str | None = None
    wallet_private_key: str | None = None
    network: str = "base"
    _http: httpx.AsyncClient = field(default=None, repr=False)  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.gateway_url = os.getenv("RESEARCH_GATEWAY_URL", self.gateway_url).rstrip("/")
        self.api_key = self.api_key or os.getenv("RESEARCH_API_KEY")
        self.wallet_private_key = self.wallet_private_key or os.getenv("RESEARCH_WALLET_KEY")
        self.network = os.getenv("RESEARCH_NETWORK", self.network)

        headers: dict[str, str] = {"User-Agent": "deep-research-agent/0.1.0"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        self._http = httpx.AsyncClient(
            base_url=self.gateway_url,
            headers=headers,
            timeout=60.0,
        )

    async def call(
        self, endpoint: str, params: dict[str, Any] | None = None, method: str = "POST"
    ) -> dict[str, Any]:
        """Call a gateway endpoint, handling x402 payment if needed.

        Args:
            endpoint: The endpoint path (e.g. "/api/v1/research/papers/search").
            params: Query params (GET) or JSON body (POST).
            method: HTTP method — "GET" or "POST".

        Returns:
            Parsed JSON response from the gateway.
        """
        payload = params or {}

        # First attempt — GET uses query params, POST uses JSON body
        if method.upper() == "GET":
            resp = await self._http.get(endpoint, params=payload)
        else:
            resp = await self._http.post(endpoint, json=payload)

        # Happy path — API key users or free endpoints
        if resp.status_code == 200:
            return resp.json()

        # x402 payment required
        if resp.status_code == 402:
            return await self._handle_402(resp, endpoint, payload, method)

        # Error
        resp.raise_for_status()
        return resp.json()  # unreachable but satisfies type checker

    async def _handle_402(
        self, resp: httpx.Response, endpoint: str, payload: dict[str, Any], method: str
    ) -> dict[str, Any]:
        """Negotiate x402 payment and retry the request."""
        payment_info = resp.json()

        # Try x402 Python SDK if available and wallet is configured
        if self.wallet_private_key:
            receipt = await self._pay_x402(payment_info)
            headers = {"X-Payment-Receipt": json.dumps(receipt)}
            if method.upper() == "GET":
                retry_resp = await self._http.get(endpoint, params=payload, headers=headers)
            else:
                retry_resp = await self._http.post(endpoint, json=payload, headers=headers)
            retry_resp.raise_for_status()
            return retry_resp.json()

        # No wallet configured — surface payment details to the user
        price = payment_info.get("price", "unknown")
        token = payment_info.get("token", "USDC")
        raise PaymentRequired(
            f"Endpoint {endpoint} costs {price} {token}. "
            "Set RESEARCH_WALLET_KEY for auto-pay or RESEARCH_API_KEY for subscription access."
        )

    async def _pay_x402(self, payment_info: dict[str, Any]) -> dict[str, str]:
        """Execute x402 payment using the configured wallet."""
        try:
            from x402.client import pay  # type: ignore[import-untyped]

            receipt = await pay(
                payment_info=payment_info,
                private_key=self.wallet_private_key,
                network=self.network,
            )
            return receipt
        except ImportError:
            raise PaymentRequired(
                'x402 auto-pay requires the x402 SDK. Install with: pip install "deep-research-agent[x402]"'
            )

    async def close(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> X402Client:
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.close()


class PaymentRequired(Exception):
    """Raised when an x402 endpoint requires payment and no wallet is configured."""
