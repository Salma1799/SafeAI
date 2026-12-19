import io
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from PIL import Image

from safeai.vision import MODEL_ID, annotate, boxes, open_image, run_model, vision_tab


def prediction(label="Missing Guardrail", confidence=.73, x=50):
    return dict(x=x,y=50,width=30,height=18,confidence=confidence,**{"class":label})

class VisionTests(unittest.TestCase):
    def test_only_selected_hazard_and_valid_coordinates(self):
        reply = {"image":{"width":100,"height":100},"predictions":[prediction(),
                 prediction("worker_without_helmet"),prediction(confidence=.18),
                 prediction(confidence=float("nan")),prediction(x=7000)]}
        self.assertEqual(boxes(reply,200,100), [((70, 41, 130, 59), .73)])

    def test_malformed_is_not_a_clean_image(self):
        for response in ([], {"error":"offline"}, {"predictions":"invalid"}):
            with self.subTest(response=response), self.assertRaises(ValueError):
                boxes(response,100,100)

    def test_no_detection(self):
        self.assertEqual(boxes({"predictions":[]},100,100), [])

    def test_validation_and_markup(self):
        image = Image.new("RGB",(100,100),"white")
        buf = io.BytesIO()
        image.save(buf,format="PNG")
        self.assertEqual(open_image(buf.getvalue()).size,(100,100))
        with self.assertRaises(ValueError):
            open_image(b"invalid")
        rendered = annotate(image, boxes({"predictions":[prediction()]},100,100))
        self.assertNotEqual(rendered.getpixel((35,41)), image.getpixel((35,41)))

    def test_local_connector_targets_exact_model(self):
        client = Mock()
        client.configure.return_value = client
        client.infer.return_value = {"predictions":[prediction()]}
        sdk=SimpleNamespace(InferenceConfiguration=Mock(),InferenceHTTPClient=Mock(return_value=client))
        with patch.dict(sys.modules, {"inference_sdk":sdk}):
            self.assertEqual(len(run_model(Image.new("RGB",(100,100)))),1)
            self.assertEqual(client.infer.call_args.kwargs["model_id"],MODEL_ID)
            self.assertEqual(sdk.InferenceHTTPClient.call_args.kwargs["api_url"],"http://127.0.0.1:9001")

    def test_no_cloud_without_server_opt_in(self):
        fake = SimpleNamespace(InferenceConfiguration=Mock(),InferenceHTTPClient=Mock())
        with patch.dict(os.environ,{"SAFEAI_ALLOW_CLOUD":"0"}),patch.dict(sys.modules,{"inference_sdk":fake}):
            with self.assertRaises(ValueError):
                run_model(Image.new("RGB",(100,100)),cloud=True,secret="test")
            fake.InferenceHTTPClient.assert_not_called()

    def test_ui_error_and_positive_are_distinct(self):
        data = io.BytesIO()
        Image.new("RGB",(100,100)).save(data,format="PNG")
        for result,ui_call in ((ConnectionError("unavailable"),"error"),([], "info"),
                               ([((35, 41, 65, 59), .73)], "warning")):
            st = MagicMock()
            st.radio.return_value = "Exemple public"
            with patch("safeai.vision.sample_bytes",return_value=data.getvalue()):
                with patch("safeai.vision.run_model",side_effect=result if isinstance(result,Exception) else None,
                           return_value=result):
                    vision_tab(st)
            getattr(st, ui_call).assert_called_once()
            if ui_call == "error":
                st.info.assert_not_called()
                st.warning.assert_not_called()

if __name__ == "__main__":
    unittest.main()
