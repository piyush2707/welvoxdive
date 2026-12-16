import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.providers import (
    FinalAnswer,
    MockProvider,
    Provider,
    ProviderError,
    StepOutcome,
    StepRecord,
    ToolCall,
)
from welvoxdive.tools import Tool, ToolRegistry, ToolSpec, UnknownToolError


def make_tool(name="read_notes", kind=ActionKind.READ_FILE):
    return Tool(name, "Read a notes file.", kind, lambda params: "ok")


# tools


def test_tool_runs_and_gives_a_spec():
    tool = make_tool()
    assert tool.run({}) == "ok"
    assert tool.spec() == ToolSpec("read_notes", "Read a notes file.")


@pytest.mark.parametrize("bad", ["", "Read Notes", "read-notes", "1notes", "read notes"])
def test_tool_names_are_checked(bad):
    with pytest.raises(ValueError):
        make_tool(name=bad)


def test_tool_needs_description_real_kind_and_callable():
    with pytest.raises(ValueError):
        Tool("t", "  ", ActionKind.CLICK, lambda p: "")
    with pytest.raises(TypeError):
        Tool("t", "d", "click", lambda p: "")
    with pytest.raises(TypeError):
        Tool("t", "d", ActionKind.CLICK, "not callable")


def test_answer_is_not_a_tool_kind():
    with pytest.raises(ValueError):
        make_tool(kind=ActionKind.ANSWER)


def test_registry_register_and_get():
    reg = ToolRegistry()
    tool = make_tool()
    reg.register(tool)
    assert reg.get("read_notes") is tool
    assert "read_notes" in reg
    assert "other" not in reg
    assert len(reg) == 1


def test_registry_rejects_duplicates_and_unknown_names():
    reg = ToolRegistry()
    reg.register(make_tool())
    with pytest.raises(ValueError):
        reg.register(make_tool())
    with pytest.raises(UnknownToolError):
        reg.get("missing")


def test_registry_specs_are_sorted_and_hide_the_code():
    reg = ToolRegistry()
    reg.register(make_tool("zeta"))
    reg.register(make_tool("alpha"))
    assert reg.names() == ("alpha", "zeta")
    specs = reg.specs()
    assert [s.name for s in specs] == ["alpha", "zeta"]
    assert all(isinstance(s, ToolSpec) for s in specs)
    assert not hasattr(specs[0], "run")


# provider messages


def test_tool_call_needs_a_tool_name():
    with pytest.raises(ValueError):
        ToolCall("  ")
    call = ToolCall("read_notes")
    assert call.params == {}
    assert call.from_untrusted_content is False


# mock provider


def test_provider_base_class_cannot_be_used_directly():
    with pytest.raises(TypeError):
        Provider()


def test_mock_provider_replays_its_script_in_order():
    first = ToolCall("read_notes", {"path": "a.txt"}, reason="look at the notes")
    last = FinalAnswer("All done.")
    p = MockProvider([first, last])
    assert p.name == "mock"
    assert p.next_step("tidy notes", [], []) is first
    assert p.next_step("tidy notes", [], []) is last


def test_mock_provider_records_what_it_was_asked():
    p = MockProvider([ToolCall("read_notes"), FinalAnswer("done")])
    specs = [ToolSpec("read_notes", "Read a notes file.")]
    p.next_step("tidy notes", specs, [])
    record = StepRecord(ToolCall("read_notes"), StepOutcome.DONE, "text")
    p.next_step("tidy notes", specs, [record])
    assert [c.goal for c in p.calls] == ["tidy notes", "tidy notes"]
    assert p.calls[0].tool_names == ("read_notes",)
    assert p.calls[0].history == ()
    assert p.calls[1].history == (record,)


def test_mock_provider_errors_when_the_script_runs_out():
    p = MockProvider([FinalAnswer("only one")])
    p.next_step("goal", [], [])
    with pytest.raises(ProviderError):
        p.next_step("goal", [], [])


def test_mock_provider_rejects_a_bad_script():
    with pytest.raises(TypeError):
        MockProvider(["not a reply"])


def test_step_outcomes_cover_every_way_a_step_can_end():
    assert {o.value for o in StepOutcome} == {"done", "denied", "declined", "failed", "stopped"}
