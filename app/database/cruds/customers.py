from sqlalchemy.orm import Session
from models.customers import Customer
import uuid


def create_customer(db: Session, name: str, email: str) -> Customer:
    """Create a new customer"""
    new_id = uuid.uuid4()
    while get_customer_by_id(db, new_id):
        new_id = uuid.uuid4()

    customer = Customer(id=new_id, name=name, email=email)
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer


def get_customer_by_email(db: Session, email: str) -> Customer:
    """Get a customer by email"""
    return db.query(Customer).filter(Customer.email == email).first()


def get_customer_by_id(db: Session, id: uuid.UUID) -> Customer:
    """Get a customer by id"""
    return db.query(Customer).filter(Customer.id == id).first()


def get_all_customers(db: Session) -> list[Customer]:
    """Get all customers"""
    return db.query(Customer).all()


def update_customer(db: Session, customer: Customer) -> Customer:
    """Update a customer"""
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer


def delete_customer(db: Session, customer: Customer) -> Customer:
    """Delete a customer"""
    db.delete(customer)
    db.commit()
    return customer


