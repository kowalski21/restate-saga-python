import restate
from fastapi import FastAPI

from app.services.cart import cart
from app.services.checkout import checkout_workflow
from app.services.cicd_pipeline import cicd_pipeline
from app.services.greeter import greeter
from app.services.order_workflow import order_workflow

api = FastAPI(title="saga-python")

api.mount(
    "/restate/v1",
    restate.app(services=[greeter, checkout_workflow, cart, order_workflow, cicd_pipeline]),
)


@api.get("/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}
