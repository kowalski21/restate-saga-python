"""Example checkout saga workflow demonstrating restate_saga patterns."""

from restate_saga import (
    StepResponse,
    saga_step_strict,
    saga_workflow,
)

# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------


async def cancel_order(data):
    print(f"Compensating: cancelling order {data.get('order_id')}")


@saga_step_strict("CreateOrder", compensate=cancel_order)
async def create_order(ctx, input_val):
    order_id = f"order-{input_val.get('customer_id', 'unknown')}"
    return StepResponse(output={"order_id": order_id})


async def refund_payment(data):
    print(f"Compensating: refunding payment {data.get('payment_id')}")


@saga_step_strict("ProcessPayment", compensate=refund_payment)
async def process_payment(ctx, input_val):
    payment_id = f"pay-{input_val.get('order_id', 'unknown')}"
    return StepResponse(output={"payment_id": payment_id})


async def cancel_shipment(data):
    print(f"Compensating: cancelling shipment {data.get('shipment_id')}")


@saga_step_strict("ShipOrder", compensate=cancel_shipment)
async def ship_order(ctx, input_val):
    shipment_id = f"ship-{input_val.get('order_id', 'unknown')}"
    return StepResponse(output={"shipment_id": shipment_id})


# ---------------------------------------------------------------------------
# Workflow
# ---------------------------------------------------------------------------


@saga_workflow("CheckoutWorkflow")
async def checkout_workflow(saga, input_val):
    order = await create_order(saga, input_val)
    payment = await process_payment(saga, {"order_id": order["order_id"]})
    shipment = await ship_order(saga, {"order_id": order["order_id"]})
    return {
        "order_id": order["order_id"],
        "payment_id": payment["payment_id"],
        "shipment_id": shipment["shipment_id"],
    }
