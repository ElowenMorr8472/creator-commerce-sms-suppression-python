import json
import os

from src.creator_sms import InfraiSms, deliver, demo_event


phone = os.environ.get("CREATOR_PHONE")
if not phone:
    raise SystemExit("Set CREATOR_PHONE to run the live delivery example")

result = deliver(demo_event(phone), set(), InfraiSms())
print(json.dumps(result, indent=2))
