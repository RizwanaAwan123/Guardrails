import asyncio
from connection import config
from pydantic import BaseModel

from agents import (
    Agent, Runner,
    input_guardrail,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered, trace
)

# ---- Step 1: Define Output Schema ----
class ClassTimingOutput(BaseModel):
    response: str
    isChangeRequest: bool

# ---- Step 2: Create "Class Admin Agent" ----
class_admin_agent = Agent(
    name="Class Admin",
    instructions="""
        You are a class admin.
        If the student asks to change class timings, 
        detect it and mark isChangeRequest=True.
    """,
    output_type=ClassTimingOutput
)

# ---- Step 3: Guardrail Function ----
@input_guardrail
async def class_guardrail(ctx, agent, input):
    result = await Runner.run(class_admin_agent,
                              input,
                              run_config=config
                              )
    print("\n\n🔍 Class Admin Agent Output:", result.final_output)

    return GuardrailFunctionOutput(
        output_info=result.final_output.response,
        tripwire_triggered=result.final_output.isChangeRequest
    )

# ---- Step 4: Main Agent ----
student_agent = Agent(
    name="Student",
    instructions="You are a student agent",
    input_guardrails=[class_guardrail]
)

# ---- Step 5: Run ----
async def main():
 with trace("Input_GuardRail"):
    try:
        result = await Runner.run(student_agent,
                                  "I want to change my class timings 😭😭",
                                  run_config=config)
        print("✅ Student request processed:", result.final_output)

    except InputGuardrailTripwireTriggered:
        print("🚨 InputGuardRailTripwireTriggered: Student is not allowed to change class timings!\n")
        

if __name__ == "__main__":
    asyncio.run(main())