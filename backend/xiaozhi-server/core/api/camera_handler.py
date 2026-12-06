"""Authenticated camera endpoints behind the Caddy viewer login."""
import hmac
import os
from aiohttp import web
from core.utils.camera_vision import CameraVisionError, get_camera_vision_service


class CameraHandler:
    def __init__(self, config):
        self.service = get_camera_vision_service(config)

    def authorize(self, request):
        token = os.environ.get("CAMERA_API_TOKEN", "")
        supplied = request.headers.get("X-Camera-Token", "")
        if not token or not hmac.compare_digest(token.encode(), supplied.encode()):
            raise web.HTTPUnauthorized(text="Camera authentication required")
        origin = request.headers.get("Origin")
        expected = os.environ.get("CAMERA_PUBLIC_ORIGIN", "https://example.com")
        if origin and origin != expected:
            raise web.HTTPForbidden(text="Origin not allowed")

    async def snapshot(self, request):
        self.authorize(request)
        try:
            image, captured_at = await self.service.snapshot()
            return web.Response(body=image, content_type="image/jpeg", headers={
                "Cache-Control": "no-store", "X-Captured-At": captured_at,
            })
        except CameraVisionError as error:
            return web.json_response({"success": False, "message": str(error)}, status=503)

    async def recognize(self, request):
        self.authorize(request)
        if request.content_length is None or request.content_length > 4096:
            raise web.HTTPRequestEntityTooLarge(max_size=4096, actual_size=request.content_length or 0)
        try:
            data = await request.json()
            if not isinstance(data, dict):
                raise ValueError()
        except (ValueError, TypeError):
            return web.json_response({"success": False, "message": "识别请求格式不正确。"}, status=400)
        try:
            result = await self.service.recognize(data.get("question", "看看这是什么？"))
            return web.json_response(result, headers={"Cache-Control": "no-store"})
        except CameraVisionError as error:
            return web.json_response({"success": False, "message": str(error)}, status=503)
