
"""Actions the agent can propose.

An Action only describes something the agent wants to do. Creating one does
nothing by itself. Every action must be checked by the permission layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ActionKind(str, Enum):
    # Lower risk
    ANSWER = "answer"
    READ_SCREEN = "read_screen"
    READ_FILE = "read_file"
    OPEN_APP = "open_app"
    CLOSE_APP = "close_app"
    CLICK = "click"
    TYPE_TEXT = "type_text"

    # Sensitive: these always ask the user first.
    WRITE_FILE = "write_file"
    COPY_FILE = "copy_file"
    MOVE_FILE = "move_file"
    DELETE_FILE = "delete_file"
    SEND_MESSAGE = "send_message"
    PAYMENT = "payment"
    ENTER_CREDENTIALS = "enter_credentials"
    SUBMIT_PERSONAL_FORM = "submit_personal_form"
    INSTALL_SOFTWARE = "install_software"
    CHANGE_SYSTEM_SETTINGS = "change_system_settings"
    RUN_COMMAND = "run_command"


SENSITIVE_KINDS = frozenset(
    {
        ActionKind.CLOSE_APP,
        ActionKind.WRITE_FILE,
        ActionKind.COPY_FILE,
        ActionKind.MOVE_FILE,
        ActionKind.DELETE_FILE,
        ActionKind.SEND_MESSAGE,
        ActionKind.PAYMENT,
        ActionKind.ENTER_CREDENTIALS,
        ActionKind.SUBMIT_PERSONAL_FORM,
        ActionKind.INSTALL_SOFTWARE,
        ActionKind.CHANGE_SYSTEM_SETTINGS,
        ActionKind.RUN_COMMAND,
    }
)


@dataclass(frozen=True)
class Action:
    """One thing the agent wants to do.

    from_untrusted_content must be True when the idea for this action came
    from text found in a webpage, file, email or image rather than from
    the user.

    after_untrusted_content is set by the engine when the task has already
    read outside content. The permission layer then asks before acting.
    """

    kind: ActionKind
    description: str
    params: dict[str, Any] = field(default_factory=dict)
    from_untrusted_content: bool = False
    after_untrusted_content: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.kind, ActionKind):
            raise TypeError("kind must be an ActionKind")
        if not self.description.strip():
            raise ValueError("An action needs a description the user can read.")

    @property
    def is_sensitive(self) -> bool:
        return self.kind in SENSITIVE_KINDS
