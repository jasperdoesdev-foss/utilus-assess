import logging
from abc import ABCMeta
import csv

import pydantic

from utilus_assessment.models.customers import Customer


class CustomerReader(metaclass=ABCMeta):

    def read(self):
        pass


class CustomerFileReader(CustomerReader):

    def __init__(self, file_path):
        self._file_path = file_path

    def read(self) -> list[Customer]:
        """Reads VALID customers from properly formatted file, and returns a list of
        Customer objects.

        The file is expected to by in csv format, with headers "customer_id",
        "signup_date", and "country"

        Improperly formatted customers (e.g. invalid dates) are logged and discarded.
        """
        customers = []
        with open(self._file_path, "r") as file:
            reader = csv.DictReader(file)
            for row in reader:
                try:
                    customers.append(Customer(**row))
                except pydantic.ValidationError as e:
                    logging.error(f"Failed to parse customer: {row}")

        return customers
