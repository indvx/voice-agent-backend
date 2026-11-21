import logging
from typing import Optional
import uuid

from sqlalchemy.orm import Session

from database.cruds import customers as customer_crud
from database.models.customers import Customer

logger = logging.getLogger(__name__)


class CustomerService:
    def __init__(self, db: Session):
        self.db = db
    
    def __del__(self):
        self.db.close()

    def get_by_id(self, customer_id: uuid.UUID) -> Optional[Customer]:
        return customer_crud.get_customer_by_id(self.db, customer_id)

    def get_by_phone(self, phone_number: str) -> Optional[Customer]:
        return customer_crud.get_customer_by_phone(self.db, phone_number)

    def get_by_email(self, email: str) -> Optional[Customer]:
        return customer_crud.get_customer_by_email(self.db, email)

    def get_all(self) -> list[Customer]:
        return customer_crud.get_all_customers(self.db)

    def create(
        self,
        phone_number: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
    ) -> Customer:
        logger.info("Creating customer with phone: %s", phone_number)
        return customer_crud.create_customer(
            db=self.db,
            phone_number=phone_number,
            name=name,
            email=email,
        )

    # Fetch customer by phone or create if not present.
    def get_or_create_by_phone(
        self,
        phone_number: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
    ) -> tuple[Customer, bool]:
        customer = self.get_by_phone(phone_number)
        if customer:
            logger.info("Existing customer found: %s (%s)", customer.id, customer.phone_number)
            return customer, False

        logger.info("New caller (%s), creating customer record", phone_number)
        customer = self.create(phone_number=phone_number, name=name, email=email)
        return customer, True

    def update(self, customer: Customer) -> Customer:
        return customer_crud.update_customer(self.db, customer)

    def delete(self, customer: Customer) -> Customer:
        return customer_crud.delete_customer(self.db, customer)
