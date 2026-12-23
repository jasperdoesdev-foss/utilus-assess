import pydantic
import datetime

class Subscription(pydantic.BaseModel):
    customer_id: str
    start_date: datetime.date
    end_date: datetime.date | None
    plan: str
    monthly_price: float
