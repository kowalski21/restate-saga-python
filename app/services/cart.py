"""Example shopping cart virtual object demonstrating saga virtual object patterns."""

import restate
from pydantic import BaseModel

from restate_saga import (
    SagaContext,
    StepResponse,
    create_saga_virtual_object,
    saga_step_strict,
)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------


class AddItemInput(BaseModel):
    item_id: str
    quantity: int = 1


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------


async def remove_item_compensation(data):
    print(f"Compensating: removing item {data.get('item_id')} from cart")


@saga_step_strict("AddItem", compensate=remove_item_compensation)
async def add_item_step(ctx: restate.Context, input_val: AddItemInput):
    return StepResponse(output={"item_id": input_val.item_id, "quantity": input_val.quantity})


# ---------------------------------------------------------------------------
# Virtual Object
# ---------------------------------------------------------------------------

cart = create_saga_virtual_object("ShoppingCart")


@cart.handler()
async def add_item(saga: SagaContext, ctx: restate.ObjectContext, input_val: AddItemInput):
    result = await add_item_step(saga, input_val)
    items = await ctx.get("items") or []
    items.append(result)
    ctx.set("items", items)
    return result


@cart.handler(kind="shared")
async def get_items(ctx: restate.ObjectSharedContext):
    return await ctx.get("items") or []
