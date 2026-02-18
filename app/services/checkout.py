"""Example checkout saga workflow demonstrating restate_saga patterns."""

from restate_saga import (
    SagaContext,
    StepResponse,
    create_saga_step_strict,
    create_saga_workflow,
)

# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------

create_order = create_saga_step_strict(
    name="CreateOrder",
    run=lambda ctx, input_val: _create_order(ctx, input_val),
    compensate=lambda data: _cancel_order(data),
)


async def _create_order(ctx, input_val):
    order_id = f"order-{input_val.get('customer_id', 'unknown')}"
    return StepResponse(
        output={"order_id": order_id},
        compensation_data={"order_id": order_id},
    )


async def _cancel_order(data):
    # In a real app, call an API to cancel the order
    print(f"Compensating: cancelling order {data.get('order_id')}")


process_payment = create_saga_step_strict(
    name="ProcessPayment",
    run=lambda ctx, input_val: _process_payment(ctx, input_val),
    compensate=lambda data: _refund_payment(data),
)


async def _process_payment(ctx, input_val):
    payment_id = f"pay-{input_val.get('order_id', 'unknown')}"
    return StepResponse(
        output={"payment_id": payment_id},
        compensation_data={"payment_id": payment_id},
    )


async def _refund_payment(data):
    print(f"Compensating: refunding payment {data.get('payment_id')}")


ship_order = create_saga_step_strict(
    name="ShipOrder",
    run=lambda ctx, input_val: _ship_order(ctx, input_val),
    compensate=lambda data: _cancel_shipment(data),
)


async def _ship_order(ctx, input_val):
    shipment_id = f"ship-{input_val.get('order_id', 'unknown')}"
    return StepResponse(
        output={"shipment_id": shipment_id},
        compensation_data={"shipment_id": shipment_id},
    )


async def _cancel_shipment(data):
    print(f"Compensating: cancelling shipment {data.get('shipment_id')}")


# ---------------------------------------------------------------------------
# Workflow
# ---------------------------------------------------------------------------


async def checkout_handler(saga: SagaContext, input_val: dict) -> dict:
    order = await create_order(saga, input_val)
    payment = await process_payment(saga, {"order_id": order["order_id"]})
    shipment = await ship_order(saga, {"order_id": order["order_id"]})
    return {
        "order_id": order["order_id"],
        "payment_id": payment["payment_id"],
        "shipment_id": shipment["shipment_id"],
    }


checkout_workflow = create_saga_workflow("CheckoutWorkflow", checkout_handler)
