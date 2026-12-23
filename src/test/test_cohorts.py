import datetime

import pandas as pd

from utilus_assessment.models.customers import Customer
from utilus_assessment.models.subscriptions import Subscription
from utilus_assessment.services.calculations import calculate_signup_cohorts


def _customer(customer_id, signup_date):
    return Customer(
        customer_id=customer_id,
        signup_date=datetime.date(*signup_date),
        country="NL",
    )


def _subscription(customer_id, start, end):
    return Subscription(
        customer_id=customer_id,
        start_date=datetime.date(*start),
        end_date=datetime.date(*end) if end else None,
        plan="basic",
        monthly_price=10.0,
    )


def test_groups_customers_by_signup_month():
    customers = [
        _customer("C001", (2024, 1, 2)),
        _customer("C002", (2024, 1, 31)),
        _customer("C003", (2024, 2, 5)),
    ]
    subscriptions = [_subscription("C001", (2024, 1, 2), None)]

    cohorts = calculate_signup_cohorts(customers, subscriptions)

    assert list(cohorts.index) == [pd.Period("2024-01"), pd.Period("2024-02")]
    assert cohorts["cohort_size"].tolist() == [2, 1]
    assert cohorts["active_after_3_months"].tolist() == [1, 0]
    assert cohorts["retention_rate_3m"].tolist() == [0.5, 0.0]


def test_retention_is_measured_on_the_day_three_months_after_signup():
    customers = [_customer("C001", (2024, 1, 15))]

    # The checkpoint is 2024-04-15: ending on it still counts as active.
    on_the_day = [_subscription("C001", (2024, 1, 15), (2024, 4, 15))]
    one_day_short = [_subscription("C001", (2024, 1, 15), (2024, 4, 14))]

    assert calculate_signup_cohorts(customers, on_the_day)[
        "active_after_3_months"
    ].tolist() == [1]
    assert calculate_signup_cohorts(customers, one_day_short)[
        "active_after_3_months"
    ].tolist() == [0]


def test_checkpoint_is_clamped_to_the_end_of_a_shorter_month():
    customers = [_customer("C001", (2023, 11, 30))]

    # 3 months after 2023-11-30 is 2024-02-29, not an overflow into March.
    subscriptions = [_subscription("C001", (2023, 11, 30), (2024, 2, 29))]

    assert calculate_signup_cohorts(customers, subscriptions)[
        "active_after_3_months"
    ].tolist() == [1]


def test_subscription_starting_after_the_checkpoint_does_not_retain():
    customers = [_customer("C001", (2024, 1, 1))]
    subscriptions = [_subscription("C001", (2024, 5, 1), None)]

    assert calculate_signup_cohorts(customers, subscriptions)[
        "active_after_3_months"
    ].tolist() == [0]


def test_customer_without_any_subscription_does_not_retain():
    customers = [_customer("C001", (2024, 1, 1))]

    cohorts = calculate_signup_cohorts(customers, [])

    assert cohorts["cohort_size"].tolist() == [1]
    assert cohorts["active_after_3_months"].tolist() == [0]
    assert cohorts["retention_rate_3m"].tolist() == [0.0]


def test_customer_is_counted_once_despite_several_active_subscriptions():
    customers = [_customer("C001", (2024, 1, 1))]
    subscriptions = [
        _subscription("C001", (2024, 1, 1), None),
        _subscription("C001", (2024, 2, 1), None),
    ]

    assert calculate_signup_cohorts(customers, subscriptions)[
        "active_after_3_months"
    ].tolist() == [1]


def test_no_customers_gives_an_empty_frame():
    cohorts = calculate_signup_cohorts([], [])

    assert cohorts.empty
    assert list(cohorts.columns) == [
        "cohort_size",
        "active_after_3_months",
        "retention_rate_3m",
    ]
