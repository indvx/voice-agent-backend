import logging
from typing import Optional
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database.models.customers import Customer

# Create a new customer.
def create_customer(
    db: Session,
    phone_number: str,
    name: Optional[str] = None,
    email: Optional[str] = None,
) -> Customer:
    customer = Customer(
        phone_number=phone_number,
        name=name,
        email=email,
    )
    db.add(customer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    db.refresh(customer)
    return customer

#Get a customer by phone number.
def get_customer_by_phone(
    db: Session,
    phone_number: str
) -> Optional[Customer]:
    return db.query(Customer).filter(Customer.phone_number == phone_number).first()

#Get a customer by email.
def get_customer_by_email(
    db: Session,
    email: str
) -> Optional[Customer]:
    return db.query(Customer).filter(Customer.email == email).first()

#Get a customer by id.
def get_customer_by_id(
    db: Session,
    id: uuid.UUID
) -> Optional[Customer]:
    return db.query(Customer).filter(Customer.id == id).first()

#Get all customers.
def get_all_customers(
    db: Session,
    search_query: str | None = None,
    customer_id: uuid.UUID | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    page: int = 1,
    limit: int = 10
) -> list[Customer]:
    #Basic query to get all customers.
    query = db.query(Customer)
    
    #Filter by search query.
    if search_query and search_query.strip():
        search_query = '%' + search_query.strip() + '%'
        query = query.filter(
            Customer.name.ilike(search_query) |
            Customer.email.ilike(search_query) |
            Customer.phone_number.ilike(search_query)
        )
    
    #Filter by customer id.
    if customer_id:
        query = query.filter(Customer.id == customer_id)

    # Filter by sort_by with strict column whitelist validation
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
    
    # Filter by page and limit
    if page:
        if page <= 0:
            page = 1
        if limit <= 0:
            limit = 10
        query = query.offset((page - 1) * limit)

    query = query.limit(limit)
    return query.all()

# Update a customer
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

# Delete a customer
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
