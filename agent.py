import asyncio
import os
import sys
from openai import AsyncOpenAI
from pydantic import BaseModel
from agents.extensions.handoff_filters import remove_all_tools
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
    instructions="Answer the user's original question about history in one short sentence. Never reply with only your name.",
    model=model,
    model_settings=settings,
)

math_tutor = Agent(
    name="Math tutor",
    handoff_description="Specialist for math questions.",
    instructions="Solve the user's original math question in at most 3 short steps. Never reply with only your name.",
    model=model,
    model_settings=settings,
)

triage_agent = Agent(
    name="Homework triage",
    instructions="Hand off each homework question to the right specialist. Do not answer it yourself. If no specialist fits, say: Out of scope.",
    handoffs=[
        handoff(history_tutor, on_handoff=log_handoff, input_type=Why, input_filter=remove_all_tools),
        handoff(math_tutor, on_handoff=log_handoff, input_type=Why, input_filter=remove_all_tools),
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
