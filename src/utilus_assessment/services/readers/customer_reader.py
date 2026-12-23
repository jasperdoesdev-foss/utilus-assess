import logging
import csv

import pydantic

from utilus_assessment.models.customers import Customer
from utilus_assessment.services.readers.rows import blanks_to_none


class CustomerFileReader:

    def __init__(self, file_path):
        self._file_path = file_path

    def read(self) -> list[Customer]:
        """Reads VALID customers from properly formatted file, and returns a list of
        Customer objects.

        The file is expected to by in csv format, with headers "customer_id",
        "signup_date", and "country"

        Improperly formatted customers (e.g. invalid dates) are logged and discarded.

        Rows repeating a customer_id seen earlier in the file are logged and treated
        as corrections: the last occurrence wins, so each customer_id appears exactly
        once in the result. The customer keeps the position of its first appearance.
        """
        customers: dict[str, Customer] = {}
        with open(self._file_path, "r") as file:
            reader = csv.DictReader(file)
            for row in reader:
                try:
                    customer = Customer(**blanks_to_none(row))
                except pydantic.ValidationError:
                    logging.exception(f"Failed to parse customer: {row}")
                    continue

                if customer.customer_id in customers:
                    logging.warning(
                        f"Overwriting earlier entry for duplicate customer_id "
                        f"{customer.customer_id!r}: {row}"
                    )

                customers[customer.customer_id] = customer

        return list(customers.values())
