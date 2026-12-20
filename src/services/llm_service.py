
import os

from dotenv import load_dotenv
from openai import AsyncOpenAI

from src.agent.tools import PROPERTY_TOOLS, execute_tool

load_dotenv()

provider = os.getenv("LLM_PROVIDER", "openai").lower()
api_key = os.getenv("LLM_API_KEY")
model = os.getenv("LLM_MODEL")
base_url = os.getenv("LLM_BASE_URL")

if not api_key:
    raise ValueError("LLM_API_KEY is missing from .env")

if not model:
    raise ValueError("LLM_MODEL is missing from .env")

client_options = {
    "api_key": api_key,
}

if base_url:
    client_options["base_url"] = base_url

client = AsyncOpenAI(**client_options)

MAX_TOOL_ROUNDS = 5


async def generate_response(messages: list) -> str:
    """
    Generate a conversational response with optional
    property database tool execution.

    The LLM decides when to search properties.
    Python executes approved tools and returns actual
    database results to the LLM.
    """

    conversation_messages = list(messages)

    for round_number in range(MAX_TOOL_ROUNDS + 1):

        response = await client.chat.completions.create(
            model=model,
            messages=conversation_messages,
            tools=PROPERTY_TOOLS,
            tool_choice="auto",
            extra_body={
                "thinking": {
                    "type": "disabled"
                }
            },
        )

        assistant_message = response.choices[0].message

        tool_calls = assistant_message.tool_calls

        # No tool requested: return the final answer.
        if not tool_calls:

            content = assistant_message.content

            if not content:
                raise RuntimeError(
                    "The LLM returned an empty response."
                )

            return content

        # Prevent unlimited tool execution.
        if round_number >= MAX_TOOL_ROUNDS:
            raise RuntimeError(
                "Maximum tool execution rounds exceeded."
            )

        # Preserve the assistant's tool-call message.
        conversation_messages.append({
            "role": "assistant",
            "content": assistant_message.content,
            "tool_calls": [
                tool_call.model_dump(exclude_none=True)
                for tool_call in tool_calls
            ],
        })

        # Execute every requested tool.
        for tool_call in tool_calls:

            tool_name = tool_call.function.name
            tool_arguments = tool_call.function.arguments

            print(
                f"Executing tool: {tool_name}"
            )

            print(
                f"Tool arguments: {tool_arguments}"
            )

            tool_result = execute_tool(
                tool_name,
                tool_arguments
            )

            # Send the result back to the LLM.
            conversation_messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result,
            })

    raise RuntimeError(
        "Unable to generate a final response after tool execution."
    )

