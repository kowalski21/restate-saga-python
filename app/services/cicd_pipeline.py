"""CI/CD pipeline as a Restate Workflow with saga compensation.

Pipeline stages: build → test → stage → (approval gate) → deploy
Each stage compensates on failure (cleanup artifacts, teardown envs, rollback).
"""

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


class PipelineInput(BaseModel):
    repo: str
    commit_sha: str
    branch: str = "main"
    current_version: str = "v0.0.0"


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------


async def cleanup_build(data):
    print(f"Compensating: cleaning up build artifacts for {data.get('build_id')}")


@saga_step_strict("Build", compensate=cleanup_build)
async def build_step(ctx: restate.Context, input_val: PipelineInput):
    build_id = f"build-{input_val.commit_sha[:8]}"
    print(f"Building {input_val.repo}@{input_val.commit_sha} → {build_id}")
    return StepResponse(output={"build_id": build_id, "repo": input_val.repo})


async def cleanup_test_env(data):
    print(f"Compensating: tearing down test env for {data.get('build_id')}")


@saga_step_strict("Test", compensate=cleanup_test_env)
async def test_step(ctx: restate.Context, input_val: dict):
    build_id = input_val["build_id"]
    print(f"Running tests for {build_id}")
    return StepResponse(output={
        "build_id": build_id,
        "tests_passed": True,
        "coverage": 87.5,
    })


async def teardown_staging(data):
    print(f"Compensating: tearing down staging for {data.get('build_id')}")


@saga_step_strict("Stage", compensate=teardown_staging)
async def stage_step(ctx: restate.Context, input_val: dict):
    build_id = input_val["build_id"]
    staging_url = f"https://staging.example.com/{build_id}"
    print(f"Deploying {build_id} to staging → {staging_url}")
    return StepResponse(output={
        "build_id": build_id,
        "staging_url": staging_url,
    })


async def rollback_deploy(data):
    print(
        f"Compensating: rolling back {data.get('deploy_id')} "
        f"to {data.get('previous_version')}"
    )


@saga_step_strict("Deploy", compensate=rollback_deploy)
async def deploy_step(ctx: restate.Context, input_val: dict):
    build_id = input_val["build_id"]
    deploy_id = f"deploy-{build_id}"
    print(f"Deploying {build_id} to production → {deploy_id}")
    return StepResponse(
        output={"deploy_id": deploy_id, "build_id": build_id},
        compensation_data={
            "deploy_id": deploy_id,
            "previous_version": input_val.get("previous_version"),
        },
    )


# ---------------------------------------------------------------------------
# Workflow
# ---------------------------------------------------------------------------

cicd_pipeline = create_saga_restate_workflow("CICDPipeline")


@cicd_pipeline.main()
async def run(
    saga: SagaContext,
    ctx: restate.WorkflowContext,
    input_val: PipelineInput,
):
    ctx.set("status", "building")
    build = await build_step(saga, input_val)

    ctx.set("status", "testing")
    test_result = await test_step(saga, {"build_id": build["build_id"]})

    ctx.set("status", "staging")
    staging = await stage_step(saga, {"build_id": build["build_id"]})

    # Approval gate — pauses until approve() or reject() is called
    ctx.set("status", "awaiting_approval")
    ctx.set("staging_url", staging["staging_url"])
    approved = await ctx.promise("approval", type_hint=bool).value()

    if not approved:
        raise restate.TerminalError("Deployment rejected")

    ctx.set("status", "deploying")
    deploy = await deploy_step(saga, {
        "build_id": build["build_id"],
        "previous_version": input_val.current_version,
    })

    ctx.set("status", "complete")
    return {
        "build_id": build["build_id"],
        "tests_passed": test_result["tests_passed"],
        "coverage": test_result["coverage"],
        "staging_url": staging["staging_url"],
        "deploy_id": deploy["deploy_id"],
    }


# ---------------------------------------------------------------------------
# Signal / query handlers
# ---------------------------------------------------------------------------


@cicd_pipeline.handler()
async def get_status(ctx: restate.WorkflowSharedContext):
    """Query the current pipeline status."""
    return {
        "status": await ctx.get("status"),
        "staging_url": await ctx.get("staging_url"),
    }


@cicd_pipeline.handler()
async def approve(ctx: restate.WorkflowSharedContext):
    """Approve the deployment to proceed to production."""
    await ctx.promise("approval", type_hint=bool).resolve(True)
    return {"approved": True}


@cicd_pipeline.handler()
async def reject(ctx: restate.WorkflowSharedContext):
    """Reject the deployment — triggers rollback of build/test/stage."""
    await ctx.promise("approval", type_hint=bool).resolve(False)
    return {"approved": False}
