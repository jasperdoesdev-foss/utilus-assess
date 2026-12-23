import logging
import csv

import pydantic

from utilus_assessment.models.customers import Customer
from utilus_assessment.services.readers.errors import fields_with_errors
from utilus_assessment.services.readers.rows import blanks_to_none


_REQUIRED_FIELDS = frozenset({"customer_id", "signup_date"})


class CustomerFileReader:

    def __init__(self, file_path):
        self._file_path = file_path

    def read(self) -> list[Customer]:
        """Reads VALID customers from properly formatted file, and returns a list of
        Customer objects.

        The file is expected to by in csv format, with headers "customer_id",
        "signup_date", and "country"

        A malformed required field (customer_id, signup_date) is an error in the
        file itself: it is logged and raised, so reading fails. Rows that are
        improperly formatted in any other field are logged and discarded.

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
                except pydantic.ValidationError as error:
                    if fields_with_errors(error) & _REQUIRED_FIELDS:
                        logging.error(
                            f"Malformed required field in {self._file_path}: {row}"
                        )
                        raise
                    logging.exception(f"Failed to parse customer: {row}")
                    continue

                if customer.customer_id in customers:
                    logging.warning(
                        f"Overwriting earlier entry for duplicate customer_id "
                        f"{customer.customer_id!r}: {row}"
                    )

                customers[customer.customer_id] = customer

        return list(customers.values())
