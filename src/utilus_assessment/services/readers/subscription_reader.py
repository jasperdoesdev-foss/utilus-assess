import logging
import csv

import pydantic

from utilus_assessment.models.subscriptions import Subscription
from utilus_assessment.services.readers.rows import blanks_to_none



class SubscriptionFileReader:

    def __init__(self, file_path):
        self._file_path = file_path

    def read(self) -> list[Subscription]:
        """Reads VALID subscription from properly formatted file, and returns a list of
        Subscription objects.

        The file is expected to by in csv format, with headers "customer_id",
        "start_date", "end_date", "plan", and "monthly_price".

        Improperly formatted subscriptions (e.g. invalid dates) are logged and
        discarded.
        """
        subscriptions = []
        with open(self._file_path, "r") as file:
            reader = csv.DictReader(file)
            for row in reader:
                try:
                    subscriptions.append(Subscription(**blanks_to_none(row)))
                except pydantic.ValidationError:
                    logging.exception(f"Failed to parse customer: {row}")

        return subscriptions
