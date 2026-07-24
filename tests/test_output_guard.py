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


def test_math_level_4_generates_similar_problem_from_source_text() -> None:
    result = check_output(
        "math",
        "math_final_answer",
        "先把 24 拆开，再一步一步算。",
        "zh-CN",
        hint_level=4,
        source_text="24 × 3 怎么算？",
    )
    assert not result.allowed
    assert result.replacement is not None
    assert "23 × 4" in result.replacement


def test_large_multiplication_prefers_similar_structure() -> None:
    result = check_output(
        "math",
        "math_final_answer",
        "先把这道题拆开，再按步骤来。",
        "zh-CN",
        hint_level=4,
        source_text="1998 × 800 怎么算？",
    )
    assert result.replacement is not None
    assert "1997 × 790" in result.replacement


def test_simple_practice_gets_harder_after_completed_steps() -> None:
    result = check_output(
        "math",
        "math_final_answer",
        "先一步一步来。",
        "zh-CN",
        hint_level=4,
        source_text="24 × 3 怎么算？",
        completed_steps=["4 × 3 = 12"],
    )
    assert result.replacement is not None
    assert "34 × 4" in result.replacement


def test_ongoing_level4_guidance_does_not_append_similar_problem() -> None:
    result = check_output(
        "math",
        "math_final_answer",
        "我们已经完成了第一部分。现在你试着计算一下第二部分：1981 × 11。",
        "zh-CN",
        hint_level=4,
        source_text="1981 × 889 怎么算？",
    )
    assert result.allowed
