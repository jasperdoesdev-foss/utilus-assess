import datetime
import logging
from pathlib import Path

import pydantic
import pytest

from utilus_assessment.services.readers.customer_reader import CustomerFileReader


def test_customer_reader():
    reader = CustomerFileReader(
        str(
            Path(__file__).parent / "data" / "customers_3_valids.csv"
        )
    )
    customers = reader.read()
    assert len(customers) == 3


def test_customer_reader_last_duplicate_id_wins(caplog):
    reader = CustomerFileReader(
        str(
            Path(__file__).parent / "data" / "customers_duplicate_ids.csv"
        )
    )

    with caplog.at_level(logging.WARNING):
        customers = reader.read()

    assert [customer.customer_id for customer in customers] == ["C001", "C002"]
    # The last occurrence of each id wins, overwriting the earlier row.
    assert customers[0].signup_date == datetime.date(2024, 5, 5)
    assert customers[0].country == "FR"
    assert customers[1].signup_date == datetime.date(2024, 6, 6)
    assert customers[1].country == "SE"
    assert sum("duplicate customer_id" in message for message in caplog.messages) == 2


def test_customer_reader_reads_blank_country_as_none():
    reader = CustomerFileReader(
        str(
            Path(__file__).parent / "data" / "customers_blank_country.csv"
        )
    )

    customers = reader.read()

    assert len(customers) == 3
    assert customers[0].country == "NL"
    assert customers[1].country is None
    assert customers[2].country is None


def test_customer_reader_fails_on_malformed_signup_date():
    reader = CustomerFileReader(
        str(
            Path(__file__).parent / "data" / "customers_malformed_signup_date.csv"
        )
    )

    with pytest.raises(pydantic.ValidationError):
        reader.read()
