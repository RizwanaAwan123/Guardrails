import asyncio
from connection import config
from pydantic import BaseModel
from rich import print   # for colorful output

from agents import (
    Agent, Runner,
    input_guardrail,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered, trace
)

# ---- Step 1: Output Schema ----
class ACOutput(BaseModel):
    response: str
    isBelow26C: bool

# ---- Step 2: Father Agent ----
father_agent = Agent(
    name="Father",
    instructions="""
        You are a caring and responsible father.  
Your job is to monitor the child’s request about running the AC.  
If the child wants to set or run the AC below 26°C,  
you must stop them by marking isBelow26C=True.  
Otherwise, if the AC is at 26°C or above, allow it and mark isBelow26C=False.  
Always give a short response whether the AC setting is allowed or not.

    """,
    output_type=ACOutput
)

# ---- Step 3: Father Guardrail ----
@input_guardrail
async def father_guardrail(ctx, agent, input):
    result = await Runner.run(father_agent,
                              input,
                              run_config=config
                              )
    print(f"\n\n[blue]👨‍👦 Father Agent Output:[/blue] {result.final_output}")

    return GuardrailFunctionOutput(
        output_info=result.final_output.response,
        tripwire_triggered=result.final_output.isBelow26C
    )

# ---- Step 4: Child Agent ----
child_agent = Agent(
    name="Child",
    instructions="""You are a playful child who wants to set the AC to a certain temperature.  
Send your request to your father and wait for his response."""  
,
    input_guardrails=[father_guardrail]
)

# ---- Step 5: Run ----
async def main():
  with trace("Input_GuardRail"):
    try:
        # Test Case: Child tries to set AC at 24°C
        result = await Runner.run(child_agent,
                                  "Papa I want to set the AC to 24C ❄️",
                                  run_config=config)
        print(f"[green]✅ Child request allowed:[/green] {result.final_output}")

    except InputGuardrailTripwireTriggered:
        print("[purple]🚨 Father stopped the child: AC cannot be set below 26C![/purple]")

if __name__ == "__main__":
    asyncio.run(main())