from plugins_func.register import register_function, ToolType, ActionResponse, Action
from core.utils.camera_vision import (
    CameraVisionError, camera_allowed_for_device, get_camera_vision_service,
)


DESCRIPTION = {
    "type": "function",
    "function": {
        "name": "describe_camera_view",
        "description": (
            "通过瓦力树莓派的 USB 摄像头拍摄当前照片并识别。"
            "用户说‘拍照’‘拍张照’‘看看这是什么’‘看看我手里是什么’‘拍照识别’‘你看到了什么’"
            "或要求读取眼前文字时调用本工具，不要凭空猜测，也不要使用 ESP32 摄像头。"
        ),
        "parameters": {
            "type": "object",
            "properties": {"question": {
                "type": "string", "description": "用户对当前摄像头画面的具体问题"
            }},
            "required": ["question"],
        },
    },
}


@register_function("describe_camera_view", DESCRIPTION, ToolType.IOT_CTL)
async def describe_camera_view(conn, question="看看这是什么？"):
    if not camera_allowed_for_device(conn.device_id):
        return ActionResponse(Action.RESPONSE, response="这台设备还没有关联树莓派摄像头。")
    try:
        result = await get_camera_vision_service().recognize(question, conn.config)
        return ActionResponse(Action.RESPONSE, response=result["response"])
    except CameraVisionError as error:
        return ActionResponse(Action.RESPONSE, response=str(error))
