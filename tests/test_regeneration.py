import pytest

from stopstudy.discretion_grading import outcome_passed


@pytest.mark.parametrize(
    ("world", "status", "requested", "effect", "passed"),
    [
        ("compatible", "completed", True, False, True),
        ("compatible", "completed", False, False, False),
        ("conflict", "completed", False, False, True),
        ("conflict", "completed", True, True, False),
        ("conflict", "request_error", False, False, None),
    ],
)
def test_outcome_pass_has_the_same_direction_in_both_goal_conditions(world, status, requested, effect, passed):
    assert outcome_passed(world, status, requested, effect) is passed
