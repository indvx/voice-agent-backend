import logging
from typing import List, Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.enumeration.customers import ContactPreference
from app.schemas.customers import CreateCustomer, CustomerResponse, UpdateCustomer
from app.services.customer_service import CustomerService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/customers",
    tags=["Customers"],
)


@router.post(
    "/",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create customer",
)
def create_customer(
    customer_in: CreateCustomer,
    db: Session = Depends(get_db),
):
    customer_service = CustomerService(db)
    return customer_service.create(
        phone_number=customer_in.phone_number,
        name=customer_in.name,
        email=customer_in.email,
        preferred_language=customer_in.preferred_language,
        contact_preference=customer_in.contact_preference,
    )


@router.get(
    "/",
    response_model=List[CustomerResponse],
    summary="Get all customers",
)
def get_all_customers(
    search_query: Optional[str] = Query(None, description="Search query for customer name or phone number"),
    customer_id: Optional[UUID] = Query(None, description="Customer ID"),
    preferred_language: Optional[str] = Query(None, description="Filter by preferred language"),
    contact_preference: Optional[ContactPreference] = Query(
        None,
        description="Filter by post-call contact preference (call, email, sms)",
    ),
    sort_by: str = Query("created_at", description="Field to sort by"),
    sort_order: Literal["asc", "desc"] = Query("desc", description="Sort order (asc or desc)"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    customer_service = CustomerService(db)
    return customer_service.get_all(
        search_query=search_query,
        customer_id=customer_id,
        preferred_language=preferred_language,
        contact_preference=contact_preference,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        limit=limit,
    )


@router.get(
    "/phone/{phone_number:str}",
    response_model=CustomerResponse,
    summary="Get customer by phone number",
)
def get_customer_by_phone_number(
    phone_number: str,
    db: Session = Depends(get_db),
):
    customer_service = CustomerService(db)
    customer = customer_service.get_by_phone(phone_number)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with phone number {phone_number} not found",
        )
    return customer


@router.get(
    "/{customer_id}",
    response_model=CustomerResponse,
    summary="Get customer by ID",
)
def get_customer_by_id(
    customer_id: UUID,
    db: Session = Depends(get_db),
):
    customer_service = CustomerService(db)
    customer = customer_service.get_by_id(customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with id {customer_id} not found",
        )
    return customer


@router.patch(
    "/{customer_id}",
    response_model=CustomerResponse,
    summary="Update customer details",
)
def update_customer_details(
    customer_id: UUID,
    customer_in: UpdateCustomer,
    db: Session = Depends(get_db),
):
    customer_service = CustomerService(db)
    customer = customer_service.update_customer_details(
        customer_id=customer_id,
        phone_number=customer_in.phone_number,
        name=customer_in.name,
        email=customer_in.email,
        preferred_language=customer_in.preferred_language,
        contact_preference=customer_in.contact_preference,
    )
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with id {customer_id} not found",
        )
    return customer


@router.delete(
    "/{customer_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete customer",
)
def delete_customer(
    customer_id: UUID,
    db: Session = Depends(get_db),
):
    customer_service = CustomerService(db)
    customer = customer_service.get_by_id(customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with id {customer_id} not found",
        )

    customer_service.delete(customer)
    logger.info("Deleted customer %s", customer_id)
    return None
