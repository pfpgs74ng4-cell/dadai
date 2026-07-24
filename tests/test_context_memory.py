from app.context_memory import build_context_messages
from app.policy_engine import decide_policy


def test_build_context_messages_keeps_a_summary_and_recent_turns() -> None:
    messages = [
        {"role": "user", "content": f"第{i}次：我在学 Python"}
        if i % 2 == 0
        else {"role": "assistant", "content": f"第{i}次：我们继续练习"}
        for i in range(1, 16)
    ]

    built = build_context_messages(messages, "你是一个温柔的助手", max_recent_messages=6)

    summary = next((m for m in built if m["role"] == "system" and "上下文摘要" in m["content"]), None)
    assert summary is not None
    assert len([m for m in built if m["role"] in {"user", "assistant"}]) <= 7
    assert built[0]["content"].startswith("你是一个温柔的助手")


def test_coding_policy_allows_small_runnable_examples() -> None:
    decision = decide_policy("帮我写一个 Python 计数器", "coding", "zh-CN")
    assert "最小可运行版本" in decision.guidance

