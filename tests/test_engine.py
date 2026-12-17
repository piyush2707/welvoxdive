import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.engine import Agent, Event, RunState
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import (
    FinalAnswer,
    MockProvider,
    StepOutcome,
    ToolCall,
)
from welvoxdive.tools import Tool, ToolError, ToolRegistry


class Probe:
    """A tool that remembers whether it ran."""

    def __init__(self, name="read_notes", kind=ActionKind.READ_FILE, result="notes text"):
        self.runs = []
        self.result = result
        self.tool = Tool(name, f"The {name} tool.", kind, self._run)

    def _run(self, params):
        self.runs.append(params)
        return self.result


def build(script, level, tools=(), **agent_kwargs):
    registry = ToolRegistry()
    for t in tools:
        registry.register(t)
    policy = PermissionPolicy(level, screen_capture=True)
    provider = MockProvider(script)
    agent = Agent(provider, registry, policy, **agent_kwargs)
    return agent, provider, policy


def test_final_answer_only():
    agent, provider, policy = build([FinalAnswer("Hello.")], PermissionLevel.CHAT_ONLY)
    result = agent.run("say hello")
    assert result.ok and result.state is RunState.COMPLETED
    assert result.message == "Hello."
    assert result.steps == ()
    assert policy.audit[-1].kind is ActionKind.ANSWER


def test_goal_must_not_be_empty():
    agent, _, _ = build([], PermissionLevel.TRUSTED)
    with pytest.raises(ValueError):
        agent.run("   ")


def test_trusted_level_runs_low_risk_tool_and_feeds_result_back():
    probe = Probe()
    agent, provider, _ = build(
        [ToolCall("read_notes", {"path": "a.txt"}, reason="read the notes"), FinalAnswer("Read it.")],
        PermissionLevel.TRUSTED,
        [probe.tool],
    )
    result = agent.run("read my notes")
    assert result.ok
    assert probe.runs == [{"path": "a.txt"}]
    assert len(result.steps) == 1 and result.steps[0].outcome is StepOutcome.DONE
    assert result.steps[0].output == "notes text"
    # the second provider call saw the first step's result
    assert provider.calls[1].history[0].output == "notes text"


def test_denied_action_never_runs_and_provider_is_told():
    probe = Probe()
    agent, provider, _ = build(
        [ToolCall("read_notes"), FinalAnswer("Could not do it.")],
        PermissionLevel.CHAT_ONLY,
        [probe.tool],
    )
    result = agent.run("read my notes")
    assert probe.runs == []
    assert result.steps[0].outcome is StepOutcome.DENIED
    assert provider.calls[1].history[0].outcome is StepOutcome.DENIED


def test_ask_first_runs_only_when_the_user_approves():
    probe = Probe()
    seen = []

    def approve(action):
        seen.append(action)
        return True

    agent, _, _ = build(
        [ToolCall("read_notes", reason="read the notes"), FinalAnswer("ok")],
        PermissionLevel.ASK_FIRST,
        [probe.tool],
        approve=approve,
    )
    result = agent.run("read my notes")
    assert len(probe.runs) == 1
    assert seen[0].description == "read the notes"
    assert seen[0].kind is ActionKind.READ_FILE
    assert RunState.WAITING_FOR_APPROVAL in [e.state for e in result.events]


def test_declined_step_does_not_run():
    probe = Probe()
    agent, _, _ = build(
        [ToolCall("read_notes"), FinalAnswer("ok")],
        PermissionLevel.ASK_FIRST,
        [probe.tool],
        approve=lambda action: False,
    )
    result = agent.run("read my notes")
    assert probe.runs == []
    assert result.steps[0].outcome is StepOutcome.DECLINED


def test_no_approval_handler_means_no():
    probe = Probe()
    agent, _, _ = build([ToolCall("read_notes"), FinalAnswer("ok")], PermissionLevel.ASK_FIRST, [probe.tool])
    result = agent.run("read my notes")
    assert probe.runs == []
    assert result.steps[0].outcome is StepOutcome.DECLINED


def test_failing_approval_handler_means_no():
    probe = Probe()

    def broken(action):
        raise RuntimeError("the window crashed")

    agent, _, _ = build(
        [ToolCall("read_notes"), FinalAnswer("ok")],
        PermissionLevel.ASK_FIRST,
        [probe.tool],
        approve=broken,
    )
    result = agent.run("read my notes")
    assert probe.runs == []
    assert result.steps[0].outcome is StepOutcome.DECLINED


def test_sensitive_tool_asks_even_at_trusted_level():
    probe = Probe("delete_note", ActionKind.DELETE_FILE, "deleted")
    asked = []
    agent, _, _ = build(
        [ToolCall("delete_note"), FinalAnswer("ok")],
        PermissionLevel.TRUSTED,
        [probe.tool],
        approve=lambda a: asked.append(a.kind) or False,
    )
    agent.run("delete a note")
    assert asked == [ActionKind.DELETE_FILE]
    assert probe.runs == []


def test_untrusted_content_is_denied_even_at_trusted_level():
    probe = Probe()
    agent, _, _ = build(
        [ToolCall("read_notes", from_untrusted_content=True), FinalAnswer("ok")],
        PermissionLevel.TRUSTED,
        [probe.tool],
    )
    result = agent.run("summarise this page")
    assert probe.runs == []
    assert result.steps[0].outcome is StepOutcome.DENIED


def test_unknown_tool_is_reported_and_loop_continues():
    agent, _, _ = build([ToolCall("no_such_tool"), FinalAnswer("ok")], PermissionLevel.TRUSTED)
    result = agent.run("do something")
    assert result.ok
    assert result.steps[0].outcome is StepOutcome.FAILED
    assert "no_such_tool" in result.steps[0].output


def test_tool_errors_are_recorded_not_raised():
    def boom(params):
        raise ToolError("file not found")

    def crash(params):
        raise ValueError()

    agent, _, _ = build(
        [ToolCall("first"), ToolCall("second"), FinalAnswer("ok")],
        PermissionLevel.TRUSTED,
        [
            Tool("first", "Fails.", ActionKind.CLICK, boom),
            Tool("second", "Crashes.", ActionKind.CLICK, crash),
        ],
    )
    result = agent.run("try things")
    assert result.ok
    assert [s.outcome for s in result.steps] == [StepOutcome.FAILED, StepOutcome.FAILED]
    assert result.steps[0].output == "file not found"
    assert result.steps[1].output == "ValueError"


def test_tool_gets_a_copy_of_the_params():
    def meddle(params):
        params["x"] = 99
        return "ok"

    call = ToolCall("meddler", {"x": 1})
    agent, _, _ = build(
        [call, FinalAnswer("ok")],
        PermissionLevel.TRUSTED,
        [Tool("meddler", "Changes its input.", ActionKind.READ_FILE, meddle)],
    )
    agent.run("go")
    assert call.params == {"x": 1}


def test_provider_failure_ends_the_run_with_an_error():
    agent, _, _ = build([], PermissionLevel.TRUSTED)  # empty script raises ProviderError
    result = agent.run("anything")
    assert result.state is RunState.ERROR
    assert "provider failed" in result.message


def test_unexpected_provider_exception_is_also_an_error():
    class Broken(MockProvider):
        def next_step(self, goal, tools, history):
            raise ConnectionError("no network")

    registry = ToolRegistry()
    agent = Agent(Broken([]), registry, PermissionPolicy(PermissionLevel.TRUSTED))
    result = agent.run("anything")
    assert result.state is RunState.ERROR
    assert "no network" in result.message


def test_step_limit_stops_endless_loops():
    probe = Probe("click_ok", ActionKind.CLICK)
    script = [ToolCall("click_ok")] * 10
    agent, provider, _ = build(script, PermissionLevel.TRUSTED, [probe.tool], max_steps=3)
    result = agent.run("loop forever")
    assert result.state is RunState.ERROR
    assert "3 steps" in result.message
    assert len(provider.calls) == 3
    assert len(probe.runs) == 3


def test_max_steps_must_be_positive():
    with pytest.raises(ValueError):
        Agent(MockProvider([]), ToolRegistry(), PermissionPolicy(), max_steps=0)


def test_stop_during_a_run_cancels_it():
    holder = {}

    def press_stop(params):
        holder["agent"].stop()
        return "stopped it"

    stopper = Tool("stopper", "Presses stop.", ActionKind.READ_FILE, press_stop)
    probe = Probe()
    agent, provider, policy = build(
        [ToolCall("stopper"), ToolCall("read_notes"), FinalAnswer("never reached")],
        PermissionLevel.TRUSTED,
        [stopper, probe.tool],
    )
    holder["agent"] = agent
    result = agent.run("do things")
    assert result.state is RunState.STOPPED
    assert probe.runs == []
    assert len(provider.calls) == 1
    assert policy.stopped


def test_stop_while_waiting_for_approval_means_the_step_does_not_run():
    probe = Probe()
    holder = {}

    def approve_then_stop(action):
        holder["agent"].stop()
        return True  # even a "yes" must not run once stop was pressed

    agent, _, _ = build(
        [ToolCall("read_notes"), FinalAnswer("never reached")],
        PermissionLevel.ASK_FIRST,
        [probe.tool],
        approve=approve_then_stop,
    )
    holder["agent"] = agent
    result = agent.run("read my notes")
    assert probe.runs == []
    assert result.state is RunState.STOPPED
    assert result.steps[0].outcome is StepOutcome.STOPPED


def test_after_stop_nothing_runs_until_resume():
    agent, _, _ = build(
        [FinalAnswer("first"), FinalAnswer("second")],
        PermissionLevel.TRUSTED,
    )
    agent.stop()
    assert agent.run("one").state is RunState.STOPPED
    agent.resume()
    assert not agent.stopped
    assert agent.run("two").message == "first"


def test_policy_emergency_stop_also_stops_the_agent():
    agent, _, policy = build([FinalAnswer("hi")], PermissionLevel.TRUSTED)
    policy.emergency_stop()
    assert agent.stopped
    assert agent.run("hello").state is RunState.STOPPED


def test_events_follow_the_run_and_reach_the_listener():
    probe = Probe()
    heard = []
    agent, _, _ = build(
        [ToolCall("read_notes", reason="read the notes"), FinalAnswer("Done.")],
        PermissionLevel.TRUSTED,
        [probe.tool],
        on_event=heard.append,
    )
    result = agent.run("read my notes")
    states = [e.state for e in result.events]
    assert states == [
        RunState.THINKING,
        RunState.EXECUTING,
        RunState.THINKING,
        RunState.COMPLETED,
    ]
    assert heard == list(result.events)
    assert isinstance(heard[0], Event)


def test_a_broken_event_listener_does_not_break_the_run():
    def broken(event):
        raise RuntimeError("display crashed")

    agent, _, _ = build([FinalAnswer("fine")], PermissionLevel.TRUSTED, on_event=broken)
    assert agent.run("go").message == "fine"


def test_every_tool_call_is_in_the_audit_log():
    probe = Probe()
    agent, _, policy = build(
        [ToolCall("read_notes", reason="read the notes"), FinalAnswer("ok")],
        PermissionLevel.TRUSTED,
        [probe.tool],
    )
    agent.run("read my notes")
    kinds = [e.kind for e in policy.audit]
    assert kinds == [ActionKind.READ_FILE, ActionKind.ANSWER]
    assert policy.audit[0].description == "read the notes"


def test_a_second_run_cannot_start_inside_a_running_task():
    holder = {}

    def start_another(params):
        holder["agent"].run("nested")
        return "ran"

    agent, _, _ = build(
        [ToolCall("nester"), FinalAnswer("ok")],
        PermissionLevel.TRUSTED,
        [Tool("nester", "Tries to start a task.", ActionKind.READ_FILE, start_another)],
    )
    holder["agent"] = agent
    result = agent.run("outer")
    assert result.steps[0].outcome is StepOutcome.FAILED
    assert "already running" in result.steps[0].output
