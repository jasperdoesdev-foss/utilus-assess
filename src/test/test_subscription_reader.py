import datetime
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

def test_subscription_reader_reads_blank_end_date_as_open_ended():
    reader = SubscriptionFileReader(
        str(
            Path(__file__).parent / "data" / "subscriptions_open_ended.csv"
        )
    )

    subscriptions = reader.read()

    assert len(subscriptions) == 2
    assert subscriptions[0].end_date == datetime.date(2024, 3, 31)
    assert subscriptions[1].end_date is None
