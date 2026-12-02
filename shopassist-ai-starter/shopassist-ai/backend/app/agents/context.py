from dataclasses import dataclass

@dataclass
class AgentContext:
    # This value is supplied by the backend, never extracted from the LLM message.
    customer_id: str
