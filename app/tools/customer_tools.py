import logging

from pipecat.services.llm_service import FunctionCallParams

from core.database import SessionLocal
from services.customer_service import CustomerService

logger = logging.getLogger(__name__)


async def get_customer_information(params: FunctionCallParams):
    """Retrieve the current customer's saved information."""

    customer_id = params.app_resources.get("customer_id")

    logger.info("Getting customer information. ID: %s", customer_id)

    if not customer_id:
        await params.result_callback({
            "success": False,
            "message": "Customer ID not found",
        })
        return

    db = SessionLocal()

    try:
        service = CustomerService(db)
        customer = service.get_by_id(customer_id)

        if not customer:
            result = {
                "success": False,
                "message": "Customer not found",
            }
        else:
            result = {
                "success": True,
                "customer": {
                    "name": customer.name,
                    "phone_number": customer.phone_number,
                    "email": customer.email,
                },
            }

    except Exception:
        logger.exception("Failed to get customer information")
        result = {
            "success": False,
            "message": "Failed to retrieve customer information",
        }

    finally:
        db.close()

    logger.info("Customer information retrieved")
    await params.result_callback(result)


async def check_missing_customer_details(params: FunctionCallParams):
    """Check which customer details are missing."""

    customer_id = params.app_resources.get("customer_id")

    if not customer_id:
        await params.result_callback({
            "success": False,
            "message": "Customer ID not found",
        })
        return

    db = SessionLocal()

    try:
        service = CustomerService(db)
        customer = service.get_by_id(customer_id)

        if not customer:
            result = {
                "success": False,
                "message": "Customer not found",
            }
        else:
            missing_fields = []

            if not customer.name:
                missing_fields.append("name")

            if not customer.email:
                missing_fields.append("email")

            result = {
                "success": True,
                "missing_fields": missing_fields,
                "is_complete": len(missing_fields) == 0,
            }

    except Exception:
        logger.exception("Failed to check customer details")
        result = {
            "success": False,
            "message": "Failed to check customer details",
        }

    finally:
        db.close()

    await params.result_callback(result)


async def update_customer_information(
    params: FunctionCallParams,
    name: str | None = None,
    email: str | None = None,
):
    """Update customer information after the customer confirms the details."""

    customer_id = params.app_resources.get("customer_id")

    if not customer_id:
        await params.result_callback({
            "success": False,
            "message": "Customer ID not found",
        })
        return

    db = SessionLocal()

    try:
        service = CustomerService(db)
        customer = service.get_by_id(customer_id)

        if not customer:
            result = {
                "success": False,
                "message": "Customer not found",
            }

        elif name is None and email is None:
            result = {
                "success": False,
                "message": "No customer information provided",
            }

        elif name is not None and not name.strip():
            result = {
                "success": False,
                "message": "Invalid customer name",
            }

        elif email is not None and not email.strip():
            result = {
                "success": False,
                "message": "Invalid customer email",
            }

        else:
            if name is not None:
                customer.name = name.strip()

            if email is not None:
                customer.email = email.strip().lower()

            service.update(customer)

            result = {
                "success": True,
                "message": "Customer information updated successfully",
            }

    except Exception:
        db.rollback()
        logger.exception("Customer update failed")

        result = {
            "success": False,
            "message": "Failed to update customer information",
        }

    finally:
        db.close()

    await params.result_callback(result)