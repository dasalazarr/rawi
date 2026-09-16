import unittest

from oratorium_analysis import analyze_speech, format_speech_report


class OratoriumAnalysisTests(unittest.TestCase):
    def test_analyze_speech_detects_pauses_fillers_and_structure(self):
        transcript = (
            "Este, hoy quiero presentar el plan del producto. "
            "Primero voy a explicar el problema. "
            "Para terminar, gracias."
        )
        words = [
            {"word": "Este", "start": 0.0, "end": 0.4, "confidence": 0.82},
            {"word": "hoy", "start": 1.7, "end": 1.9, "confidence": 0.98},
            {"word": "quiero", "start": 1.95, "end": 2.2, "confidence": 0.97},
            {"word": "presentar", "start": 2.25, "end": 2.7, "confidence": 0.96},
            {"word": "el", "start": 2.75, "end": 2.85, "confidence": 0.97},
            {"word": "plan", "start": 2.9, "end": 3.1, "confidence": 0.8},
            {"word": "del", "start": 3.15, "end": 3.25, "confidence": 0.98},
            {"word": "producto", "start": 3.3, "end": 3.6, "confidence": 0.98},
            {"word": "Primero", "start": 4.9, "end": 5.2, "confidence": 0.97},
            {"word": "voy", "start": 5.25, "end": 5.4, "confidence": 0.98},
            {"word": "a", "start": 5.45, "end": 5.5, "confidence": 0.99},
            {"word": "explicar", "start": 5.55, "end": 5.9, "confidence": 0.97},
            {"word": "el", "start": 5.95, "end": 6.05, "confidence": 0.99},
            {"word": "problema", "start": 6.1, "end": 6.5, "confidence": 0.98},
            {"word": "Para", "start": 7.9, "end": 8.1, "confidence": 0.99},
            {"word": "terminar", "start": 8.15, "end": 8.5, "confidence": 0.99},
            {"word": "gracias", "start": 8.55, "end": 8.9, "confidence": 0.99},
        ]

        analysis = analyze_speech(transcript, words)

        self.assertEqual(analysis["silence"]["long_pause_count"], 3)
        self.assertGreaterEqual(analysis["diction"]["filler_count"], 1)
        self.assertGreaterEqual(analysis["diction"]["low_confidence_count"], 2)
        self.assertTrue(analysis["structure"]["has_opening"])
        self.assertTrue(analysis["structure"]["has_closing"])
        self.assertGreater(analysis["overall_score"], 0)

    def test_format_speech_report_contains_main_sections(self):
        transcript = "Hola. Hoy presento una idea. Para terminar, gracias."
        analysis = analyze_speech(transcript, [])

        report = format_speech_report(transcript, analysis)

        self.assertIn("Oratorium MVP Report", report)
        self.assertIn("Silencios", report)
        self.assertIn("Dicción", report)
        self.assertIn("Estructura", report)
        self.assertIn("Transcripción:", report)


if __name__ == "__main__":
    unittest.main()