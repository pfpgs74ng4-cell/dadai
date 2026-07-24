from app.learning_state import (
    default_learning_state,
    extract_pending_step,
    update_learning_state,
        infer_math_focus,
)


def test_pending_step_is_extracted_from_assistant_prompt() -> None:
    pending = extract_pending_step("你能告诉我 8 乘以 3 是多少吗？")
    assert pending == "8 × 3"


def test_correct_answer_moves_pending_step_to_completed() -> None:
    state = default_learning_state("conv-1")
    state.pending_step = "9 × 3"
    updated = update_learning_state(state, "correct", child_message="27")
    assert updated.pending_step == ""
    assert "9 × 3 = 27" in (updated.completed_steps or [])



def test_infer_math_focus_prefers_next_place_value() -> None:
    state = default_learning_state("conv-3")
    state.current_goal = "1989 × 3"
    state.completed_steps = ["9 × 3 = 27"]
    focus = infer_math_focus(state)
    assert "十位" in focus
    assert "8 × 3" in focus

def test_new_question_clears_completed_steps() -> None:
    state = default_learning_state("conv-2")
    state.pending_step = "8 × 3"
    state.completed_steps = ["9 × 3 = 27"]
    updated = update_learning_state(state, "new_question", current_goal="24 × 3")
    assert updated.pending_step == ""
    assert updated.completed_steps == []from __future__ import annotations

import uuid

from app.learning_state import (
    LearningState,
    clamp_hint_level,
    default_learning_state,
    load_learning_state,
    reset_learning_state,
    save_learning_state,
    update_learning_state,
)


def test_default_learning_state_is_level_1() -> None:
    state = default_learning_state(str(uuid.uuid4()))
    assert state.hint_level == 1
    assert state.failed_attempts == 0
    assert state.successful_attempts == 0
    assert state.last_assessment == ""


def test_update_learning_state_more_help() -> None:
    state = default_learning_state(str(uuid.uuid4()))
    state = update_learning_state(state, assessment="attempt", action="more_help")
    assert state.hint_level == 2


def test_update_learning_state_full_explanation() -> None:
    state = default_learning_state(str(uuid.uuid4()))
    state = update_learning_state(state, assessment="attempt", action="full_explanation")
    assert state.hint_level == 4


def test_update_learning_state_incorrect_then_upgrade() -> None:
    state = default_learning_state(str(uuid.uuid4()))
    state = update_learning_state(state, assessment="incorrect")
    assert state.hint_level == 1
    assert state.failed_attempts == 1
    state = update_learning_state(state, assessment="incorrect")
    assert state.hint_level == 2
    assert state.failed_attempts == 0


def test_update_learning_state_correct_resets_to_level_1() -> None:
    state = default_learning_state(str(uuid.uuid4()))
    state.hint_level = 3
    state.failed_attempts = 2
    state = update_learning_state(state, assessment="correct")
    assert state.hint_level == 1
    assert state.failed_attempts == 0
    assert state.successful_attempts == 1


def test_learning_state_persists_in_database() -> None:
    conversation_id = str(uuid.uuid4())
    state = LearningState(conversation_id=conversation_id)
    state.hint_level = 3
    state.failed_attempts = 1
    save_learning_state(state)
    loaded = load_learning_state(conversation_id)
    assert loaded.conversation_id == conversation_id
    assert loaded.hint_level == 3
    assert loaded.failed_attempts == 1


def test_reset_learning_state_restores_defaults() -> None:
    conversation_id = str(uuid.uuid4())
    state = LearningState(conversation_id=conversation_id, hint_level=4, failed_attempts=2)
    save_learning_state(state)
    reset_learning_state(conversation_id)
    loaded = load_learning_state(conversation_id)
    assert loaded.hint_level == 1
    assert loaded.failed_attempts == 0
