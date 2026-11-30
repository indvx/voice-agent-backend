import logging
from typing import Optional
import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ResourceConflictError
from app.database.cruds import customers as customer_crud
from app.database.models.customers import Customer
from app.enumeration.customers import ContactPreference

logger = logging.getLogger(__name__)


class CustomerService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_by_id(self, customer_id: uuid.UUID) -> Optional[Customer]:
        return customer_crud.get_customer_by_id(self.db, customer_id)

    def get_by_phone(self, phone_number: str) -> Optional[Customer]:
        return customer_crud.get_customer_by_phone(self.db, phone_number)

    def get_by_email(self, email: str) -> Optional[Customer]:
        return customer_crud.get_customer_by_email(self.db, email)

    def get_all(
        self, 
        search_query: str = None, 
        customer_id: uuid.UUID = None, 
        preferred_language: Optional[str] = None,
        contact_preference: Optional[ContactPreference] = None,
        sort_by: str = None, 
        sort_order: str = None, 
        page: int = 1, 
        limit: int = 10
    ) -> list[Customer]:
        if sort_order:
            sort_order = sort_order.strip().lower()
            if sort_order not in ("asc", "desc"):
                raise ValueError(f"Invalid sort_order: '{sort_order}'. Must be 'asc' or 'desc'")
        preferred_language = preferred_language.strip() or None if preferred_language else None
        contact_pref_value = (
            ContactPreference(contact_preference).value
            if contact_preference is not None
            else None
        )
        return customer_crud.get_all_customers(
            self.db, 
            search_query=search_query, 
            customer_id=customer_id, 
            preferred_language=preferred_language,
            contact_preference=contact_pref_value,
            sort_by=sort_by, 
            sort_order=sort_order, 
            page=page, 
            limit=limit
        )

    def create(
        self,
        phone_number: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
        preferred_language: Optional[str] = None,
        contact_preference: Optional[ContactPreference] = None,
    ) -> Customer:
        if not phone_number or not phone_number.strip():
            raise ValueError("Customer phone number cannot be empty")
        phone_number = phone_number.strip()
        name = name.strip() if name else None
        email = email.strip().lower() if email else None
        preferred_language = preferred_language.strip() or None if preferred_language else None
        contact_pref_value = (
            ContactPreference(contact_preference).value
            if contact_preference is not None
            else None
        )

        existing = self.get_by_phone(phone_number)
        if existing:
            raise ResourceConflictError(f"Customer with phone number {phone_number} already exists")

        logger.info("Creating customer with phone: %s", phone_number)
        return customer_crud.create_customer(
            db=self.db,
            phone_number=phone_number,
            name=name,
            email=email,
            preferred_language=preferred_language,
            contact_preference=contact_pref_value,
        )

    # Look up caller by phone number or register them on their first call
    def get_or_create_by_phone(
        self,
        phone_number: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
        preferred_language: Optional[str] = None,
        contact_preference: Optional[ContactPreference] = None,
    ) -> tuple[Customer, bool]:
        if not phone_number or not phone_number.strip():
            raise ValueError("Customer phone number cannot be empty")
        phone_number = phone_number.strip()

        customer = self.get_by_phone(phone_number)
        if customer:
            logger.info("Existing customer found: %s (%s)", customer.id, customer.phone_number)
            return customer, False

        logger.info("New caller (%s), creating customer record", phone_number)
        name = name.strip() if name else None
        email = email.strip().lower() if email else None
        preferred_language = preferred_language.strip() or None if preferred_language else None
        contact_pref_value = (
            ContactPreference(contact_preference).value
            if contact_preference is not None
            else None
        )
        customer = customer_crud.create_customer(
            db=self.db,
            phone_number=phone_number,
            name=name,
            email=email,
            preferred_language=preferred_language,
            contact_preference=contact_pref_value,
        )
        return customer, True

    def update(self, customer: Customer) -> Customer:
        return customer_crud.update_customer(self.db, customer)

    def delete(self, customer: Customer) -> Customer:
        return customer_crud.delete_customer(self.db, customer)

    def update_customer_details(
        self,
        customer_id: uuid.UUID,
        phone_number: Optional[str] = None,
        name: Optional[str] = None,
        email: Optional[str] = None,
        preferred_language: Optional[str] = None,
        contact_preference: Optional[ContactPreference] = None,
    ) -> Optional[Customer]:
        customer = self.get_by_id(customer_id)

        if not customer:
            logger.warning("Customer not found: %s", customer_id)
            return None

        if phone_number is not None:
            new_phone = phone_number.strip()
            if not new_phone:
                raise ValueError("Customer phone number cannot be empty")
            if new_phone != customer.phone_number:
                # Ensure the new number isn't already assigned to another customer
                existing = self.get_by_phone(new_phone)
                if existing and existing.id != customer.id:
                    raise ResourceConflictError(f"Customer with phone number {new_phone} already exists")
                customer.phone_number = new_phone

        if name is not None:
            name = name.strip()
            if not name:
                raise ValueError("Customer name cannot be empty")
            customer.name = name

        if email is not None:
            email = email.strip().lower()
            if not email:
                raise ValueError("Customer email cannot be empty")
            customer.email = email

        if preferred_language is not None and preferred_language.strip():
            customer.preferred_language = preferred_language.strip()

        if contact_preference is not None and contact_preference.strip():
            customer.contact_preference = ContactPreference(contact_preference).value

        return self.update(customer)