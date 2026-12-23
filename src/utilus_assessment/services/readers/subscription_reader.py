import logging
import csv

import pydantic

from utilus_assessment.models.subscriptions import Subscription
from utilus_assessment.services.readers.errors import fields_with_errors
from utilus_assessment.services.readers.rows import blanks_to_none



_REQUIRED_FIELDS = frozenset({"customer_id", "start_date", "monthly_price"})


class SubscriptionFileReader:

    def __init__(self, file_path):
        self._file_path = file_path

    def read(self) -> list[Subscription]:
        """Reads VALID subscription from properly formatted file, and returns a list of
        Subscription objects.

        The file is expected to by in csv format, with headers "customer_id",
        "start_date", "end_date", "plan", and "monthly_price".

        A malformed required field (customer_id, start_date, monthly_price) is an
        error in the file itself: it is logged and raised, so reading fails. Rows
        that are improperly formatted in any other field are logged and discarded.
        """
        subscriptions = []
        with open(self._file_path, "r") as file:
            reader = csv.DictReader(file)
            for row in reader:
                try:
                    subscriptions.append(Subscription(**blanks_to_none(row)))
                except pydantic.ValidationError as error:
                    if fields_with_errors(error) & _REQUIRED_FIELDS:
                        logging.error(
                            f"Malformed required field in {self._file_path}: {row}"
                        )
                        raise
                    logging.exception(f"Failed to parse subscription: {row}")

        return subscriptions
