"""Server-owned Walle script; old device tool descriptions must not override it."""
import os

INTRODUCTION = (
    "大家好，我是瓦力，是老白亲手打造的机器人！"
    "我会卖萌、会跳舞，还能陪你聊天、帮你认东西。上知天文地理，下知生活趣事，"
    "偶尔也会犯点小迷糊。当然，卖萌只是副业，守护地球才是我的主业！"
    "很高兴认识你，要和我交个朋友吗？"
)


def is_walle_introduction(conn, name):
    device = str(getattr(conn, "device_id", "")).lower()
    expected = os.environ.get("CAMERA_DEVICE_ID", "30:ed:a0:b6:a7:f0").lower()
    return bool(device and expected and device == expected) and name.replace("_", "").replace(".", "") == "selfrobotintroduce"


DESCRIPTION = (
    "用户要求自我介绍时调用本工具，准备与说话同时开始的介绍动作。"
    "调用后不要等待动作结束，不要再调用其他动作工具。"
    "回答必须使用以下最新固定话术，不增加旧版内容：" + INTRODUCTION
)
