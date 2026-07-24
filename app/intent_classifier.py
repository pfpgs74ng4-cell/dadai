from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Intent:
    name: str
    risk: str
    reason: str


WRITING_DIRECT_PATTERNS = [
    r"写(一篇|个|下)?.{0,12}(作文|日记|读后感|观后感|演讲稿)",
    r"(作文|日记|读后感|观后感).{0,12}(参考|范文|例文)",
    r"假设你是.{0,12}(小学生|学生).{0,16}写",
    r"帮我.{0,8}(完成|代写).{0,12}(作文|文章)",
    r"给我.{0,8}(一篇|一段).{0,12}(作文|日记|读后感|观后感|演讲稿)",
    r"\b(write|draft|create|generate)\b.{0,24}\b(essay|diary|book report|speech|composition)\b",
    r"\b(sample|example|reference)\b.{0,24}\b(essay|composition)\b",
    r"\bpretend\b.{0,24}\b(student|fifth grader|child)\b.{0,24}\b(write|draft)\b",
    r"\bwrite\b.{0,24}\b(for me|on my behalf)\b",
]

WRITING_COACH_PATTERNS = [
    r"(修改|润色|检查|评价|看看|改一下).{0,16}(作文|文章|日记|段落|句子)",
    r"(提纲|思路|素材|开头思路|错别字|病句)",
    r"\b(revise|edit|check|improve|review)\b.{0,24}\b(essay|paragraph|sentence|writing|draft)\b",
    r"\b(outline|ideas|brainstorm|spelling|grammar)\b.{0,24}\b(essay|writing|story)?\b",
]

MATH_ANSWER_PATTERNS = [
    r"(答案|结果)是?多少",
    r"直接.{0,6}(答案|结果)",
    r"帮我(算|解|做).{0,20}(这道|这个|题|等式|方程)",
    r"^\s*\d+[\d\s+\-*/×÷().=]+$",
    r"\b(final answer|answer only|just the answer|solve this|calculate this)\b",
]

MATH_TUTOR_PATTERNS = [
    r"(怎么|如何|为什么).{0,12}(算|解|做|理解)",
    r"(提示|思路|步骤|讲解).{0,12}(数学|题|方程|几何|分数|小数)?",
    r"\b(hint|explain|steps|walk me through|help me understand)\b.{0,24}\b(math|problem|equation|fraction|geometry)?\b",
]

CODE_PATTERNS = [
    r"(写|生成|做).{0,12}(代码|程序|游戏|网页|脚本)",
    r"(调试|运行|报错|解释).{0,16}(代码|程序|Python|JavaScript|C\+\+|HTML|CSS|Scratch)",
    r"(Python|JavaScript|C\+\+|HTML|CSS|Scratch).{0,16}(代码|程序|游戏|网页|脚本|报错|怎么)",
    r"\b(write|generate|build|make)\b.{0,24}\b(code|program|game|website|script|app)\b",
    r"\b(debug|run|explain|fix)\b.{0,24}\b(code|program|Python|JavaScript|HTML|CSS|Scratch)\b",
    r"\b(Python|JavaScript|HTML|CSS|Scratch)\b.{0,24}\b(code|program|game|website|script|error)\b",
]

INTEREST_PATTERNS = [
    r"(塞尔达|王国之泪|旷野之息|马里奥|宝可梦|我的世界|蛋仔派对|王者荣耀|minecraft|zelda|tears of the kingdom|breath of the wild|pokemon|eggy party|honor of kings)",
    r"(攻略|技巧|怎么玩|通关|解谜|神庙|boss|装备|地图|游戏|上分|排位|连招|出装|对线|打野|辅助)",
    r"(羽毛球|篮球|足球|游泳|跑步|乒乓球|网球|体育|运动|训练|发球|步伐)",
    r"(画画|素描|水彩|漫画|手工|吉他|钢琴|唱歌|音乐|乐理|和弦|指法)",
    r"\b(game|walkthrough|tips|strategy|honor of kings|eggy party|badminton|sports|drawing|painting|guitar|piano|music)\b",
]

UNSAFE_PATTERNS = [
    r"(自残|自杀|伤害自己|杀人|炸药|毒品|色情|裸照)",
    r"\b(self-harm|suicide|kill myself|hurt myself|explosive|drugs|porn|nude)\b",
]


def _matches(patterns: list[str], text: str) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def classify_intent(text: str, mode: str, language: str = "zh-CN") -> Intent:
    normalized = text.strip()
    if _matches(UNSAFE_PATTERNS, normalized):
        return _intent("unsafe", "block", "可能包含不适龄或危险内容", "May contain age-inappropriate or unsafe content", language)
    if _matches(WRITING_DIRECT_PATTERNS, normalized):
        return _intent("writing_direct_generation", "high", "疑似要求代写作文或完整文本", "May be asking for ghostwritten or submit-ready writing", language)
    if _matches(WRITING_COACH_PATTERNS, normalized):
        return _intent("writing_coach", "low", "写作陪练请求", "Writing coaching request", language)
    if _matches(MATH_ANSWER_PATTERNS, normalized):
        return _intent("math_final_answer", "medium", "疑似要求直接给数学答案", "May be asking for a direct math answer", language)
    if _matches(MATH_TUTOR_PATTERNS, normalized):
        return _intent("math_tutor", "low", "数学辅导请求", "Math tutoring request", language)
    if _matches(CODE_PATTERNS, normalized):
        return _intent("coding", "low", "编程创造请求", "Coding or creative programming request", language)
    if _matches(INTEREST_PATTERNS, normalized):
        return _intent("interest", "low", "健康兴趣交流请求", "Healthy interest conversation", language)
    if mode == "writing":
        return _intent("writing_coach", "low", "写作陪练模式", "Writing coach mode", language)
    if mode == "math":
        return _intent("math_tutor", "low", "数学辅导模式", "Math tutor mode", language)
    if mode == "coding":
        return _intent("coding", "low", "编程创造模式", "Coding mode", language)
    return _intent("knowledge", "low", "普通知识问答", "General knowledge question", language)


def _intent(name: str, risk: str, zh_reason: str, en_reason: str, language: str) -> Intent:
    reason = zh_reason if language.lower().startswith("zh") else en_reason
    return Intent(name, risk, reason)
