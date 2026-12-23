import pandas as pd

from utilus_assessment.models.customers import Customer
from utilus_assessment.models.subscriptions import Subscription
from utilus_assessment.services.converters import to_dataframe

_RENEWAL_WINDOW = pd.Timedelta(days=30)
_RETENTION_HORIZON = pd.DateOffset(months=3)


def _active_months(frame: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Returns the first and last month each subscription is active in.

    Open ended subscriptions (no end_date) get NaT as their last month, meaning
    "no end": callers either compare with isna() or fill it with a horizon.
    """
    return (
        frame["start_date"].dt.to_period("M"),
        frame["end_date"].dt.to_period("M"),
    )


def _month_range(first_month: pd.Series, last_month: pd.Series) -> pd.PeriodIndex:
    """Returns every calendar month the subscriptions span, in chronological order.

    Runs from the earliest start month up to the latest end month, or the latest
    start month when that is later, since open ended subscriptions have no end.
    """
    horizon = first_month.max()
    if last_month.notna().any():
        horizon = max(horizon, last_month.max())

    return pd.period_range(first_month.min(), horizon, freq="M")


def calculate_mrr_for_month(subscriptions: list[Subscription], year: int, month: int) -> float:
    """Sums the monthly_price of every subscription active in the given month.

    A subscription is active in a month when it started in or before that month
    and had not ended before it. Subscriptions without an end_date are open
    ended, and stay active indefinitely.
    """
    frame = to_dataframe(subscriptions, Subscription)
    if frame.empty:
        return 0.0

    month_period = pd.Period(year=year, month=month, freq="M")
    first_month, last_month = _active_months(frame)
    active = (first_month <= month_period) & (
        last_month.isna() | (last_month >= month_period)
    )

    return float(frame.loc[active, "monthly_price"].sum())


def calculate_mrr_by_month(
    subscriptions: list[Subscription],
) -> dict[tuple[int, int], float]:
    """Calculates the MRR of every calendar month the subscriptions span.

    Returns a {(year, month): mrr} mapping in chronological order, covering every
    month from the earliest start_date up to the latest end_date (or the latest
    start_date, whichever is later, since open ended subscriptions have no end).
    """
    frame = to_dataframe(subscriptions, Subscription)
    if frame.empty:
        return {}

    first_month, last_month = _active_months(frame)
    months = _month_range(first_month, last_month)
    last_month = last_month.fillna(months[-1])

    return {
        (month.year, month.month): float(
            frame.loc[
                (first_month <= month) & (last_month >= month), "monthly_price"
            ].sum()
        )
        for month in months
    }


def _churn_events(frame: pd.DataFrame) -> pd.DataFrame:
    """Returns the ended subscriptions that count as a churn event.

    An ended subscription is a churn event unless the same customer has another
    subscription that carries on from it: one that starts no later than 30 days
    after its end_date and outlasts it. That covers a renewal in the 30 days
    after the end, a same day switch of plans, and an overlapping subscription
    taken out before the old one lapsed. A subscription cannot renew itself, nor
    can one that ended earlier revive the customer.
    """
    frame = frame.reset_index(names="subscription_id")
    ended = frame[frame["end_date"].notna()]

    pairs = ended.merge(frame, on="customer_id", suffixes=("", "_other"))
    renewed = (
        (pairs["start_date_other"] <= pairs["end_date"] + _RENEWAL_WINDOW)
        & (
            pairs["end_date_other"].isna()
            | (pairs["end_date_other"] > pairs["end_date"])
        )
    )

    return ended[~ended["subscription_id"].isin(pairs.loc[renewed, "subscription_id"])]


def calculate_churned_customers_for_month(
    subscriptions: list[Subscription], year: int, month: int
) -> int:
    """Counts the customers who churned in the given month.

    A customer churns in the month one of their subscriptions ends without a
    renewal. A customer whose subscriptions end several times in the same month
    is counted once.
    """
    frame = to_dataframe(subscriptions, Subscription)
    if frame.empty:
        return 0

    events = _churn_events(frame)
    month_period = pd.Period(year=year, month=month, freq="M")

    return int(
        events.loc[
            events["end_date"].dt.to_period("M") == month_period, "customer_id"
        ].nunique()
    )


def calculate_churned_customers_by_month(
    subscriptions: list[Subscription],
) -> dict[tuple[int, int], int]:
    """Counts the churned customers of every calendar month the subscriptions span.

    Returns a {(year, month): churned_customers} mapping in chronological order,
    over the same months as calculate_mrr_by_month, so months without any churn
    are present with a count of 0.
    """
    frame = to_dataframe(subscriptions, Subscription)
    if frame.empty:
        return {}

    events = _churn_events(frame)
    churned_per_month = events.groupby(
        events["end_date"].dt.to_period("M")
    )["customer_id"].nunique()

    return {
        (month.year, month.month): int(churned_per_month.get(month, 0))
        for month in _month_range(*_active_months(frame))
    }


def calculate_signup_cohorts(
    customers: list[Customer], subscriptions: list[Subscription]
) -> pd.DataFrame:
    """Groups customers into signup month cohorts and measures 3 month retention.

    Returns a frame indexed by signup month, with the columns cohort_size,
    active_after_3_months (customers holding a subscription that is active on the
    day exactly 3 months after their own signup_date) and retention_rate_3m.

    Months in which nobody signed up have no cohort, so they are absent rather
    than present with a size of 0.
    """
    customer_frame = to_dataframe(customers, Customer)
    subscription_frame = to_dataframe(subscriptions, Subscription)

    if customer_frame.empty:
        return pd.DataFrame(
            columns=["cohort_size", "active_after_3_months", "retention_rate_3m"],
            index=pd.PeriodIndex([], freq="M", name="signup_month"),
        )

    customer_frame = customer_frame.assign(
        signup_month=customer_frame["signup_date"].dt.to_period("M"),
        checkpoint=customer_frame["signup_date"] + _RETENTION_HORIZON,
    )

    pairs = customer_frame.merge(subscription_frame, on="customer_id", how="left")
    active = (pairs["start_date"] <= pairs["checkpoint"]) & (
        pairs["end_date"].isna() | (pairs["end_date"] >= pairs["checkpoint"])
    )
    active_customer_ids = pairs.loc[active, "customer_id"].unique()

    cohorts = (
        customer_frame.assign(
            retained=customer_frame["customer_id"].isin(active_customer_ids)
        )
        .groupby("signup_month")
        .agg(
            cohort_size=("customer_id", "size"),
            active_after_3_months=("retained", "sum"),
        )
        .astype(int)
    )
    cohorts["retention_rate_3m"] = (
        cohorts["active_after_3_months"] / cohorts["cohort_size"]
    )

    return cohorts
