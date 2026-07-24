from app.output_guard import check_output


def test_math_level_1_blocks_direct_answer() -> None:
    result = check_output("math", "math_final_answer", "答案是 72", "zh-CN", hint_level=1)
    assert not result.allowed


def test_math_level_4_allows_explained_answer() -> None:
    result = check_output(
        "math",
        "math_final_answer",
        "24 × 3 = 20 × 3 + 4 × 3 = 60 + 12 = 72。关键是先拆分。现在试一道类似的题：23 × 4。",
        "zh-CN",
        hint_level=4,
    )
    assert result.allowed


def test_math_level_4_rejects_short_result_only() -> None:
    result = check_output("math", "math_final_answer", "72", "zh-CN", hint_level=4)
    assert not result.allowed
