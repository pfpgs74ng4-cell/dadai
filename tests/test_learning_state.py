from __future__ import annotations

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
