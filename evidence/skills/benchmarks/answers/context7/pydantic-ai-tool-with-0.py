# /// script
# dependencies = ["pydantic-ai-slim==2.85.0"]
# ///

from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.messages import (
    ModelMessage,
    ModelResponse,
    ToolCallPart,
    ToolReturnPart,
)
from pydantic_ai.models.function import AgentInfo, FunctionModel


class City(BaseModel):
    name: str
    weather: str


def lookup(city: str) -> str:
    return "sunny"


def model_function(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    for part in messages[-1].parts:
        if isinstance(part, ToolReturnPart) and part.tool_name == "lookup":
            return ModelResponse(
                parts=[
                    ToolCallPart(
                        tool_name=info.output_tools[0].name,
                        args={"name": "Paris", "weather": part.content},
                    )
                ]
            )

    return ModelResponse(
        parts=[ToolCallPart(tool_name="lookup", args={"city": "Paris"})]
    )


agent = Agent(FunctionModel(model_function), tools=[lookup], output_type=City)

if __name__ == "__main__":
    city = agent.run_sync("Get the weather for Paris.").output
    print(city.name, city.weather)
