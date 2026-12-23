import pydantic
import datetime


class Customer(pydantic.BaseModel):
    customer_id: str
    signup_date: datetime.date
    country: str | None

