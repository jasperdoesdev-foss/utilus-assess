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
