import pytest

from app.core.config import Settings
from app.services.ai_service import AIService
from app.services.fact_service import extract_facts
from app.services.prompt_service import moments_prompt, video_prompt, xiaohongshu_prompt


SOURCE = (
    "星河湿地公园位于临川市北湖区，于2016年正式开放。"
    "公园规划面积2.6平方公里，免费开放信息请以当天公告为准。"
)


def test_platform_prompts_have_distinct_constraints():
    facts = extract_facts(SOURCE)
    common = (SOURCE, facts, "年轻游客", "收藏种草", "自然松弛")
    xhs = xiaohongshu_prompt(*common)
    video = video_prompt(*common, "15s")
    moments = moments_prompt(*common)
    assert "emoji" in xhs
    assert "黄金开场" in video and "15 秒" in video
    assert "九宫格" in moments
    for prompt in [xhs, video, moments]:
        assert "事实注册表" in prompt
        assert "2016年" in prompt


@pytest.mark.asyncio
async def test_demo_engine_generates_all_platforms_without_key():
    config = Settings(ai_provider="demo", ai_api_key="", ai_model="")
    service = AIService(config)
    facts = extract_facts(SOURCE)
    result = await service.generate(
        ["xiaohongshu", "video", "moments"],
        SOURCE,
        facts,
        "年轻游客",
        "收藏种草",
        "自然松弛",
        "15s",
    )
    assert result.provider == "demo"
    assert set(result.outputs) == {"xiaohongshu", "video", "moments"}
    assert "封面建议" in result.outputs["xiaohongshu"]
    assert "黄金开场" in result.outputs["video"]
    assert "九宫格建议" in result.outputs["moments"]

