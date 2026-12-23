import datetime
from pathlib import Path

import pydantic
import pytest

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


def test_subscription_reader_fails_on_malformed_start_date():
    reader = SubscriptionFileReader(
        str(
            Path(__file__).parent / "data" / "subscriptions_malformed_start_date.csv"
        )
    )

    with pytest.raises(pydantic.ValidationError):
        reader.read()


def test_subscription_reader_fails_on_invalid_monthly_price():
    reader = SubscriptionFileReader(
        str(
            Path(__file__).parent / "data" / "subscriptions_invalid_price.csv"
        )
    )

    with pytest.raises(pydantic.ValidationError):
        reader.read()


def test_subscription_reader_discards_row_with_malformed_end_date():
    reader = SubscriptionFileReader(
        str(
            Path(__file__).parent / "data" / "subscriptions_malformed_end_date.csv"
        )
    )

    subscriptions = reader.read()

    assert len(subscriptions) == 1
    assert subscriptions[0].customer_id == "C001"
