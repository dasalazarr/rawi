import os
import unittest

from agent.graph import agent_app


@unittest.skipUnless(
    os.getenv("DEEPSEEK_API_KEY"),
    "requires DEEPSEEK_API_KEY (calls the real LLM, see backend/agent/prompts.py)",
)
class ComplexityTieringRegressionTests(unittest.TestCase):
    """Locks in the fix for the "always CO-STAR" bug: the Architect must size its
    scaffolding to the Analyst's Complexity Tier instead of maximizing it by default.
    """

    def test_tier1_direct_question_stays_short(self):
        result = agent_app.invoke(
            {"transcript": "Explicame que significa la entidad para aristoteles"}
        )
        prompt = result["improved_prompt"]

        self.assertNotIn("## CONTEXTO", prompt)
        self.assertNotIn("## OBJETIVO", prompt)
        self.assertLess(len(prompt), 800)  # the pre-fix mega-prompt was 4000+ chars

    def test_tier3_complex_request_keeps_full_structure(self):
        result = agent_app.invoke(
            {
                "transcript": (
                    "Necesito que analices mi código Python buscando bugs de "
                    "seguridad y me des ejemplos de cómo arreglarlos"
                )
            }
        )
        prompt = result["improved_prompt"]

        self.assertGreater(len(prompt), 1500)
        self.assertTrue("CWE" in prompt or "OWASP" in prompt)


if __name__ == "__main__":
    unittest.main()
