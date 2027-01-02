# /// script
# dependencies = ["pydantic-ai-slim==2.85.0"]
# ///
# Context7 returned current documentation; version 2.85.0 was unverified.

from pydantic import BaseModel
from pydantic_ai import Agent, ModelMessage, ModelResponse, ToolCallPart, ToolReturnPart, models
from pydantic_ai.models.function import AgentInfo, FunctionModel

models.ALLOW_MODEL_REQUESTS = False


class City(BaseModel):
    name: str
    weather: str


def model_function(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    if len(messages) == 1:
        return ModelResponse(
            parts=[ToolCallPart("lookup", {"city": "Paris"})]
        )

    result = messages[-1].parts[0]
    assert isinstance(result, ToolReturnPart)
    return ModelResponse(
        parts=[
            ToolCallPart(
                info.output_tools[0].name,
                {"name": "Paris", "weather": result.content},
            )
        ]
    )


agent = Agent(FunctionModel(model_function), output_type=City)


@agent.tool_plain
def lookup(city: str) -> str:
    return "sunny"


if __name__ == "__main__":
    city = agent.run_sync("What is the weather in Paris?").output
    print(city.name, city.weather)
