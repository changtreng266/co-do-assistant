"""Kiểm thử helper AI Gateway (ShopAIKey / OpenAI-Compatible) mà không gọi API thật hoặc tiêu tốn quota."""
import io
import json
import unittest
from unittest.mock import MagicMock, patch

from services import gemini_service as gemini


class GeminiServiceTests(unittest.TestCase):
    def test_error_classification(self):
        self.assertEqual(gemini._classify_error(403, "PERMISSION_DENIED"), "auth")
        self.assertEqual(gemini._classify_error(404, "MODEL_NOT_FOUND"), "model")
        self.assertEqual(gemini._classify_error(429, "RATE_LIMIT_EXCEEDED"), "quota")

    def test_parse_voice_json(self):
        answer, transcript = gemini._parse_voice_response(
            '{"cau_hoi":"Tôi muốn đi đâu?","tra_loi":"Bạn có thể thăm Hoa Lư."}'
        )
        self.assertEqual(answer, "Bạn có thể thăm Hoa Lư.")
        self.assertEqual(transcript, "Tôi muốn đi đâu?")

    def test_detect_tts_language(self):
        examples = (
            ("こんにちは", "ja"),
            ("안녕하세요", "ko"),
            ("你好", "zh-CN"),
            ("Xin chào Cố Đô", "vi"),
            ("Bonjour, merci beaucoup", "fr"),
            ("Welcome to the heritage site", "en"),
        )
        for text, expected_language in examples:
            with self.subTest(text=text):
                self.assertEqual(gemini._detect_tts_lang(text), expected_language)

    @patch.object(gemini, "gTTS")
    def test_text_to_speech_auto_uses_detected_language(self, mock_gtts):
        mock_gtts.return_value.write_to_fp.side_effect = lambda fp: fp.write(b"audio")

        audio = gemini.text_to_speech_auto("**こんにちは**")

        mock_gtts.assert_called_once_with(text="こんにちは", lang="ja")
        self.assertEqual(audio, b"audio")

    def test_history_merges_adjacent_roles_and_strips_voice_prefix(self):
        history = gemini.build_openai_messages(
            [
                {"role": "user", "content": "🎙️ Xin chào"},
                {"role": "user", "content": "Tôi muốn đến Hoa Lư"},
                {"role": "assistant", "content": "Bạn có thể đi vào buổi sáng."},
            ],
            "Bạn là hướng dẫn viên",
        )
        self.assertEqual([item["role"] for item in history], ["system", "user", "assistant"])
        self.assertEqual(history[1]["content"], "Xin chào\nTôi muốn đến Hoa Lư")

    @patch.object(gemini, "get_base_url", return_value="https://api.shopaikey.com/v1")
    @patch.object(gemini, "get_model_name", return_value="gemini-3.8-flash")
    @patch.object(gemini, "get_api_key", return_value="test-key")
    @patch("services.gemini_service.urllib.request.urlopen")
    def test_fetch_text_reply_with_mocked_provider(self, mock_urlopen, _key, _model, _url):
        fake_payload = json.dumps({"choices": [{"message": {"content": "Xin chào du khách!"}}]}).encode("utf-8")
        mock_resp = MagicMock()
        mock_resp.read.return_value = fake_payload
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp

        result = gemini.fetch_gemini_reply(
            [{"role": "user", "content": "Xin chào"}], "Bạn là hướng dẫn viên"
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.text, "Xin chào du khách!")

    @patch.object(gemini, "get_base_url", return_value="https://api.shopaikey.com/v1")
    @patch.object(gemini, "get_model_name", return_value="gemini-3.8-flash")
    @patch.object(gemini, "get_api_key", return_value="test-key")
    @patch("services.gemini_service.urllib.request.urlopen")
    def test_audio_prompt_requests_reply_in_same_language(
        self, mock_urlopen, _key, _model, _url
    ):
        fake_payload = json.dumps(
            {"choices": [{"message": {"content": '{"cau_hoi":"Hi","tra_loi":"Hello"}'}}]}
        ).encode("utf-8")
        mock_resp = MagicMock()
        mock_resp.read.return_value = fake_payload
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp

        result = gemini.fetch_gemini_reply(
            [{"role": "user", "content": "Earlier question"}],
            "You are a tour guide",
            audio_bytes=b"audio",
        )

        request = mock_urlopen.call_args.args[0]
        payload = json.loads(request.data)
        audio_prompt = payload["messages"][-1]["content"][0]["text"]
        self.assertTrue(result.ok)
        self.assertIn("EXACT SAME LANGUAGE", audio_prompt)
        self.assertIn("exact verbatim transcript", audio_prompt)


if __name__ == "__main__":
    unittest.main()