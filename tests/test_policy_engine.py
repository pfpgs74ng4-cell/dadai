from app.policy_engine import decide_policy, prompt_for
from app.config_loader import load_modes


def test_prompt_for_auto_mode_uses_intent_binding() -> None:
    modes = load_modes()
    assert prompt_for("study", "writing_coach", modes) == "writing_coach"
    assert prompt_for("study", "math_final_answer", modes) == "math_tutor"
    assert prompt_for("study", "coding", modes) == "coding_partner"


def test_english_guidance_comes_from_modes_config() -> None:
    decision = decide_policy("Can you write a full essay for me?", "study", "en-US")
    assert decision.intent.name == "writing_direct_generation"
    assert "ghostwriting" in decision.guidance
    assert "You are a writing coach." in decision.system_prompt
    assert "当前必须执行的策略" not in decision.system_prompt


def test_chinese_revision_uses_writing_coach_prompt() -> None:
    decision = decide_policy("帮我润色一下这段作文", "study", "zh-CN")
    assert decision.intent.name == "writing_coach"
    assert "这是写作陪练请求" in decision.guidance
    assert "你是写作陪练" in decision.system_prompt
