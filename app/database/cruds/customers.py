import logging
from typing import Optional
import uuid

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.models.customers import Customer

def create_customer(
    db: Session,
    phone_number: str,
    name: Optional[str] = None,
    email: Optional[str] = None,
    preferred_language: Optional[str] = None,
    contact_preference: Optional[str] = None,
) -> Customer:
    customer = Customer(
        phone_number=phone_number,
        name=name,
        email=email,
        preferred_language=preferred_language,
        contact_preference=contact_preference,
    )
    db.add(customer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    db.refresh(customer)
    return customer


def get_customer_by_phone(
    db: Session,
    phone_number: str
) -> Optional[Customer]:
    return db.query(Customer).filter(Customer.phone_number == phone_number).first()


def get_customer_by_email(
    db: Session,
    email: str
) -> Optional[Customer]:
    return db.query(Customer).filter(Customer.email == email).first()


def get_customer_by_id(
    db: Session,
    id: uuid.UUID
) -> Optional[Customer]:
    return db.query(Customer).filter(Customer.id == id).first()


def get_all_customers(
    db: Session,
    search_query: str | None = None,
    customer_id: uuid.UUID | None = None,
    preferred_language: str | None = None,
    contact_preference: str | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    page: int = 1,
    limit: int = 10
) -> list[Customer]:
    query = db.query(Customer)
    
    # Search across name, email, and phone number
    if search_query and search_query.strip():
        search_query = '%' + search_query.strip() + '%'
        query = query.filter(
            Customer.name.ilike(search_query) |
            Customer.email.ilike(search_query) |
            Customer.phone_number.ilike(search_query)
        )
    
    if customer_id:
        query = query.filter(Customer.id == customer_id)

    if preferred_language and preferred_language.strip():
        query = query.filter(
            func.lower(Customer.preferred_language) == preferred_language.strip().lower()
        )

    if contact_preference and contact_preference.strip():
        query = query.filter(Customer.contact_preference == contact_preference.strip().lower())

    # Allow sorting only on valid Customer table columns
    if sort_by:
        sort_by = sort_by.strip()
        if sort_by not in Customer.__table__.c.keys():
            raise ValueError(
                f"Invalid sort_by field: '{sort_by}'. Allowed fields are: {Customer.__table__.c.keys()}"
            )
        if sort_order == "desc":
            query = query.order_by(getattr(Customer, sort_by).desc())
        else:
            query = query.order_by(getattr(Customer, sort_by))
    
    # Clamp page and limit so invalid values can't pull unbounded rows
    if page:
        if page <= 0:
            page = 1
        if limit <= 0:
            limit = 10
        query = query.offset((page - 1) * limit)

    query = query.limit(limit)
    return query.all()


def update_customer(
    db: Session,
    customer: Customer
) -> Customer:
    db.add(customer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    db.refresh(customer)
    return customer


def delete_customer(
    db: Session,
    customer: Customer
) -> Customer:
    db.delete(customer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    return customer
