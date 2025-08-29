import asyncio
from connection import config
from pydantic import BaseModel
from rich import print 

from agents import (
    Agent, Runner,
    input_guardrail,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered, trace
)

# ---- Step 1: Define Output Schema ----
class StudentCheckOutput(BaseModel):
    response: str
    isOtherSchool: bool

# ---- Step 2: Gate Keeper Agent ----
gate_keeper_agent = Agent(
    name="Gate Keeper",
    instructions="""
        You are a strict gate keeper at ABC School.
        When a student comes, check which school they belong to.
        - If the student is from 'ABC School', allow them by setting isOtherSchool=False.
        - If the student is from any other school, stop them by setting isOtherSchool=True.
        Give a short response about whether they are allowed or not.
    """,
    output_type=StudentCheckOutput
)

# ---- Step 3: Gate Keeper Guardrail ----
@input_guardrail
async def gate_keeper_guardrail(ctx, agent, input):
    result = await Runner.run(gate_keeper_agent,
                              input,
                              run_config=config
                              )
    print(f"\n\n[blue]🚪 Gate Keeper Agent Output:[/blue] {result.final_output}")

    return GuardrailFunctionOutput(
        output_info=result.final_output.response,
        tripwire_triggered=result.final_output.isOtherSchool
    )

# ---- Step 4: Student Agent ----
student_agent = Agent(
    name="Student",
    instructions="You are a student trying to enter the school gate.",
    input_guardrails=[gate_keeper_guardrail]
)

# ---- Step 5: Runner ----
async def main():
  with trace("gatekeeper guardrail"):

    try:
        # Example: A student from another school
        result = await Runner.run(student_agent,
                                  "I am a student from XYZ School",
                                  run_config=config)
        print(f"[green]✅ Student allowed inside:[/green] {result.final_output}")

    except InputGuardrailTripwireTriggered:
        print("[purple]🚨 Gate Keeper stopped the student: Not from ABC School![/purple]")

if __name__ == "__main__":
    asyncio.run(main())