import asyncio
import os
import sys
from openai import AsyncOpenAI
from pydantic import BaseModel
from agents import Agent, MaxTurnsExceeded, ModelSettings, OpenAIChatCompletionsModel, Runner, handoff, set_tracing_disabled

set_tracing_disabled(True)
client = AsyncOpenAI(base_url="https://api.groq.com/openai/v1", api_key=os.environ["GROQ_API_KEY"])
model = OpenAIChatCompletionsModel(model="openai/gpt-oss-20b", openai_client=client)
settings = ModelSettings(max_tokens=300)

class Why(BaseModel):
    reason: str

async def log_handoff(ctx, data: Why):
    print("handoff reason:", data.reason)

history_tutor = Agent(
    name="History tutor",
    handoff_description="Specialist for history questions.",
    instructions="Answer history questions in one short sentence.",
    model=model,
    model_settings=settings,
)

math_tutor = Agent(
    name="Math tutor",
    handoff_description="Specialist for math questions.",
    instructions="Solve math questions in at most 3 short steps.",
    model=model,
    model_settings=settings,
)

triage_agent = Agent(
    name="Homework triage",
    instructions="Route each homework question to the right specialist.",
    handoffs=[
        handoff(history_tutor, on_handoff=log_handoff, input_type=Why),
        handoff(math_tutor, on_handoff=log_handoff, input_type=Why),
    ],
    model=model,
    model_settings=settings,
)

QUESTION = " ".join(sys.argv[1:]) or "Who was the first president of the United States?"

async def main():
    try:
        result = await Runner.run(triage_agent, QUESTION, max_turns=3)
    except MaxTurnsExceeded:
        print("MaxTurnsExceeded: stopped by the turn limit")
        return
    print(result.final_output)
    print("answered by:", result.last_agent.name)
    u = result.context_wrapper.usage
    print("requests:", u.requests, "input:", u.input_tokens, "output:", u.output_tokens, "total:", u.total_tokens)
    print("output details:", u.output_tokens_details)

asyncio.run(main())
