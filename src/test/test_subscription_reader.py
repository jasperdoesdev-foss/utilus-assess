from pathlib import Path

from utilus_assessment.services.readers.subscription_reader import SubscriptionFileReader


def test_subscription_reader():
    reader = SubscriptionFileReader(
        str(
            Path(__file__).parent / "data" / "subscriptions_3_valids.csv"
        )
    )
    customers = reader.read()
    assert len(customers) == 3