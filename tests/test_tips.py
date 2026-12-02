from tips import generate_tips


def make_result(usage, baseline, flagged=None):
    return {"resources": {"water": {
        "usage": usage, "baseline": baseline, "score": 0, "band": "Good",
        "flagged_days": flagged or []}}}


def test_no_issue_gives_positive_message():
    tips = generate_tips(make_result(100, 100))
    assert len(tips) == 1 and "Great job" in tips[0]


def test_high_usage_gives_tip():
    tips = generate_tips(make_result(140, 100))
    assert any("40% above" in t for t in tips)


def test_leak_tip():
    tips = generate_tips(make_result(100, 100), leak_detected=True)
    assert any("leak" in t.lower() for t in tips)


def test_only_water_tip_text():
    tips = generate_tips(make_result(150, 100))
    assert any("showers" in t.lower() for t in tips)
    assert not any("geyser" in t.lower() or "lpg" in t.lower() for t in tips)


def test_repeated_spikes_tip():
    tips = generate_tips(make_result(100, 100, ["d1", "d2", "d3"]))
    assert any("unusually high days" in t for t in tips)
