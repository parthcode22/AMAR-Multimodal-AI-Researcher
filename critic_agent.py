import os
import json
from typing import Dict, Any, List
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


def run_critic_agent(review_text: str, evidence_snippets: List[str]) -> Dict[str, Any]:
    """
    Runs the Critic Agent to self-check the literature review text based on the evidence.
    FIXED: Limits evidence to top 10 snippets and truncates review to avoid token overflow.

    Args:
        review_text: The full text of the literature review report.
        evidence_snippets: A list of the raw text snippets used to support the review.

    Returns:
        A dictionary containing the critic's analysis (issues and suggestions).
    """
    try:
        # Initialize OpenAI client with Groq configuration
        client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL")
        )
    except Exception as e:
        # Handle case where client initialization fails (e.g., missing API key)
        print(f"Error initializing OpenAI client: {e}")
        return {
            "issues": ["Critic Agent failed to initialize LLM."],
            "improvement_suggestions": ["Check API key and network connection."]
        }

    # FIXED: Limit evidence to top 10 snippets and truncate each to 300 chars
    limited_evidence = evidence_snippets[:10]
    truncated_evidence = [s[:300] + "..." if len(s) > 300 else s for s in limited_evidence]

    # Format evidence for the prompt
    formatted_evidence = "\n---\n".join([f"Snippet {i + 1}: {s}" for i, s in enumerate(truncated_evidence)])

    # FIXED: Truncate review text if too long (keep first 3000 chars)
    truncated_review = review_text[:3000] + "..." if len(review_text) > 3000 else review_text

    # Calculate token estimate
    prompt_length = len(truncated_review) + len(formatted_evidence)
    estimated_tokens = prompt_length // 4
    print(f"📊 Critic Agent: Estimated tokens: {estimated_tokens}")

    system_prompt = (
        "You are an expert Critic Agent. Analyze the review using the evidence snippets. "
        "Identify unsupported claims and provide improvement suggestions."
    )

    user_prompt = f"""
REVIEW TEXT:
{truncated_review}

EVIDENCE SNIPPETS:
{formatted_evidence}

Critique the review and respond with ONLY valid JSON:
{{
  "issues": ["issue 1", "issue 2"],
  "improvement_suggestions": ["suggestion 1", "suggestion 2"]
}}
"""

    try:
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL"),
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,
            max_tokens=800  # Reduced from 1000
        )

        content = response.choices[0].message.content.strip()

        # Try to extract JSON if wrapped in markdown code blocks
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
            content = content.strip()

        critic_output = json.loads(content)

        return {
            "issues": critic_output.get("issues", ["No major issues found."]),
            "improvement_suggestions": critic_output.get("improvement_suggestions",
                                                         ["The review is well-grounded and structured."])
        }

    except json.JSONDecodeError as e:
        print(f"❌ JSON parsing error: {e}")
        print(f"Raw response: {content[:500]}")
        return {
            "issues": ["Failed to parse critic response"],
            "improvement_suggestions": ["The LLM returned invalid JSON format"]
        }
    except Exception as e:
        print(f"❌ Error running Critic Agent LLM: {e}")
        return {
            "issues": [f"LLM execution failed: {str(e)}"],
            "improvement_suggestions": ["Review the prompt and input data for formatting errors."]
        }


if __name__ == "__main__":
    # Example usage (mock data matching the main.py logic for testing)
    mock_review = (
        "Recent work converges on hybrid pipelines that combine dense retrieval with large "
        "language models to automate literature screening, evidence extraction, and synthesis. "
        "Multi-agent architectures distribute tasks into specialized roles (search, critic, "
        "synthesiser), which consistently outperform single-agent baselines [2]. "
        "However, systems rely on small benchmarks [3] and have great bias control."
    )
    mock_evidence = [
        "Multi-agent architectures distribute tasks into specialised roles (search, critic, synthesiser), which consistently outperform single-agent baselines on coverage and stability [2].",
        "Most systems still rely on narrow benchmarks and small domains, leaving questions about generalisation, bias control, and reproducibility in open-ended research workflows [3]."
    ]

    critic_result = run_critic_agent(mock_review, mock_evidence)

    print("\n--- Critic's Report ---")
    print("Issues:", critic_result["issues"])
    print("Suggestions:", critic_result["improvement_suggestions"])