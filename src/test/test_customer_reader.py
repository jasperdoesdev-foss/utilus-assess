import datetime
import logging
from pathlib import Path

from utilus_assessment.services.readers.customer_reader import CustomerFileReader


def test_customer_reader():
    reader = CustomerFileReader(
        str(
            Path(__file__).parent / "data" / "customers_3_valids.csv"
        )
    )
    customers = reader.read()
    assert len(customers) == 3


def test_customer_reader_discards_duplicate_ids(caplog):
    reader = CustomerFileReader(
        str(
            Path(__file__).parent / "data" / "customers_duplicate_ids.csv"
        )
    )

    with caplog.at_level(logging.WARNING):
        customers = reader.read()

    assert [customer.customer_id for customer in customers] == ["C001", "C002"]
    # The first occurrence of each id wins; later rows are dropped.
    assert customers[0].signup_date == datetime.date(2024, 1, 2)
    assert customers[0].country == "NL"
    assert customers[1].signup_date == datetime.date(2024, 1, 11)
    assert customers[1].country == "DE"
    assert sum("duplicate customer_id" in message for message in caplog.messages) == 2
