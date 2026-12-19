import unittest

from src.creator_sms import Asset, DeliveryRequest, Subscriber, decide_delivery, process_asset


class CreatorSmsDecisionTest(unittest.TestCase):
    def test_opted_out_subscriber_is_suppressed_before_delivery(self):
        event = DeliveryRequest(
            subscriber=Subscriber(phone="+15550001111", opted_out=True),
            asset=Asset("asset-7", "Live Session", "audio download"),
            action="asset_ready",
        )

        result = decide_delivery(event, set())

        self.assertEqual(result, {"status": "suppressed", "phone": "+15550001111", "asset_id": "asset-7"})

    def test_asset_processing_keeps_creator_context(self):
        text = process_asset(Asset("asset-7", "Live Session", "audio download"))
        self.assertIn("Live Session", text)
        self.assertIn("asset-7", text)


if __name__ == "__main__":
    unittest.main()
