"""Configure or inspect the VieTrueVoice Telegram Bot Webhook for serverless hosting."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent


def build_webhook_payload(
    webhook_url: str,
    secret_token: str = "",
    drop_pending_updates: bool = True,
) -> dict[str, Any]:
    """Validate HTTPS webhook URL and construct Telegram setWebhook JSON payload."""
    clean_url = webhook_url.strip()
    if not clean_url.startswith("https://"):
        raise ValueError("Telegram webhook URL must start with https://")
    payload: dict[str, Any] = {
        "url": clean_url,
        "allowed_updates": ["message"],
        "drop_pending_updates": bool(drop_pending_updates),
    }
    clean_secret = secret_token.strip()
    if clean_secret:
        payload["secret_token"] = clean_secret
    return payload


def _read_config_value(key: str, root: Path = ROOT) -> str:
    env_val = os.environ.get(key, "").strip()
    if env_val:
        return env_val
    dotenv_path = root / ".env"
    if not dotenv_path.is_file():
        return ""
    try:
        from dotenv import dotenv_values

        return str(dotenv_values(dotenv_path).get(key) or "").strip()
    except Exception:
        return ""


def _call_telegram_api(token: str, method: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    api_url = f"https://api.telegram.org/bot{token}/{method}"
    try:
        if payload is None:
            resp = httpx.get(api_url, timeout=20.0)
        else:
            resp = httpx.post(api_url, json=payload, timeout=20.0)
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Telegram API request failed for {method} ({type(exc).__name__})") from exc

    if resp.status_code != 200:
        raise RuntimeError(f"Telegram API {method} returned HTTP {resp.status_code}")
    data = resp.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API {method} failed: {data.get('description', 'unknown error')}")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Register, inspect, or clear VieTrueVoice Telegram Bot Webhook.")
    parser.add_argument("--url", default="", help="HTTPS webhook endpoint (e.g. https://.../api/v1/telegram/webhook)")
    parser.add_argument("--secret", default="", help="Optional webhook secret token (defaults to TELEGRAM_WEBHOOK_SECRET)")
    parser.add_argument("--keep-pending", action="store_true", help="Preserve queued Telegram updates when updating webhook")
    parser.add_argument("--info", action="store_true", help="Inspect current Telegram getWebhookInfo status")
    parser.add_argument("--delete", action="store_true", help="Remove Telegram webhook (switch back to polling)")
    args = parser.parse_args(argv)

    token = _read_config_value("TELEGRAM_BOT_TOKEN")
    if not token:
        print("Error: TELEGRAM_BOT_TOKEN not found in environment or .env", file=sys.stderr)
        return 1

    if args.info:
        res = _call_telegram_api(token, "getWebhookInfo").get("result", {})
        print(f"url: {res.get('url', '')}")
        print(f"pending_update_count: {res.get('pending_update_count', 0)}")
        print(f"last_error_message: {res.get('last_error_message', '')}")
        return 0

    if args.delete:
        _call_telegram_api(token, "deleteWebhook", {"drop_pending_updates": not args.keep_pending})
        print("Webhook cleared successfully (polling mode enabled).")
        return 0

    if not args.url.strip():
        parser.error("Provide --url <https://.../api/v1/telegram/webhook>, --info, or --delete")

    secret = args.secret.strip() or _read_config_value("TELEGRAM_WEBHOOK_SECRET")
    payload = build_webhook_payload(
        webhook_url=args.url,
        secret_token=secret,
        drop_pending_updates=not args.keep_pending,
    )
    _call_telegram_api(token, "setWebhook", payload)
    print(f"Telegram webhook registered cleanly: {payload['url']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
