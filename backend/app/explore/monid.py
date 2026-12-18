"""A small REST client for Monid, the gateway Explore uses to find and run external tools.

Monid is optional: without `MONID_API_KEY` `enabled()` is false, `get_monid()` returns None and
Explore works from the model alone. Every error is turned into a short sentence the model can
read and recover from, never a raised HTTP error on the Explore stream.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

from ..config import get_settings

# Run statuses from Monid's API reference.
TERMINAL = {"COMPLETED", "FAILED", "BLOCKED", "STOPPED", "TIMED_OUT"}
IN_PROGRESS = {"READY", "RUNNING", "STOPPING"}

# Default timeouts: one request, and the wait for an asynchronous run to finish (about 12 s a call).
REQUEST_TIMEOUT = 12.0
POLL_INTERVAL = 0.75
POLL_TIMEOUT = 12.0

# Ask Monid to trim large tool outputs before they reach us; _compact is the second guard.
OUTPUT_PARAMS = {"output": "slice", "outputMaxBytes": 24000}


class MonidError(Exception):
    """A tool call failed in a way the model should hear about as a short sentence.

    `cost` is the billing Monid reported on a failure status, when present; `timed_out` marks a
    wait that ended before we knew the final cost, so the caller keeps its reservation.
    """

    def __init__(
        self, message: str, *, cost: float | None = None, timed_out: bool = False
    ) -> None:
        super().__init__(message)
        self.cost = cost
        self.timed_out = timed_out


def enabled() -> bool:
    return bool(get_settings().monid_api_key.strip())


def get_monid() -> "MonidClient | None":
    settings = get_settings()
    if not settings.monid_api_key.strip():
        return None
    return MonidClient(settings.monid_api_key, settings.monid_base_url)


def _money(value: Any) -> float | None:
    """A Monid money object as dollars. Handles `{value, unit}` reported costs too."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    if not isinstance(value, dict):
        return None
    amount = value.get("value")
    if not isinstance(amount, (int, float)) or isinstance(amount, bool):
        return None
    unit = str(value.get("unit") or "DOLLAR").upper()
    factor = {"MICRO_DOLLAR": 1_000_000.0, "CENT": 100.0, "DOLLAR": 1.0}.get(unit, 1.0)
    return float(amount) / factor


def reported_cost(run: dict[str, Any]) -> float | None:
    """What Monid reported a run cost in USD, or None when no billing field was filled in."""
    for key in ("cost",):
        found = _money(run.get(key))
        if found is not None:
            return found
    billing = run.get("billing")
    if isinstance(billing, dict):
        found = _money(billing.get("reportedCost"))
        if found is not None:
            return found
    return _money(run.get("vendorReportedCost"))


def run_cost(run: dict[str, Any]) -> float:
    """What a finished run cost in USD, from whichever field Monid filled in."""
    found = reported_cost(run)
    return found if found is not None else 0.0


_ENDPOINT_TIMEOUT_CAP = 10.0


def _clone_input(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _clone_input(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_clone_input(item) for item in value]
    return value


def clamp_endpoint_timeout(raw: Any) -> Any:
    """Keep an endpoint's own `timeout` parameter at 10 seconds or less."""
    if not isinstance(raw, dict):
        return raw
    cloned = _clone_input(raw)
    sections = [cloned] + [
        cloned[key]
        for key in ("body", "queryParams", "pathParams")
        if isinstance(cloned.get(key), dict)
    ]
    for section in sections:
        value = section.get("timeout")
        if (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and value > _ENDPOINT_TIMEOUT_CAP
        ):
            section["timeout"] = (
                int(_ENDPOINT_TIMEOUT_CAP) if isinstance(value, int) else _ENDPOINT_TIMEOUT_CAP
            )
    return cloned


def normalize_input(raw: Any) -> dict[str, Any]:
    """The composite input Monid expects, accepting a bare body too."""
    if not isinstance(raw, dict):
        return {}
    if any(key in raw for key in ("body", "queryParams", "pathParams")):
        return {
            key: raw[key]
            for key in ("body", "queryParams", "pathParams")
            if isinstance(raw.get(key), dict)
        }
    return {"body": raw} if raw else {}


class MonidClient:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.monid.ai",
        *,
        transport: httpx.BaseTransport | None = None,
        timeout: float = REQUEST_TIMEOUT,
        poll_interval: float = POLL_INTERVAL,
        poll_timeout: float = POLL_TIMEOUT,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
            transport=transport,
        )
        self.poll_interval = poll_interval
        self.poll_timeout = poll_timeout

    def close(self) -> None:
        self._client.close()

    # -- HTTP -------------------------------------------------------------------------------

    def _error(self, response: httpx.Response, max_cost: float | None = None) -> MonidError:
        try:
            body = response.json()
        except ValueError:
            body = {}
        if not isinstance(body, dict):
            body = {}
        status = response.status_code
        code = str(body.get("errorCode") or "")
        message = str(body.get("message") or response.text or "").strip()[:200]
        if status == 402 or code == "WALLET_INSUFFICIENT_FUNDS":
            return MonidError(
                "Monid's wallet does not have enough funds for this call. "
                "Continue with what you have."
            )
        if status == 429 or code == "RATE_LIMITED":
            retry = response.headers.get("retry-after")
            wait = f" Wait {retry} seconds." if retry else ""
            return MonidError(
                f"Monid is rate limited right now.{wait} Continue with what you have, or try "
                "one more tool later."
            )
        if code == "MAX_COST_EXCEEDED":
            cap = f" (${max_cost:.2f})" if max_cost is not None else ""
            return MonidError(
                f"This call costs more than the per-run limit{cap}. "
                "Pick a cheaper tool or continue with what you have."
            )
        if status == 408:
            return MonidError("The tool run timed out. Continue with what you have.", timed_out=True)
        if status == 401:
            return MonidError("The Monid key is not valid. Continue with what you have.")
        if status == 404:
            return MonidError("That tool endpoint was not found. Search again with find_tools.")
        detail = f": {message}" if message else ""
        return MonidError(f"The tool call failed (HTTP {status}){detail}. Continue with what you have.")

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        max_cost: float | None = None,
    ) -> tuple[int, Any]:
        try:
            response = self._client.request(method, path, json=json, params=params)
        except httpx.TimeoutException as exc:
            raise MonidError(
                "The tool service timed out. Continue with what you have.", timed_out=True
            ) from exc
        except httpx.HTTPError as exc:
            raise MonidError("Could not reach the tool service. Continue with what you have.") from exc
        if response.status_code >= 400:
            raise self._error(response, max_cost=max_cost)
        try:
            body = response.json()
        except ValueError as exc:
            raise MonidError(
                "The tool service answered with something unreadable. Continue with what you have."
            ) from exc
        return response.status_code, body

    # -- API --------------------------------------------------------------------------------

    def discover(
        self,
        query: str,
        limit: int = 5,
        *,
        category: str | None = None,
        min_score: float | None = None,
        readonly: bool | None = None,
    ) -> dict[str, Any]:
        """Search the catalogue by meaning, optionally inside a category (a slug from
        `catalog.index()`), above a relevance floor (0 to 2) or only endpoints with no side effects."""
        payload: dict[str, Any] = {"q": query, "limit": max(1, min(int(limit), 10))}
        if category:
            payload["category"] = category
        if min_score is not None:
            payload["minScore"] = max(0.0, min(float(min_score), 2.0))
        if readonly is not None:
            payload["readonly"] = bool(readonly)
        _, body = self._request("POST", "/v1/discover/endpoints", json=payload)
        return body if isinstance(body, dict) else {}

    def discover_categories(self, query: str, *, min_score: float | None = None) -> dict[str, Any]:
        """The same search grouped by category, each node with its count of matches."""
        payload: dict[str, Any] = {"q": query}
        if min_score is not None:
            payload["minScore"] = max(0.0, min(float(min_score), 2.0))
        _, body = self._request("POST", "/v1/discover/categories", json=payload)
        return body if isinstance(body, dict) else {}

    def inspect(self, provider: str, endpoint: str) -> dict[str, Any]:
        _, body = self._request(
            "POST", "/v1/inspect", json={"provider": provider, "endpoint": endpoint}
        )
        return body if isinstance(body, dict) else {}

    def run(
        self,
        provider: str,
        endpoint: str,
        input: dict[str, Any],
        max_cost: float | None = None,
    ) -> dict[str, Any]:
        """Run an endpoint, polling when Monid accepts it asynchronously (202).

        Returns a compact result: status, output, cost in USD, runId and provider status.
        Raises `MonidError` with a short human sentence on any failure.
        """
        payload: dict[str, Any] = {
            "provider": provider,
            "endpoint": endpoint,
            "input": normalize_input(clamp_endpoint_timeout(input)),
        }
        if max_cost is not None:
            payload["maxCost"] = max_cost
        http_status, body = self._request(
            "POST",
            "/v1/run",
            json=payload,
            params=OUTPUT_PARAMS,
            max_cost=max_cost,
        )
        run = body if isinstance(body, dict) else {}
        if http_status == 202 or run.get("status") in IN_PROGRESS:
            run_id = str(run.get("runId") or run.get("id") or "")
            if not run_id:
                raise MonidError("Monid accepted the run but gave no run id. Continue without it.")
            deadline = time.monotonic() + self.poll_timeout
            while str(run.get("status") or "") in IN_PROGRESS or not run.get("status"):
                if time.monotonic() >= deadline:
                    raise MonidError(
                        "The tool is still running after a while, so Explore stopped waiting. "
                        "Continue with what you have.",
                        cost=reported_cost(run),
                        timed_out=True,
                    )
                if self.poll_interval:
                    time.sleep(self.poll_interval)
                _, polled = self._request(
                    "GET", f"/v1/runs/{run_id}", params=OUTPUT_PARAMS
                )
                if isinstance(polled, dict):
                    run = polled
        status = str(run.get("status") or "").upper()
        if status == "COMPLETED":
            response = run.get("providerResponse") if isinstance(run.get("providerResponse"), dict) else {}
            return {
                "runId": run.get("runId"),
                "status": status,
                "output": run.get("output"),
                "cost": run_cost(run),
                "httpStatus": response.get("httpStatus"),
                "provider": run.get("provider") or provider,
                "endpoint": run.get("endpoint") or endpoint,
            }
        billing = reported_cost(run)
        if status == "BLOCKED":
            reason = str(run.get("reason") or "").strip()
            detail = f": {reason[:160]}" if reason else ""
            raise MonidError(
                f"Monid blocked this run{detail}. Continue with what you have.", cost=billing
            )
        if status == "TIMED_OUT":
            raise MonidError(
                "The tool run timed out. Continue with what you have.",
                cost=billing,
                timed_out=True,
            )
        if status == "STOPPED":
            raise MonidError("The tool run was stopped. Continue with what you have.", cost=billing)
        if status == "FAILED":
            raise MonidError("The tool run failed. Continue with what you have.", cost=billing)
        raise MonidError(
            f"The tool run ended in an unexpected state ({status or 'unknown'}). "
            "Continue with what you have.",
            cost=billing,
        )
