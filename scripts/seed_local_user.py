"""Create the demo login for scripts/run-local.sh and move it to the Pro plan.

The account goes through the public API only: register (an existing account is kept), log in, and,
when the account is still on the Free plan, check out the Pro plan and confirm the payment with the
development SePay webhook. Pro is what turns the assistant's editing tools on.

Usage:
    python scripts/seed_local_user.py BACKEND_URL EMAIL PASSWORD FULL_NAME
"""

from __future__ import annotations

import os
import sys
import time

import httpx

DEV_SEPAY_KEY = "development-only-sepay-key"
PRO_PLAN = "pro"


def ensure_account(client: httpx.Client, email: str, password: str, full_name: str) -> str:
    """Register the account if needed and return an access token.

    Args:
        client: HTTP client bound to the backend.
        email: Login email.
        password: Login password.
        full_name: Display name used when registering.

    Returns:
        A bearer token for the account.

    Raises:
        RuntimeError: If registration or login fails.
    """
    registered = client.post(
        "/api/v1/auth/register", json={"email": email, "full_name": full_name, "password": password}
    )
    if registered.status_code not in (200, 201, 409):
        raise RuntimeError(f"register failed: HTTP {registered.status_code} {registered.text[:200]}")
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    if login.status_code != 200:
        raise RuntimeError(f"login failed: HTTP {login.status_code} (is the password of an existing account different?)")
    return str(login.json()["access_token"])


def ensure_pro(client: httpx.Client, headers: dict[str, str]) -> str:
    """Upgrade the account to Pro when it is not already on it.

    Args:
        client: HTTP client bound to the backend.
        headers: Authorization header of the account.

    Returns:
        ``created`` after an upgrade, ``kept`` when the account was already on Pro.

    Raises:
        RuntimeError: If checkout or the webhook fails, or the plan did not change.
    """
    current = client.get("/api/v1/plans/my-subscription", headers=headers).json()
    if current.get("plan_slug") == PRO_PLAN:
        return "kept"
    order = client.post("/api/v1/payments/checkout", headers=headers, json={"plan_slug": PRO_PLAN})
    if order.status_code != 201:
        raise RuntimeError(f"checkout failed: HTTP {order.status_code} {order.text[:200]}")
    data = order.json()
    key = os.environ.get("SEPAY_WEBHOOK_API_KEY") or DEV_SEPAY_KEY
    webhook = client.post(
        "/api/v1/payments/sepay/webhook",
        headers={"Authorization": f"Apikey {key}"},
        json={
            "id": int(time.time() * 1000),
            "transferAmount": data["amount"],
            "content": data["transfer_content"],
            "accountNumber": data["account_number"],
            "referenceCode": f"LOCAL{int(time.time())}",
        },
    )
    if webhook.status_code != 200:
        raise RuntimeError(f"webhook failed: HTTP {webhook.status_code} {webhook.text[:200]}")
    plan = client.get("/api/v1/plans/my-subscription", headers=headers).json().get("plan_slug")
    if plan != PRO_PLAN:
        raise RuntimeError(f"the account is still on '{plan}' after the webhook")
    return "created"


def main(argv: list[str]) -> int:
    """Seed the demo account; returns the process exit code."""
    if len(argv) != 5:
        print(__doc__, file=sys.stderr)
        return 2
    base_url, email, password, full_name = argv[1:]
    with httpx.Client(base_url=base_url, timeout=30) as client:
        try:
            token = ensure_account(client, email, password, full_name)
            outcome = ensure_pro(client, {"Authorization": f"Bearer {token}"})
        except (RuntimeError, httpx.HTTPError) as exc:
            print(f"seed failed: {exc}", file=sys.stderr)
            return 1
    print(f"demo account {email} ready on the Pro plan ({outcome})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
