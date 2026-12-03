from __future__ import annotations

from src.agent.registry import ToolRegistry
from src.agent.tools.action_items import ListOpenActionItemsTool, ProposeActionItemTool
from src.agent.tools.meetings import SearchMeetingsTool


def build_default_registry() -> ToolRegistry:
    """The tools available to the meeting assistant, in the order the model sees them."""
    return ToolRegistry(
        [
            SearchMeetingsTool(),
            ListOpenActionItemsTool(),
            ProposeActionItemTool(),
        ]
    )