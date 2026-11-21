from typing import Optional
import uuid

from sqlalchemy.orm import Session

from database.models.customers import Customer

#Create a new customer.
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
    db.commit()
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
def get_all_customers(db: Session) -> list[Customer]:
    return db.query(Customer).all()

#Update a customer.
def update_customer(
    db: Session,
    customer: Customer
) -> Customer:
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer

#Delete a customer.
def delete_customer(
    db: Session,
    customer: Customer
) -> Customer:
    db.delete(customer)
    db.commit()
    return customer
