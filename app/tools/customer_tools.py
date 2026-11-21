import logging

from pipecat.services.llm_service import FunctionCallParams

from core.database import SessionLocal
from services.customer_service import CustomerService

logger = logging.getLogger(__name__)

# Update customer information after the customer confirms the details.
async def update_customer_information(
    params: FunctionCallParams,
    name: str | None = None,
    email: str | None = None,
):
    customer_id = params.app_resources.get("customer_id")
    if not customer_id:
        return {
            "success": False,
            "message": "Customer ID not found",
        }

    db = SessionLocal()
    try:
        service = CustomerService(db)
        customer = service.get_by_id(customer_id)
        if not customer:
            return {"success": False, "message": "Customer not found"}

        if name is not None:
            if not name.strip():
                return {"success": False, "message": "Invalid customer name"}
            customer.name = name.strip()

        if email is not None:
            if not email.strip():
                return {"success": False, "message": "Invalid customer email"}
            customer.email = email.strip().lower()

        service.update(customer)

        return {"success": True, "message": "Customer information updated successfully"}

    except Exception:
        db.rollback()
        logger.exception("Customer update failed")

        return {"success": False, "message": "Failed to update customer information"}

    finally:
        db.close()

# Get the current customer's saved information.
async def get_customer_information(
    params: FunctionCallParams,
):
    customer_id = params.app_resources.get("customer_id")
    db = SessionLocal()
    try:
        service = CustomerService(db)
        customer = service.get_by_id(customer_id)

        if not customer:
            return {"success": False, "message": "Customer not found"}

        return {
            "success": True,
            "customer": {
                "name": customer.name,
                "phone_number": customer.phone_number,
                "email": customer.email,
            },
        }

    except Exception:
        logger.exception("Failed to get customer information")
        return {"success": False, "message": "Failed to retrieve customer information"}

    finally:
        db.close()

# Check which customer details are missing.
async def check_missing_customer_details(
    params: FunctionCallParams,
):
    customer_id = params.app_resources.get("customer_id")
    db = SessionLocal()
    try:
        service = CustomerService(db)
        customer = service.get_by_id(customer_id)
        if not customer:
            return {"success": False, "message": "Customer not found"}

        missing_fields = []
        if not customer.name:
            missing_fields.append("name")

        if not customer.email:
            missing_fields.append("email")

        return {
            "success": True,
            "missing_fields": missing_fields,
            "is_complete": len(missing_fields) == 0,
        }

    except Exception:
        logger.exception("Failed to check customer details")
        return {"success": False, "message": "Failed to check customer details"}

    finally:
        db.close()