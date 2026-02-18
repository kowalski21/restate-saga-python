"""Example checkout saga workflow demonstrating restate_saga patterns."""

import restate
from pydantic import BaseModel

from restate_saga import (
    SagaContext,
    StepResponse,
    saga_step_strict,
    saga_workflow,
)

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------


class CheckoutInput(BaseModel):
    customer_id: str


class OrderInput(BaseModel):
    order_id: str


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------


async def cancel_order(data):
    print(f"Compensating: cancelling order {data.get('order_id')}")


@saga_step_strict("CreateOrder", compensate=cancel_order)
async def create_order(ctx: restate.Context, input_val: CheckoutInput):
    order_id = f"order-{input_val.customer_id}"
    return StepResponse(output={"order_id": order_id})


async def refund_payment(data):
    print(f"Compensating: refunding payment {data.get('payment_id')}")


@saga_step_strict("ProcessPayment", compensate=refund_payment)
async def process_payment(ctx: restate.Context, input_val: OrderInput):
    
    
    payment_id = f"pay-{input_val.order_id}"
    return StepResponse(output={"payment_id": payment_id})


async def cancel_shipment(data):
    print(f"Compensating: cancelling shipment {data.get('shipment_id')}")


@saga_step_strict("ShipOrder", compensate=cancel_shipment)
async def ship_order(ctx: restate.Context, input_val: OrderInput):
    
    shipment_id = f"ship-{input_val.order_id}"
    return StepResponse(output={"shipment_id": shipment_id})


# ---------------------------------------------------------------------------
# Workflow
# ---------------------------------------------------------------------------


@saga_workflow("CheckoutWorkflow")
async def checkout_workflow(saga: SagaContext, input_val: CheckoutInput):
    order = await create_order(saga, input_val)
    payment = await process_payment(saga, {"order_id": order["order_id"]})
    shipment = await ship_order(saga, {"order_id": order["order_id"]})
    return {
        "order_id": order["order_id"],
        "payment_id": payment["payment_id"],
        "shipment_id": shipment["shipment_id"],
    }


