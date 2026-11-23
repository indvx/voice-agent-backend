import logging
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from core.database import get_db
from schemas.calls import CallResponse
from schemas.customers import CreateCustomer, CustomerResponse, UpdateCustomer
from services.call_service import CallService
from services.customer_service import CustomerService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/customers",
    tags=["Customers"],
    responses={
        404: {"description": "Customer not found"},
    },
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
    existing = customer_service.get_by_phone(customer_in.phone_number)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Customer with phone number {customer_in.phone_number} already exists",
        )

    customer = customer_service.create(
        phone_number=customer_in.phone_number,
        name=customer_in.name,
        email=customer_in.email,
    )
    logger.info("Created customer %s (%s)", customer.id, customer.phone_number)
    return customer


@router.get(
    "/",
    response_model=List[CustomerResponse],
    summary="Get all customers",
)
def get_all_customers(
    search_query: str = Query(None, description="Search query for customer name or phone number"),
    customer_id: UUID = Query(None, description="Customer ID"),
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
def get_customer_by_phone(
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
    "/{customer_id:str}",
    response_model=CustomerResponse,
    summary="Get customer by ID",
)
def get_customer(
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
    "/{customer_id:str}",
    response_model=CustomerResponse,
    summary="Update customer details",
)
def update_customer(
    customer_id: UUID,
    customer_in: UpdateCustomer,
    db: Session = Depends(get_db),
):
    customer_service = CustomerService(db)
    customer = customer_service.get_by_id(customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with id {customer_id} not found",
        )

    if customer_in.phone_number and customer_in.phone_number != customer.phone_number:
        existing = customer_service.get_by_phone(customer_in.phone_number)
        if existing and existing.id != customer.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Customer with phone number {customer_in.phone_number} already exists",
            )
        customer.phone_number = customer_in.phone_number

    if customer_in.name is not None:
        customer.name = customer_in.name
    if customer_in.email is not None:
        customer.email = customer_in.email

    updated = customer_service.update(customer)
    logger.info("Updated customer %s", customer_id)
    return updated


@router.delete(
    "/{customer_id:str}",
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


@router.get(
    "/{customer_id:str}/calls",
    response_model=List[CallResponse],
    summary="Get all calls for customer",
)
def get_customer_calls(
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

    call_service = CallService(db)
    return call_service.get_calls_by_customer(customer_id)
