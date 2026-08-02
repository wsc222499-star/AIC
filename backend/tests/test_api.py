SOURCE = (
    "清源古镇始建于明洪武二十年（1387年），位于云州市青溪县。"
    "镇内听雨桥由工匠周启明主持修建，现存古桥七座。"
    "旺季参考票价为80元，实际价格请以景区当天公告为准。"
)


def payload(platform="all"):
    return {
        "source_text": SOURCE,
        "platform": platform,
        "audience": "年轻游客",
        "goal": "收藏种草",
        "tone": "自然松弛",
        "video_duration": "15s",
    }


def test_health_and_swagger(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["provider"] == "demo"
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_convert_history_cache_and_feedback(client):
    response = client.post("/api/convert", json=payload())
    assert response.status_code == 200
    body = response.json()
    assert set(body["outputs"]) == {"xiaohongshu", "video", "moments"}
    assert body["validation"]["publishable"] is True
    assert body["provider"] == "demo"
    assert body["cached"] is False

    cached = client.post("/api/convert", json=payload())
    assert cached.status_code == 200
    assert cached.json()["cached"] is True
    assert cached.json()["id"] == body["id"]

    history = client.get("/api/history")
    assert history.status_code == 200
    assert history.json()["total"] == 1
    assert history.json()["items"][0]["source_text"] == SOURCE

    feedback = client.post(
        "/api/feedback",
        json={
            "conversion_id": body["id"],
            "platform": "xiaohongshu",
            "rating": 5,
            "comment": "结构清晰",
        },
    )
    assert feedback.status_code == 201
    assert feedback.json()["rating"] == 5


def test_streaming_sse_contract(client):
    with client.stream("POST", "/api/convert/stream", json=payload("xiaohongshu")) as response:
        assert response.status_code == 200
        content = "".join(response.iter_text())
    assert "event: progress" in content
    assert "event: chunk" in content
    assert "event: complete" in content
    assert '"platform": "xiaohongshu"' in content


def test_generate_image_in_demo_mode(client):
    response = client.post(
        "/api/images/generate",
        json={
            "prompt": (
                "清晨薄雾中的江南古镇，纪实旅行摄影，"
                "画面自然真实，不添加文字或水印"
            ),
            "size": "1024x1536",
            "quality": "medium",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "demo"
    assert body["model"] == "local-preview"
    assert body["image_url"].startswith("data:image/svg+xml;base64,")
    assert body["size"] == "1024x1536"


def test_generate_image_validates_prompt_and_privacy(client):
    invalid = client.post(
        "/api/images/generate",
        json={"prompt": "太短", "size": "1024x1024", "quality": "low"},
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"

    private = client.post(
        "/api/images/generate",
        json={
            "prompt": "为游客姓名张三和手机号13800138000制作一张个人旅行海报",
            "size": "1024x1024",
            "quality": "low",
        },
    )
    assert private.status_code == 422
    assert private.json()["error"]["code"] == "SENSITIVE_DATA_REJECTED"


def test_privacy_rejected_before_conversion(client):
    private_source = (
        "这是纯合成隐私测试：游客姓名张三，家庭住址幸福路八号，"
        "手机号13800138000。其余文字用于满足最小长度要求。"
    )
    response = client.post(
        "/api/convert",
        json={**payload(), "source_text": private_source},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "SENSITIVE_DATA_REJECTED"
    assert len(body["error"]["warnings"]) >= 3


def test_validation_and_missing_feedback_record(client):
    invalid = client.post("/api/convert", json={**payload(), "source_text": "太短"})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"

    missing = client.post(
        "/api/feedback",
        json={
            "conversion_id": "00000000-0000-0000-0000-000000000000",
            "platform": "video",
            "rating": 3,
            "comment": "",
        },
    )
    assert missing.status_code == 404
