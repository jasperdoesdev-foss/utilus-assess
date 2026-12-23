import datetime

from utilus_assessment.models.subscriptions import Subscription
from utilus_assessment.services.calculations import (
    calculate_churned_customers_by_month,
    calculate_churned_customers_for_month,
    calculate_mrr_by_month,
    calculate_mrr_for_month,
)


def _subscription(start, end, monthly_price=10.0):
    return Subscription(
        customer_id="C001",
        start_date=datetime.date(*start),
        end_date=datetime.date(*end) if end else None,
        plan="basic",
        monthly_price=monthly_price,
    )


def test_sums_prices_of_subscriptions_active_in_the_month():
    subscriptions = [
        _subscription((2024, 1, 2), (2024, 3, 31), 30),
        _subscription((2024, 2, 1), (2024, 2, 29), 20),
    ]

    assert calculate_mrr_for_month(subscriptions, 2024, 2) == 50.0


def test_subscription_counts_in_its_first_and_last_month():
    subscriptions = [_subscription((2024, 1, 31), (2024, 3, 1), 30)]

    assert calculate_mrr_for_month(subscriptions, 2023, 12) == 0.0
    assert calculate_mrr_for_month(subscriptions, 2024, 1) == 30.0
    assert calculate_mrr_for_month(subscriptions, 2024, 2) == 30.0
    assert calculate_mrr_for_month(subscriptions, 2024, 3) == 30.0
    assert calculate_mrr_for_month(subscriptions, 2024, 4) == 0.0


def test_open_ended_subscription_stays_active():
    subscriptions = [_subscription((2024, 1, 2), None, 50)]

    assert calculate_mrr_for_month(subscriptions, 2024, 1) == 50.0
    assert calculate_mrr_for_month(subscriptions, 2030, 12) == 50.0


def test_mrr_by_month_covers_every_month_in_range():
    subscriptions = [
        _subscription((2023, 11, 15), (2024, 1, 10), 30),
        _subscription((2024, 1, 1), (2024, 1, 31), 20),
    ]

    assert calculate_mrr_by_month(subscriptions) == {
        (2023, 11): 30.0,
        (2023, 12): 30.0,
        (2024, 1): 50.0,
    }


def test_mrr_by_month_with_only_open_ended_subscriptions():
    subscriptions = [
        _subscription((2024, 1, 5), None, 50),
        _subscription((2024, 3, 1), None, 20),
    ]

    assert calculate_mrr_by_month(subscriptions) == {
        (2024, 1): 50.0,
        (2024, 2): 50.0,
        (2024, 3): 70.0,
    }


def test_mrr_by_month_of_no_subscriptions_is_empty():
    assert calculate_mrr_by_month([]) == {}


def _subscription_for(customer_id, start, end, monthly_price=10.0):
    return Subscription(
        customer_id=customer_id,
        start_date=datetime.date(*start),
        end_date=datetime.date(*end) if end else None,
        plan="basic",
        monthly_price=monthly_price,
    )


def test_ended_subscription_without_renewal_is_a_churn_event():
    subscriptions = [_subscription_for("C001", (2024, 1, 1), (2024, 3, 31))]

    assert calculate_churned_customers_for_month(subscriptions, 2024, 3) == 1
    assert calculate_churned_customers_for_month(subscriptions, 2024, 4) == 0


def test_open_ended_subscription_never_churns():
    subscriptions = [_subscription_for("C001", (2024, 1, 1), None)]

    assert calculate_churned_customers_by_month(subscriptions) == {(2024, 1): 0}


def test_renewal_within_30_days_is_not_churn():
    subscriptions = [
        _subscription_for("C001", (2024, 1, 1), (2024, 3, 31)),
        _subscription_for("C001", (2024, 4, 1), None),
    ]

    assert calculate_churned_customers_for_month(subscriptions, 2024, 3) == 0


def test_renewal_window_boundaries():
    on_the_last_day = [
        _subscription_for("C001", (2024, 1, 1), (2024, 3, 31)),
        _subscription_for("C001", (2024, 4, 30), None),
    ]
    one_day_late = [
        _subscription_for("C001", (2024, 1, 1), (2024, 3, 31)),
        _subscription_for("C001", (2024, 5, 1), None),
    ]

    assert calculate_churned_customers_for_month(on_the_last_day, 2024, 3) == 0
    assert calculate_churned_customers_for_month(one_day_late, 2024, 3) == 1


def test_zero_length_subscription_does_not_renew_itself():
    subscriptions = [_subscription_for("C001", (2024, 2, 5), (2024, 2, 5))]

    assert calculate_churned_customers_for_month(subscriptions, 2024, 2) == 1


def test_customer_ending_twice_in_a_month_is_counted_once():
    subscriptions = [
        _subscription_for("C001", (2024, 1, 1), (2024, 3, 10)),
        _subscription_for("C001", (2024, 1, 1), (2024, 3, 31)),
    ]

    assert calculate_churned_customers_for_month(subscriptions, 2024, 3) == 1


def test_churn_by_month_counts_distinct_customers_per_month():
    subscriptions = [
        _subscription_for("C001", (2024, 1, 1), (2024, 1, 31)),
        _subscription_for("C002", (2024, 1, 1), (2024, 3, 31)),
        _subscription_for("C003", (2024, 1, 1), (2024, 3, 15)),
    ]

    assert calculate_churned_customers_by_month(subscriptions) == {
        (2024, 1): 1,
        (2024, 2): 0,
        (2024, 3): 2,
    }


def test_churn_by_month_of_no_subscriptions_is_empty():
    assert calculate_churned_customers_by_month([]) == {}


def test_overlapping_renewal_is_not_churn():
    subscriptions = [
        _subscription_for("C001", (2024, 6, 18), (2024, 7, 15)),
        _subscription_for("C001", (2024, 7, 1), (2024, 8, 1)),
    ]

    assert calculate_churned_customers_for_month(subscriptions, 2024, 7) == 0
    # The overlapping subscription itself still ends without a renewal.
    assert calculate_churned_customers_for_month(subscriptions, 2024, 8) == 1


def test_overlapping_open_ended_subscription_is_not_churn():
    subscriptions = [
        _subscription_for("C001", (2024, 1, 1), (2024, 3, 31)),
        _subscription_for("C001", (2024, 2, 1), None),
    ]

    assert calculate_churned_customers_by_month(subscriptions) == {
        (2024, 1): 0,
        (2024, 2): 0,
        (2024, 3): 0,
    }


def test_earlier_subscription_does_not_prevent_churn():
    subscriptions = [
        _subscription_for("C001", (2024, 1, 1), (2024, 1, 31)),
        _subscription_for("C001", (2024, 2, 1), (2024, 3, 31)),
    ]

    # The January subscription is renewed in February, the February one is not.
    assert calculate_churned_customers_for_month(subscriptions, 2024, 1) == 0
    assert calculate_churned_customers_for_month(subscriptions, 2024, 3) == 1


def test_fully_contained_subscription_does_not_prevent_churn():
    subscriptions = [
        _subscription_for("C001", (2024, 1, 1), (2024, 3, 31)),
        _subscription_for("C001", (2024, 2, 1), (2024, 2, 20)),
    ]

    assert calculate_churned_customers_for_month(subscriptions, 2024, 3) == 1
