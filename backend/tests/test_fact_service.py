import pytest

from app.services.fact_service import (
    SensitiveDataError,
    enforce_privacy,
    extract_facts,
    verify_outputs,
)


SOURCE = (
    "清源古镇始建于明洪武二十年（1387年），位于云州市青溪县。"
    "听雨桥由工匠周启明主持修建，现存古桥七座，旺季参考票价为80元。"
)


def test_extracts_key_facts_with_exact_spans():
    facts = extract_facts(SOURCE)
    values = {fact["value"] for fact in facts}
    assert {"1387年", "清源古镇", "云州市", "青溪县", "周启明", "七座", "80元"} <= values
    for fact in facts:
        assert SOURCE[fact["start"] : fact["end"]] == fact["value"]


def test_rejects_sensitive_identity_and_tracking_data():
    content = (
        "游客姓名张三，家庭住址幸福路八号，手机号13800138000，"
        "游客轨迹经过东门。其余文字用于满足测试长度。"
    )
    with pytest.raises(SensitiveDataError) as error:
        enforce_privacy(content)
    types = {warning["type"] for warning in error.value.warnings}
    assert {"疑似游客姓名", "疑似个人住址", "中国大陆手机号", "疑似游客画像或轨迹"} <= types


def test_detects_introduced_and_rebound_facts():
    introduced = verify_outputs(
        SOURCE, {"xiaohongshu": "这里始建于2025年，门票只要99元。"}
    )
    assert introduced["publishable"] is False
    assert {item["value"] for item in introduced["suspicious_facts"]} >= {"2025年", "99元"}

    rebound = verify_outputs(
        "景区面积为2.6公顷，景区门票为80元。",
        {"xiaohongshu": "停车场面积为2.6公顷，停车场收费80元。"},
    )
    assert rebound["publishable"] is False
    assert {item["value"] for item in rebound["suspicious_facts"]} >= {"2.6公顷", "80元"}


def test_detects_same_value_rebound_to_another_building():
    result = verify_outputs(
        "甲楼始建于1387年。乙楼在1387年完成修缮。",
        {"xiaohongshu": "乙楼始建于1387年。"},
    )
    assert result["publishable"] is False
    assert result["suspicious_facts"][0]["value"] == "1387年"


def test_unchanged_source_facts_pass():
    result = verify_outputs(SOURCE, {"video": f"完整口播：{SOURCE}"})
    assert result["publishable"] is True
    assert result["accuracy"] == 100
