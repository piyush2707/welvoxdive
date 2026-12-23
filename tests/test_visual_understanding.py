import pytest

from welvoxdive.screen_capture import ScreenFrame
from welvoxdive.visual_understanding import (
    VisualAnalysis,
    VisualUnderstandingAdapter,
)


class FakeVisualAdapter(VisualUnderstandingAdapter):
    def _analyze(self, frame):
        return VisualAnalysis(
            summary="A desktop with an open browser.",
            detected_text=("Welcome", "Search"),
            visible_elements=("Browser window", "Search box"),
        )


def make_frame():
    return ScreenFrame(
        data=b"fake-image-data",
        width=1920,
        height=1080,
    )


def test_visual_analysis_returns_summary():
    adapter = FakeVisualAdapter()

    result = adapter.analyze(make_frame())

    assert result.summary == "A desktop with an open browser."


def test_visual_analysis_returns_detected_text():
    adapter = FakeVisualAdapter()

    result = adapter.analyze(make_frame())

    assert result.detected_text == ("Welcome", "Search")


def test_visual_analysis_returns_visible_elements():
    adapter = FakeVisualAdapter()

    result = adapter.analyze(make_frame())

    assert result.visible_elements == (
        "Browser window",
        "Search box",
    )


def test_visual_analysis_rejects_invalid_frame():
    adapter = FakeVisualAdapter()

    with pytest.raises(TypeError):
        adapter.analyze(b"not-a-screen-frame")


def test_visual_analysis_rejects_invalid_provider_result():
    class InvalidAdapter(VisualUnderstandingAdapter):
        def _analyze(self, frame):
            return "not-an-analysis"

    adapter = InvalidAdapter()

    with pytest.raises(TypeError):
        adapter.analyze(make_frame())


def test_visual_analysis_requires_non_empty_summary():
    with pytest.raises(ValueError):
        VisualAnalysis(summary=" ")


def test_visual_analysis_requires_tuple_detected_text():
    with pytest.raises(TypeError):
        VisualAnalysis(
            summary="A desktop.",
            detected_text=["Welcome"],
        )


def test_visual_analysis_requires_valid_text_entries():
    with pytest.raises(ValueError):
        VisualAnalysis(
            summary="A desktop.",
            detected_text=("",),
        )


def test_visual_analysis_requires_tuple_visible_elements():
    with pytest.raises(TypeError):
        VisualAnalysis(
            summary="A desktop.",
            visible_elements=["Browser"],
        )


def test_visual_analysis_requires_valid_visible_elements():
    with pytest.raises(ValueError):
        VisualAnalysis(
            summary="A desktop.",
            visible_elements=(" ",),
        )
