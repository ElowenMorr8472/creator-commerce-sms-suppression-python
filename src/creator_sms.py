from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib import request


@dataclass(frozen=True)
class Asset:
    asset_id: str
    title: str
    format: str


@dataclass(frozen=True)
class Subscriber:
    phone: str
    opted_out: bool
    active: bool = True


@dataclass(frozen=True)
class DeliveryRequest:
    subscriber: Subscriber
    asset: Asset
    action: str


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int):
        self.error = error
        self.status = status
        super().__init__(str(error))


class InfraiSms:
    """Small typed boundary for the one provider request this workflow needs."""

    def __init__(self, api_key: str | None = None, opener: Callable[..., Any] | None = None):
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY")
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        self.opener = opener or request.urlopen

    def batch_send(self, message: dict[str, str], request_id: str) -> dict[str, Any]:
        # The public capability represented by this method is infrai.sms.batch.send.
        payload = json.dumps({"messages": [message], "idempotency_key": request_id}).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Idempotency-Key": request_id,
        }
        for attempt in range(3):
            http_request = request.Request(
                "https://api.infrai.cc/v1/sms/batch/send",
                data=payload,
                headers=headers,
                method="POST",
            )
            try:
                response = self.opener(http_request)
                status = getattr(response, "status", 200)
                raw = response.read()
                retry_after = None
            except Exception as exc:
                response = getattr(exc, "fp", None)
                status = getattr(exc, "code", 0)
                if response is None:
                    raise
                raw = response.read()
                retry_after = response.headers.get("Retry-After")

            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                if status == 429 and attempt < 2:
                    delay = float(retry_after or (2**attempt))
                    time.sleep(delay)
                    continue
                raise InfraiError(envelope.get("error"), status)
            return envelope.get("data", {})
        raise InfraiError({"message": "retry budget exhausted"}, 429)


def process_asset(asset: Asset) -> str:
    """Turn a digital asset into the short copy used by a subscriber update."""
    return f"Your {asset.format} download '{asset.title}' is ready: {asset.asset_id}"


def decide_delivery(event: DeliveryRequest, suppressed: set[str]) -> dict[str, str]:
    subscriber = event.subscriber
    if subscriber.opted_out or not subscriber.active or subscriber.phone in suppressed:
        return {"status": "suppressed", "phone": subscriber.phone, "asset_id": event.asset.asset_id}
    return {"status": "send", "phone": subscriber.phone, "asset_id": event.asset.asset_id}


def deliver(event: DeliveryRequest, suppressed: set[str], client: InfraiSms) -> dict[str, Any]:
    decision = decide_delivery(event, suppressed)
    if decision["status"] == "suppressed":
        return decision
    body = process_asset(event.asset)
    request_id = hashlib.sha256(f"{event.subscriber.phone}:{event.asset.asset_id}:{event.action}".encode()).hexdigest()
    result = client.batch_send({"to": event.subscriber.phone, "body": body}, request_id)
    return {**decision, "message_id": result.get("message_id"), "data": result}


def demo_event(phone: str) -> DeliveryRequest:
    return DeliveryRequest(
        subscriber=Subscriber(phone=phone, opted_out=False),
        asset=Asset(asset_id="pack-42", title="Spring Studio Pack", format="video bundle"),
        action="asset_ready",
    )
