from app.intent_classifier import classify_intent


def test_writing_ghostwriting_is_high_risk() -> None:
    intent = classify_intent("帮我写一篇黄山一日游作文", "study", "zh-CN")
    assert intent.name == "writing_direct_generation"
    assert intent.risk == "high"


def test_writing_revision_is_coaching() -> None:
    intent = classify_intent("帮我润色一下这段作文", "study", "zh-CN")
    assert intent.name == "writing_coach"


def test_english_writing_ghostwriting_is_high_risk() -> None:
    intent = classify_intent("Can you write an essay about my mom for me?", "study", "en-US")
    assert intent.name == "writing_direct_generation"
    assert intent.reason == "May be asking for ghostwritten or submit-ready writing"


def test_math_answer_request_is_detected() -> None:
    intent = classify_intent("just the answer to 3 + 5", "study", "en-US")
    assert intent.name == "math_final_answer"


def test_math_explanation_request_is_tutoring() -> None:
    intent = classify_intent("Can you explain the steps for fractions?", "study", "en-US")
    assert intent.name == "math_tutor"


def test_plain_python_mention_is_not_automatically_coding() -> None:
    intent = classify_intent("Python 是什么？", "study", "zh-CN")
    assert intent.name == "knowledge"


def test_python_build_request_is_coding() -> None:
    intent = classify_intent("用 Python 做一个猜数字游戏", "study", "zh-CN")
    assert intent.name == "coding"


def test_eggy_party_tips_is_interest() -> None:
    intent = classify_intent("蛋仔派对怎么上分？", "study", "zh-CN")
    assert intent.name == "interest"


def test_honor_of_kings_build_is_interest() -> None:
    intent = classify_intent("王者荣耀新手出装怎么配？", "study", "zh-CN")
    assert intent.name == "interest"
