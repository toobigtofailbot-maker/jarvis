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


agent = Agent(FunctionModel(model_function), output_type=City)


@agent.tool_plain
def lookup(city: str) -> str:
    return "sunny"


if __name__ == "__main__":
    result = agent.run_sync("What is the weather in Paris?")
    print(result.output.name, result.output.weather)
