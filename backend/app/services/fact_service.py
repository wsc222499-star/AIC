import re
from dataclasses import dataclass
from typing import Iterable


TYPE_LABELS = {
    "date": "年代/时间",
    "price": "票价/金额",
    "person": "人物",
    "place": "地点/景点",
    "culture": "典故/专名",
    "number": "数字/数量",
    "honor": "荣誉/等级",
}

CHINESE_NUMBER = "〇零一二两三四五六七八九十百千万亿"
PLACE_SUFFIX = (
    "风景名胜区|自然保护区|遗址公园|森林公园|湿地公园|博物馆|纪念馆|"
    "古建筑群|古村落|风景区|度假区|古城|古镇|山|峰|岭|谷|峡|湖|江|"
    "河|溪|泉|瀑布|寺|庙|祠|宫|殿|楼|阁|塔|亭|台|桥|洞|岩|潭|"
    "城墙|广场|故居|遗址"
)


@dataclass(frozen=True)
class PatternDefinition:
    fact_type: str
    pattern: re.Pattern
    group: int = 0
    priority: int = 50


FACT_PATTERNS = [
    PatternDefinition(
        "date",
        re.compile(r"(?:公元前?\s*)?\d{3,4}年(?:\d{1,2}月(?:\d{1,2}日)?)?"),
        priority=100,
    ),
    PatternDefinition(
        "date",
        re.compile(r"(?:夏|商|周|秦|汉|唐|宋|元|明|清|民国)[一二三四五六七八九十百千万\d]{1,8}年"),
        priority=100,
    ),
    PatternDefinition(
        "date", re.compile(r"(?:每)?(?:星期|周)[一二三四五六日天]"), priority=98
    ),
    PatternDefinition(
        "price",
        re.compile(
            rf"(?:人民币\s*)?(?:\d+(?:\.\d+)?|[{CHINESE_NUMBER}]+)\s*(?:万元|元|块钱|块)"
        ),
        priority=98,
    ),
    PatternDefinition("price", re.compile(r"免费开放|免费参观|免票|免费|无需门票"), priority=98),
    PatternDefinition(
        "honor",
        re.compile(
            r"世界(?:文化和自然|文化|自然)遗产|全国重点文物保护单位|"
            r"国家级非物质文化遗产|国家历史文化名城|(?:国家)?[1-5一二三四五]A(?:级)?(?:旅游)?景区"
        ),
        priority=96,
    ),
    PatternDefinition(
        "person",
        re.compile(
            r"(?:工匠|建筑师|设计师|诗人|画家|将领|皇帝|学者|作者|负责人)"
            r"\s*[:：]?\s*([\u3400-\u9fff·]{2,5}?)(?=\s*(?:主持|负责|设计|"
            r"修建|创作|题写|营建|发现|[,，。；;\n]|$))"
        ),
        group=1,
        priority=94,
    ),
    PatternDefinition(
        "person",
        re.compile(
            r"(?:由|为)(?:工匠|建筑师|设计师|诗人|画家|将领|皇帝|学者|作者|负责人)?"
            r"([\u3400-\u9fff·]{2,5}?)(?=\s*(?:主持|负责|设计|修建|创作|题写|营建|发现))"
        ),
        group=1,
        priority=94,
    ),
    PatternDefinition(
        "place",
        re.compile(r"([\u3400-\u9fff]{1,12}?(?:特别行政区|自治区|自治州|省|市|县|区|镇|乡|村))"),
        group=1,
        priority=92,
    ),
    PatternDefinition(
        "place",
        re.compile(rf"([\u3400-\u9fff]{{1,12}}?(?:{PLACE_SUFFIX}))"),
        group=1,
        priority=90,
    ),
    PatternDefinition("culture", re.compile(r"《([^《》\n]{2,40})》"), group=1, priority=88),
    PatternDefinition(
        "culture",
        re.compile(r"[“\"]([^“”\"\n]{2,24}(?:传说|故事|典故|神话|望月|八景|十景))[”\"]"),
        group=1,
        priority=88,
    ),
    PatternDefinition(
        "number",
        re.compile(
            rf"(?:\d+(?:\.\d+)?|[{CHINESE_NUMBER}]+)\s*"
            r"(?:平方公里|平方米|公顷|公里|千米|厘米|毫米|米|座|处|件|尊|株|棵|"
            r"艘|辆|枚|口|级|层|间|户|人|位|个|条|幅|册|部|项|次|种)"
        ),
        priority=80,
    ),
]

PRIVACY_PATTERNS = [
    ("中国大陆手机号", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    ("身份证号", re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")),
    ("电子邮箱", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)),
    (
        "疑似游客姓名",
        re.compile(
            r"(?:游客|用户|访客|客户)(?:的)?"
            r"(?:(?:真实)?(?:姓名|名字)(?:为|是)?|名为|叫)[：:\s]*[\u3400-\u9fff·]{2,8}"
        ),
    ),
    (
        "疑似个人住址",
        re.compile(
            r"(?:家庭住址|居住地址|个人住址|个人地址|联系地址|游客地址|用户地址|详细住址|住址)"
            r"[：:\s]*(?:位于)?[^，。；;\n]{4,80}"
        ),
    ),
    (
        "疑似生物识别信息",
        re.compile(r"(?:游客|用户|访客|客户).{0,8}(?:人脸|面部照片|指纹|声纹)"),
    ),
    (
        "疑似游客画像或轨迹",
        re.compile(
            r"(?:游客|用户|访客|客户).{0,8}"
            r"(?:画像|偏好|轨迹|定位|经纬度|行程记录|打卡记录|浏览记录|搜索记录|消费记录)"
        ),
    ),
]

RELATION_PATTERNS = {
    "built": re.compile(r"始建|建于|建成|营建"),
    "destroyed": re.compile(r"被毁|毁于|焚毁|拆除"),
    "located": re.compile(r"位于|坐落|地处|隶属"),
    "ticket_price": re.compile(r"票价|门票|售价"),
    "parking_price": re.compile(r"停车费|停车收费"),
    "charge": re.compile(r"收费"),
    "area": re.compile(r"占地|面积"),
    "length": re.compile(r"全长|长度|长约"),
    "height": re.compile(r"高达|高度|高约"),
    "honored": re.compile(r"列入|入选|评为|命名为"),
}

SUBJECT_SUFFIX = re.compile(
    r"(?:景区|景点|古镇|古城|公园|停车场|广场|遗址|建筑|古桥|游客中心|"
    r"博物馆|展馆|桥|楼|塔|殿|寺|庙|宫|馆|园|湖|山|峰|门|街|村|镇|场)$"
)


class SensitiveDataError(ValueError):
    def __init__(self, warnings: list[dict]):
        super().__init__("内容包含疑似个人身份信息、游客画像或轨迹，请先删除或脱敏")
        self.warnings = warnings


def detect_sensitive_data(text: str) -> list[dict]:
    warnings = []
    for label, pattern in PRIVACY_PATTERNS:
        matches = list(pattern.finditer(text))
        if matches:
            warnings.append({"type": label, "count": len(matches)})
    return warnings


def enforce_privacy(text: str) -> None:
    warnings = detect_sensitive_data(text)
    if warnings:
        raise SensitiveDataError(warnings)


def _normalized(value: str) -> str:
    return re.sub(r"[\s“”\"']", "", value).lower()


def _clean_place(value: str, start: int) -> tuple[str, int]:
    boundaries = (
        "坐落在",
        "坐落于",
        "位于",
        "地处",
        "隶属于",
        "其中有",
        "其中",
        "建有",
        "来到",
        "走进",
        "参观",
        "游览",
    )
    for boundary in boundaries:
        index = value.rfind(boundary)
        if index >= 0:
            cut = index + len(boundary)
            value = value[cut:]
            start += cut
    return value, start


def extract_facts(text: str) -> list[dict]:
    candidates = []
    for definition in FACT_PATTERNS:
        for match in definition.pattern.finditer(text):
            value = match.group(definition.group)
            start = match.start(definition.group)
            if definition.fact_type == "place":
                value, start = _clean_place(value, start)
            value = value.strip()
            if len(value) < 2:
                continue
            if definition.fact_type == "place" and value in {
                "景区",
                "公园",
                "古镇",
                "古城",
                "城区",
                "市区",
                "山区",
                "保护区",
                "九宫",
            }:
                continue
            candidates.append(
                {
                    "type": definition.fact_type,
                    "label": TYPE_LABELS[definition.fact_type],
                    "value": value,
                    "start": start,
                    "end": start + len(value),
                    "critical": True,
                    "_priority": definition.priority,
                }
            )

    candidates.sort(key=lambda item: (-item["_priority"], item["start"], -len(item["value"])))
    occupied: set[int] = set()
    seen: set[tuple[str, str]] = set()
    accepted = []
    for item in candidates:
        span = set(range(item["start"], item["end"]))
        key = (item["type"], _normalized(item["value"]))
        if key in seen or occupied.intersection(span):
            continue
        seen.add(key)
        occupied.update(span)
        item.pop("_priority", None)
        accepted.append(item)

    accepted.sort(key=lambda item: item["start"])
    for index, item in enumerate(accepted, 1):
        item["id"] = f"fact-{index}"
    return accepted


def _context(text: str, start: int, end: int, radius: int = 20) -> str:
    return text[max(0, start - radius) : min(len(text), end + radius)]


def _relation_keys(context: str) -> set[str]:
    return {key for key, pattern in RELATION_PATTERNS.items() if pattern.search(context)}


def _subject(context: str, value: str) -> str | None:
    value_index = context.find(value)
    if value_index < 0:
        return None
    prefix = context[:value_index]
    relation_positions = [
        match.start()
        for pattern in RELATION_PATTERNS.values()
        for match in pattern.finditer(prefix)
    ]
    anchor = max(relation_positions) if relation_positions else len(prefix)
    subject_match = re.search(r"[\u3400-\u9fff·]{1,16}$", prefix[:anchor])
    if not subject_match:
        return None
    subject = re.sub(
        r"^(?:其中|目前|当时|后来|如今|园内|景区内|这里|此处|该|本|这座|这处|其)+",
        "",
        subject_match.group(0),
    )
    subject = re.sub(r"(?:于|在|由|的)$", "", subject)
    return subject if SUBJECT_SUFFIX.search(subject) else None


def _compatible_subject(left: str | None, right: str | None) -> bool:
    if not left or not right:
        return True
    return left == right or left.endswith(right) or right.endswith(left)


def verify_outputs(source_text: str, outputs: dict[str, str]) -> dict:
    source_facts = extract_facts(source_text)
    source_by_value: dict[str, list[dict]] = {}
    for fact in source_facts:
        source_by_value.setdefault(_normalized(fact["value"]), []).append(fact)

    suspicious = []
    generated_count = 0
    used_ids: set[str] = set()
    for platform, content in outputs.items():
        for generated in extract_facts(content):
            generated_count += 1
            matches = source_by_value.get(_normalized(generated["value"]), [])
            context = _context(content, generated["start"], generated["end"])
            if not matches:
                suspicious.append(
                    {
                        "platform": platform,
                        "type": generated["type"],
                        "value": generated["value"],
                        "context": context,
                        "reason": "原文事实注册表中不存在该硬事实",
                    }
                )
                continue

            generated_relations = _relation_keys(context)
            generated_subject = _subject(context, generated["value"])
            compatible = False
            for source_fact in matches:
                source_context = _context(
                    source_text, source_fact["start"], source_fact["end"]
                )
                source_relations = _relation_keys(source_context)
                source_subject = _subject(source_context, source_fact["value"])
                if generated_relations.difference(source_relations):
                    continue
                if not _compatible_subject(generated_subject, source_subject):
                    continue
                compatible = True
                used_ids.add(source_fact["id"])
            if not compatible:
                suspicious.append(
                    {
                        "platform": platform,
                        "type": generated["type"],
                        "value": generated["value"],
                        "context": context,
                        "reason": "数值、关系或主体与原文绑定不一致",
                    }
                )

    accurate = max(0, generated_count - len(suspicious))
    accuracy = 100.0 if generated_count == 0 else round(accurate / generated_count * 100, 2)
    return {
        "publishable": accuracy >= 99 and not suspicious,
        "accuracy": accuracy,
        "critical_error_count": len(suspicious),
        "suspicious_facts": suspicious,
        "used_fact_count": len(used_ids),
        "source_fact_count": len(source_facts),
    }
