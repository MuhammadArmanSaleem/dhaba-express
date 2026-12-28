"""GET /reports/sales for staff. (Milestone 7)"""

from collections import Counter

from fastapi import APIRouter
from sqlmodel import select

from app.database import SessionDep
from app.models import Order
from app.schemas import SalesReport
from app.security import StaffUser

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/sales", response_model=SalesReport)
def sales_report(staff: StaffUser, session: SessionDep) -> SalesReport:
    orders = session.exec(select(Order)).all()
    by_status = dict(sorted(Counter(order.status for order in orders).items()))
    delivered = [order for order in orders if order.status == "delivered"]
    quantities = Counter(item.dish_name for order in delivered for item in order.items)
    return SalesReport(
        orders=len(orders),
        by_status=by_status,
        revenue=sum(order.total for order in delivered),
        best_seller=quantities.most_common(1)[0][0] if quantities else None,
    )
