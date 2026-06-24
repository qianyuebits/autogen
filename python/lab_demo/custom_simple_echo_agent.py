import asyncio
from typing import Sequence, List
from autogen_core import CancellationToken
from autogen_agentchat.agents import BaseChatAgent
from autogen_agentchat.base import Response
from autogen_agentchat.messages import BaseChatMessage, TextMessage


class EchoAgent(BaseChatAgent):
    """
    A simple echo agent that repeats the user's messages with additional information.
    This agent demonstrates the basic structure of a custom chat agent in AutoGen.
    """

    def __init__(self, name: str = "echo_agent") -> None:
        """
        Initialize the echo agent.

        Args:
            name: The name of the agent
        """
        # Initialize the parent class with name and description
        super().__init__(name=name, description="A simple agent that echoes user messages")
        # Store conversation history to maintain state
        self.conversation_history: List[BaseChatMessage] = []

    @property
    def produced_message_types(self) -> Sequence[type[BaseChatMessage]]:
        """
        Define the types of messages this agent produces.
        """
        return [TextMessage]

    async def on_messages(self, messages: Sequence[BaseChatMessage], cancellation_token: CancellationToken) -> Response:
        """
        Handle incoming messages and return a response.

        Args:
            messages: The new messages to process
            cancellation_token: Token for cancelling the operation

        Returns:
            Response containing the echo message
        """
        # Update conversation history with new messages
        self.conversation_history.extend(messages)

        # Check if cancellation was requested
        if cancellation_token.is_cancelled():
            raise asyncio.CancelledError("Operation was cancelled")

        # Process only the last message for simplicity
        if not messages:
            content = "No messages received."
        else:
            last_message = messages[-1]
            content = f"Echo: {last_message.content}\n" \
                     f"From: {last_message.source}\n" \
                     f"Message count: {len(self.conversation_history)}"

        # Create the echo response message
        echo_message = TextMessage(content=content, source=self.name)

        # Return the response
        return Response(chat_message=echo_message, inner_messages=[])

    async def on_reset(self) -> None:
        """
        Reset the agent's state.
        """
        self.conversation_history.clear()


async def main():
    """
    Example usage of the EchoAgent.
    """
    # Create the echo agent
    echo_agent = EchoAgent(name="friendly_echo")

    print(f"Created agent: {echo_agent.name} - {echo_agent.description}")
    print("Type 'exit' to quit.")

    # Simple conversation loop
    while True:
        # Get user input
        user_input = input("\nYou: ")
        if user_input.lower() == 'exit':
            break

        # Create a message from user input
        user_message = TextMessage(content=user_input, source="user")

        # Process the message with the agent
        cancellation_token = CancellationToken()
        response = await echo_agent.on_messages([user_message], cancellation_token)

        # Display the agent's response
        print(f"\n{echo_agent.name}: {response.chat_message.content}")


if __name__ == "__main__":
    # Run the example
    asyncio.run(main())