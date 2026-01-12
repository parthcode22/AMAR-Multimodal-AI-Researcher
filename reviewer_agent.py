import os
from typing import Dict, Any
from openai import OpenAI
from dotenv import load_dotenv
import json
import re

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL")
)

REVIEWER_SYSTEM_PROMPT = """
You are a reviewer. Score the review on 6 criteria (1-5 scale).
Keep justifications VERY SHORT (maximum 5 words each).

Return ONLY this JSON format with NO markdown or code blocks:
{
  "scores": {
    "Clarity": {"score": 4, "justification": "Clear and well-structured"},
    "Rigor": {"score": 3, "justification": "Needs more depth"},
    "Novelty": {"score": 3, "justification": "Some original insights"},
    "Coherence": {"score": 4, "justification": "Flows logically throughout"},
    "Evidence_Use": {"score": 4, "justification": "Good citation usage"},
    "Citation_Correctness": {"score": 5, "justification": "Accurate and proper"}
  },
  "decision": "Minor Revision",
  "comments": "Brief one-sentence summary"
}

Keep ALL justifications under 5 words. Return ONLY valid JSON.
"""


def clean_json_response(content: str) -> str:
    """Remove markdown code fences from response."""
    content = re.sub(r'^```(?:json)?\s*', '', content.strip(), flags=re.MULTILINE)
    content = re.sub(r'\s*```$', '', content.strip(), flags=re.MULTILINE)
    return content.strip()


def create_fallback() -> Dict[str, Any]:
    """Safe fallback when parsing fails."""
    return {
        "scores": {
            "Clarity": {"score": 3, "justification": "Evaluation incomplete"},
            "Rigor": {"score": 3, "justification": "Evaluation incomplete"},
            "Novelty": {"score": 3, "justification": "Evaluation incomplete"},
            "Coherence": {"score": 3, "justification": "Evaluation incomplete"},
            "Evidence_Use": {"score": 3, "justification": "Evaluation incomplete"},
            "Citation_Correctness": {"score": 3, "justification": "Evaluation incomplete"}
        },
        "decision": "Major Revision",
        "comments": "Review requires further evaluation due to technical error."
    }


def repair_json(content: str) -> str:
    """Repair truncated JSON by closing open structures."""
    # Find last complete quoted string
    matches = list(re.finditer(r'"[^"]*"', content))
    if not matches:
        raise ValueError("No valid JSON found")

    last_quote_pos = matches[-1].end()
    truncated = content[:last_quote_pos]

    # Count and close open braces/brackets
    open_braces = truncated.count('{') - truncated.count('}')
    open_brackets = truncated.count('[') - truncated.count(']')

    result = truncated
    result += ']' * open_brackets
    result += '}' * open_braces

    return result


def review_literature(
        review_text: str,
        critic_report: Dict[str, Any],
        model: str = None,
) -> Dict[str, Any]:
    """
    Review literature with guaranteed valid JSON output.
    Uses short responses to prevent truncation.
    """
    if model is None:
        model = os.getenv("OPENAI_MODEL", "llama-3.3-70b-versatile")

    # Truncate inputs
    truncated_review = review_text[:1500] + "..." if len(review_text) > 1500 else review_text

    limited_critic = {
        "issues": critic_report.get("issues", [])[:2],
        "suggestions": critic_report.get("improvement_suggestions", [])[:2]
    }

    user_prompt = f"""
Review excerpt:
{truncated_review[:800]}

Critic notes:
{json.dumps(limited_critic, indent=2)[:400]}

Evaluate and return JSON with SHORT justifications (max 5 words each).
"""

    try:
        resp = client.chat.completions.create(
            model=model,
            temperature=0.1,
            max_tokens=800,
            messages=[
                {"role": "system", "content": REVIEWER_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ]
        )

        content = resp.choices[0].message.content.strip()
        finish_reason = resp.choices[0].finish_reason

        # Clean markdown
        content = clean_json_response(content)

        if finish_reason == "length":
            print("⚠️ Response truncated, repairing...")

        # Try to parse
        try:
            result = json.loads(content)
        except json.JSONDecodeError as e:
            print(f"⚠️ Parse error: {e}")
            print(f"Raw: {content[:200]}...")

            # Try repair
            try:
                content = repair_json(content)
                result = json.loads(content)
                print("✅ JSON repaired successfully")
            except Exception as repair_error:
                print(f"❌ Repair failed: {repair_error}")
                return create_fallback()

        # Validate structure
        required_keys = ["scores", "decision", "comments"]
        if not all(key in result for key in required_keys):
            print("⚠️ Missing keys, using fallback")
            return create_fallback()

        required_scores = ["Clarity", "Rigor", "Novelty", "Coherence",
                           "Evidence_Use", "Citation_Correctness"]
        if not all(score in result["scores"] for score in required_scores):
            print("⚠️ Missing scores, using fallback")
            return create_fallback()

        print("✅ Review completed successfully")
        return result

    except Exception as e:
        print(f"❌ Reviewer error: {e}")
        return create_fallback()