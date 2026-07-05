from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


app = FastAPI(title="Dedicated Desks Booking API")


# =========================
# ENUM
# =========================

class DeskStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    MAINTENANCE = "MAINTENANCE"


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    CANCELLED = "CANCELLED"


# =========================
# DATA
# =========================

desks = [
    {"id": 1, "desk_number": "DSK-A-01", "zone": "Zone A - Quiet Space", "price_per_day": 150000.0, "status": "AVAILABLE"},
    {"id": 2, "desk_number": "DSK-B-02", "zone": "Zone B - Creative", "price_per_day": 200000.0, "status": "AVAILABLE"},
    {"id": 3, "desk_number": "DSK-C-03", "zone": "Zone C - Panoramic", "price_per_day": 250000.0, "status": "MAINTENANCE"}
]

bookings = [
    {
        "id": 1,
        "desk_id": 1,
        "customer_name": "Nguyen Van A",
        "booking_date": "2026-07-01",
        "payment_status": "PAID"
    }
]


# =========================
# SCHEMA
# =========================

class DeskCreate(BaseModel):
    desk_number: str = Field(..., min_length=1)
    zone: str = Field(..., min_length=1)
    price_per_day: float = Field(..., gt=0)
    status: DeskStatus


class DeskUpdate(BaseModel):
    desk_number: str = Field(..., min_length=1)
    zone: str = Field(..., min_length=1)
    price_per_day: float = Field(..., gt=0)
    status: DeskStatus


class BookingCreate(BaseModel):
    desk_id: int
    customer_name: str = Field(..., min_length=1)
    booking_date: str
    payment_status: PaymentStatus


# =========================
# HELPER
# =========================

def find_desk_by_id(desk_id: int):
    for desk in desks:
        if desk["id"] == desk_id:
            return desk
    return None


def is_duplicate_desk_number(desk_number: str, ignore_id: Optional[int] = None):
    for desk in desks:
        if desk["desk_number"].lower() == desk_number.lower():
            if ignore_id is None or desk["id"] != ignore_id:
                return True
    return False


def get_next_desk_id():
    if len(desks) == 0:
        return 1
    return max(desk["id"] for desk in desks) + 1


def get_next_booking_id():
    if len(bookings) == 0:
        return 1
    return max(booking["id"] for booking in bookings) + 1


# =========================
# DESKS API
# =========================

@app.post("/desks", status_code=status.HTTP_201_CREATED)
def create_desk(data: DeskCreate):
    if is_duplicate_desk_number(data.desk_number):
        raise HTTPException(
            status_code=400,
            detail="Desk number already exists"
        )

    new_desk = {
        "id": get_next_desk_id(),
        "desk_number": data.desk_number,
        "zone": data.zone,
        "price_per_day": data.price_per_day,
        "status": data.status
    }

    desks.append(new_desk)

    return new_desk


@app.get("/desks")
def get_desks(
    zone_keyword: Optional[str] = Query(None),
    max_price: Optional[float] = Query(None, gt=0),
    status_filter: Optional[DeskStatus] = Query(None, alias="status")
):
    result = desks

    if zone_keyword is not None:
        result = [
            desk for desk in result
            if zone_keyword.lower() in desk["zone"].lower()
        ]

    if max_price is not None:
        result = [
            desk for desk in result
            if desk["price_per_day"] <= max_price
        ]

    if status_filter is not None:
        result = [
            desk for desk in result
            if desk["status"] == status_filter
        ]

    return result


@app.get("/desks/{desk_id}")
def get_desk_detail(desk_id: int):
    desk = find_desk_by_id(desk_id)

    if desk is None:
        raise HTTPException(status_code=404, detail="Desk not found")

    return desk


@app.put("/desks/{desk_id}")
def update_desk(desk_id: int, data: DeskUpdate):
    desk = find_desk_by_id(desk_id)

    if desk is None:
        raise HTTPException(status_code=404, detail="Desk not found")

    if is_duplicate_desk_number(data.desk_number, ignore_id=desk_id):
        raise HTTPException(
            status_code=400,
            detail="Desk number already exists"
        )

    desk["desk_number"] = data.desk_number
    desk["zone"] = data.zone
    desk["price_per_day"] = data.price_per_day
    desk["status"] = data.status

    return {
        "message": "Desk updated successfully",
        "data": desk
    }


@app.delete("/desks/{desk_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_desk(desk_id: int):
    desk = find_desk_by_id(desk_id)

    if desk is None:
        raise HTTPException(status_code=404, detail="Desk not found")

    desks.remove(desk)

    return None


# =========================
# BOOKINGS API
# =========================

@app.post("/bookings", status_code=status.HTTP_201_CREATED)
def create_booking(data: BookingCreate):
    desk = find_desk_by_id(data.desk_id)

    if desk is None:
        raise HTTPException(status_code=404, detail="Desk not found")

    if desk["status"] != "AVAILABLE":
        raise HTTPException(
            status_code=400,
            detail="Desk is not available for booking"
        )

    is_overbooked = any(
        booking["desk_id"] == data.desk_id
        and booking["booking_date"] == data.booking_date
        for booking in bookings
    )

    if is_overbooked:
        raise HTTPException(
            status_code=400,
            detail="This desk has already been booked on this date"
        )

    new_booking = {
        "id": get_next_booking_id(),
        "desk_id": data.desk_id,
        "customer_name": data.customer_name,
        "booking_date": data.booking_date,
        "payment_status": data.payment_status
    }

    bookings.append(new_booking)

    return new_booking


@app.get("/bookings")
def get_bookings():
    return bookings