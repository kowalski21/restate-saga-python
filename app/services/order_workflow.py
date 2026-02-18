"""Example order Restate Workflow demonstrating saga restate workflow patterns."""

import restate
from pydantic import BaseModel

from restate_saga import (
    SagaContext,
    StepResponse,
    create_saga_restate_workflow,
    saga_step_strict,
)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------


class OrderInput(BaseModel):
    customer_id: str
    amount: float


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------


async def cancel_reservation(data):
    print(f"Compensating: cancelling reservation {data.get('reservation_id')}")


@saga_step_strict("ReserveInventory", compensate=cancel_reservation)
async def reserve_inventory(ctx: restate.Context, input_val: OrderInput):
    reservation_id = f"res-{input_val.customer_id}"
    return StepResponse(output={"reservation_id": reservation_id})


async def refund_charge(data):
    print(f"Compensating: refunding charge {data.get('charge_id')}")


@saga_step_strict("ChargeCustomer", compensate=refund_charge)
async def charge_customer(ctx: restate.Context, input_val: dict):
    charge_id = f"charge-{input_val['reservation_id']}"
    return StepResponse(output={"charge_id": charge_id})


# ---------------------------------------------------------------------------
# Workflow
# ---------------------------------------------------------------------------

order_workflow = create_saga_restate_workflow("OrderWorkflow")


@order_workflow.main()
async def run(saga: SagaContext, ctx: restate.WorkflowContext, input_val: OrderInput):
    ctx.set("status", "processing")

    reservation = await reserve_inventory(saga, input_val)
    ctx.set("status", "reserved")

    charge = await charge_customer(saga, {"reservation_id": reservation["reservation_id"]})
    ctx.set("status", "charged")

    return {
        "reservation_id": reservation["reservation_id"],
        "charge_id": charge["charge_id"],
    }


@order_workflow.handler()
async def get_status(ctx: restate.WorkflowSharedContext):
    return await ctx.get("status")
