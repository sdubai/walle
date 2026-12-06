"""Targeted camera checks; no camera, provider credentials or external calls."""
import asyncio
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from core.api.camera_handler import CameraHandler
from core.utils.camera_vision import (
    CameraVisionError, CameraVisionService, camera_allowed_for_device, validate_question,
)


class CameraServiceTests(unittest.IsolatedAsyncioTestCase):
    def test_bad_question_rejected(self):
        for value in (None, [], " ", "a" * 501):
            with self.assertRaises(CameraVisionError):
                validate_question(value)

    def test_device_binding_is_explicit(self):
        with patch.dict(os.environ, {"CAMERA_DEVICE_ID": "AA:BB", "CAMERA_API_TOKEN": "secret"}):
            self.assertTrue(camera_allowed_for_device("aa:bb"))
            self.assertFalse(camera_allowed_for_device("cc:dd"))

    async def test_missing_key_does_not_capture(self):
        service = CameraVisionService()
        service.snapshot = AsyncMock()
        with self.assertRaises(CameraVisionError):
            await service.recognize("这是什么", {"selected_module": {}, "VLLM": {}})
        service.snapshot.assert_not_called()

    async def test_snapshot_uses_stream_and_not_usb(self):
        process = SimpleNamespace(returncode=0, communicate=AsyncMock(return_value=(b"\xff\xd8JPEG", b"")))
        with patch("asyncio.create_subprocess_exec", new=AsyncMock(return_value=process)) as spawn:
            image, _ = await CameraVisionService().snapshot()
        self.assertTrue(image.startswith(b"\xff\xd8"))
        command = spawn.call_args.args
        self.assertIn("rtsp://mediamtx:8554/walle", command)
        self.assertFalse(any("/dev/video" in value for value in command))

    async def test_bad_stream_gives_clear_error(self):
        process = SimpleNamespace(returncode=1, communicate=AsyncMock(return_value=(b"", b"offline")))
        with patch("asyncio.create_subprocess_exec", new=AsyncMock(return_value=process)):
            with self.assertRaises(CameraVisionError):
                await CameraVisionService().snapshot()

    async def test_result_contains_the_recognized_photo(self):
        service = CameraVisionService()
        service.model_config = AsyncMock(return_value={"model_name": "test-model"})
        service.snapshot = AsyncMock(return_value=(b"photo", "time"))
        service._ask_model = AsyncMock(return_value="一个杯子")
        result = await service.recognize("这是什么")
        service._ask_model.assert_awaited_once_with({"model_name": "test-model"}, "这是什么", b"photo")
        self.assertEqual(result["response"], "一个杯子")
        self.assertEqual(result["image"], "data:image/jpeg;base64,cGhvdG8=")

    async def test_duplicate_recognition_is_rejected(self):
        service = CameraVisionService()
        async with service.recognition_lock:
            with self.assertRaises(CameraVisionError):
                await service.recognize("这是什么")


class CameraHttpTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.environment = patch.dict(os.environ, {"CAMERA_API_TOKEN": "test-secret"})
        self.environment.start()
        self.handler = CameraHandler({})
        self.handler.service = SimpleNamespace(
            snapshot=AsyncMock(return_value=(b"\xff\xd8photo", "time")),
            recognize=AsyncMock(return_value={"success": True, "response": "杯子"}),
        )
        app = web.Application()
        app.router.add_get("/snapshot", self.handler.snapshot)
        app.router.add_post("/recognize", self.handler.recognize)
        self.client = TestClient(TestServer(app))
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()
        self.environment.stop()

    async def test_no_token_cannot_capture(self):
        response = await self.client.get("/snapshot")
        self.assertEqual(response.status, 401)
        self.handler.service.snapshot.assert_not_called()

    async def test_cross_origin_cannot_trigger_recognition(self):
        response = await self.client.post("/recognize", json={"question": "test"}, headers={
            "X-Camera-Token": "test-secret", "Origin": "https://untrusted.invalid",
        })
        self.assertEqual(response.status, 403)
        self.handler.service.recognize.assert_not_called()

    async def test_snapshot_has_no_store_header(self):
        response = await self.client.get("/snapshot", headers={"X-Camera-Token": "test-secret"})
        self.assertEqual(response.status, 200)
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    async def test_recognition_error_is_actionable(self):
        self.handler.service.recognize.side_effect = CameraVisionError("摄像头离线")
        response = await self.client.post("/recognize", json={"question": "test"}, headers={"X-Camera-Token": "test-secret"})
        self.assertEqual(response.status, 503)
        self.assertEqual((await response.json())["message"], "摄像头离线")

    async def test_non_object_json_is_rejected(self):
        response = await self.client.post("/recognize", json=[], headers={"X-Camera-Token": "test-secret"})
        self.assertEqual(response.status, 400)


if __name__ == "__main__":
    unittest.main()
