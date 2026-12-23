"""Command line interface: reads the input files and writes a json report."""
import argparse
import json
import logging
import pathlib
import sys

import pandas as pd
import pydantic

from utilus_assessment.models.customers import Customer
from utilus_assessment.models.subscriptions import Subscription
from utilus_assessment.services.calculations import (
    calculate_churned_customers_by_month,
    calculate_mrr_by_month,
    calculate_signup_cohorts,
)
from utilus_assessment.services.readers.customer_reader import CustomerFileReader
from utilus_assessment.services.readers.subscription_reader import SubscriptionFileReader


def _month_key(year: int, month: int) -> str:
    return f"{year}-{month:02d}"


def build_report(
    customers: list[Customer], subscriptions: list[Subscription]
) -> dict:
    """Builds the report of every metric, keyed by calendar month."""
    cohorts = calculate_signup_cohorts(customers, subscriptions)

    return {
        "monthly_mrr": {
            _month_key(*month): mrr
            for month, mrr in calculate_mrr_by_month(subscriptions).items()
        },
        "monthly_churned_customers": {
            _month_key(*month): churned
            for month, churned in calculate_churned_customers_by_month(
                subscriptions
            ).items()
        },
        "signup_cohorts": {
            str(signup_month): {
                "cohort_size": int(cohort["cohort_size"]),
                "active_after_3_months": int(cohort["active_after_3_months"]),
                "retention_rate_3m": float(cohort["retention_rate_3m"]),
            }
            for signup_month, cohort in cohorts.iterrows()
        },
    }


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Calculate subscription analytics and write them to a json file.",
    )
    parser.add_argument("customers", type=pathlib.Path, help="customers csv file")
    parser.add_argument(
        "subscriptions", type=pathlib.Path, help="subscriptions csv file"
    )
    parser.add_argument("output", type=pathlib.Path, help="json file to write")

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Runs the analytics over the given files; returns the process exit code."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = _parse_args(argv)

    try:
        customers = CustomerFileReader(str(args.customers)).read()
        subscriptions = SubscriptionFileReader(str(args.subscriptions)).read()
    except pydantic.ValidationError:
        logging.error("Input file is malformed, see the errors above; nothing written.")
        return 1
    except OSError as error:
        logging.error(f"Could not read input file: {error}")
        return 1

    report = build_report(customers, subscriptions)

    try:
        args.output.write_text(json.dumps(report, indent=2) + "\n")
    except OSError as error:
        logging.error(f"Could not write {args.output}: {error}")
        return 1

    logging.info(
        f"Wrote report for {len(customers)} customers and "
        f"{len(subscriptions)} subscriptions to {args.output}"
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
