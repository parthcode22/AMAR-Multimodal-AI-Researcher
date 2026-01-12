# writer_agent.py
import json
import os
from typing import Dict, Any, List

from dotenv import load_dotenv
from openai import OpenAI

from models import WriterInput, WriterOutput, SubQuestion, EvidenceItem

import re
import json


def extract_json_string(raw: str) -> str:
    """
    Extracts the FIRST valid JSON object from the model output.
    Handles:
    - ```json ... ```
    - ``` ... ```
    - leading/trailing text
    - stray characters
    - control characters
    """

    text = raw.strip()

    # Remove code fences like ```json ... ```
    text = re.sub(r"```json", "", text, flags=re.IGNORECASE)
    text = re.sub(r"```", "", text)

    # Remove control characters that break JSON
    text = "".join(ch for ch in text if ord(ch) >= 32)

    # Extract JSON object using regex
    json_match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not json_match:
        raise ValueError("No JSON object found in: " + raw[:200])

    cleaned = json_match.group(0)

    return cleaned


# Load environment variables from .env in current directory
load_dotenv()

# Initialize client with proper error handling
try:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not found in .env file")

    base_url = os.getenv("OPENAI_BASE_URL")

    if base_url:
        client = OpenAI(api_key=api_key, base_url=base_url)
    else:
        client = OpenAI(api_key=api_key)

except Exception as e:
    print(f"⚠️  Warning: Could not initialize OpenAI client: {e}")
    client = None

MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")


def format_sub_questions(sub_questions: List[SubQuestion]) -> str:
    lines = []
    for sq in sub_questions:
        line = f"- {sq.id}: {sq.question}"
        if sq.priority is not None:
            line += f" (priority={sq.priority})"
        lines.append(line)
    return "\n".join(lines)


def format_evidence(evidence: List[EvidenceItem], max_evidence_per_question: int = 5) -> str:
    """
    Format evidence with limits to avoid token overflow.
    Only keeps top N evidence items per sub-question based on score.
    """
    # Group evidence by sub_question_id
    by_sq: Dict[str, List[EvidenceItem]] = {}
    for ev in evidence:
        by_sq.setdefault(ev.sub_question_id, []).append(ev)

    lines: List[str] = []
    total_evidence_count = 0

    for sq_id, evs in by_sq.items():
        # Sort by score (highest first) and limit to top N
        sorted_evs = sorted(evs, key=lambda x: x.score if x.score else 0, reverse=True)
        limited_evs = sorted_evs[:max_evidence_per_question]

        lines.append(f"\nSub-question {sq_id}:")
        for i, ev in enumerate(limited_evs, start=1):
            # Truncate very long text to save tokens
            truncated_text = ev.text[:500] + "..." if len(ev.text) > 500 else ev.text
            score_str = f"(score={ev.score:.3f})" if ev.score is not None else ""
            line = f"{i}. {truncated_text} {ev.provenance} {score_str}".strip()
            lines.append(line)
            total_evidence_count += 1

    print(f"📊 Sending {total_evidence_count} evidence snippets to Writer Agent (reduced from {len(evidence)})")
    return "\n".join(lines)


def build_writer_prompt(input_data: WriterInput) -> str:
    formatted_sqs = format_sub_questions(input_data.sub_questions)
    # FIXED: Limit evidence to top 5 per question to avoid token overflow
    formatted_evidence = format_evidence(input_data.evidence, max_evidence_per_question=5)

    prompt = f"""
You are the Writer Agent in an autonomous multi-agent research system (AMAR).
Your goal is to write a rigorous, well-structured literature review using ONLY
the evidence snippets provided.

TOPIC:
{input_data.topic}

SUB-QUESTIONS:
{formatted_sqs}

EVIDENCE SNIPPETS:
Each snippet has "sub_question_id" and a provenance tag showing source file and page.
Use these tags as citations, for example: [paper1.pdf:p4:c3].

{formatted_evidence}

REQUIREMENTS:
1. Use ONLY the information from the evidence snippets.
   - Do NOT invent papers, authors, or results.
   - Do NOT fabricate new citations or provenance tags.
2. Whenever you make a factual claim, cite at least one relevant snippet using its provenance tag.
3. Organize the review into the following sections:
   - Introduction
   - Key Findings
   - Comparisons Across Approaches
   - Gaps and Open Questions
   - Conclusion
4. In "Key Findings", try to mention which sub-question you are addressing.
5. Maintain an academic but readable style.
6. If there is little or no evidence for a sub-question, explicitly mention that.

OUTPUT FORMAT (VERY IMPORTANT):
Return your answer in valid JSON, with no extra text, using exactly this structure:

{{
  "review_text": "<full review with all sections in markdown>",
  "sections": {{
    "introduction": "<introduction text>",
    "key_findings": "<key findings text>",
    "comparisons": "<comparisons text>",
    "gaps_and_open_questions": "<gaps and open questions text>",
    "conclusion": "<conclusion text>"
  }}
}}
"""
    return prompt.strip()


def validate_writer_output(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Hook for validating / post-processing the Writer Agent JSON.
    For now, it's minimal, but later you can add:
    - check all required sections
    - check no unknown keys
    - maybe check citations format like [file.pdf:pX:cY]
    """
    # Ensure sections field exists
    sections = parsed.get("sections", {}) or {}

    default_sections = {
        "introduction": "",
        "key_findings": "",
        "comparisons": "",
        "gaps_and_open_questions": "",
        "conclusion": "",
    }

    for key, default_val in default_sections.items():
        sections.setdefault(key, default_val)

    parsed["sections"] = sections
    return parsed


def run_writer_agent(input_data: WriterInput) -> WriterOutput:
    """
    Run the Writer Agent with token limit protection
    """
    print(f"📝 Writer Agent: Processing {len(input_data.evidence)} evidence items")

    prompt = build_writer_prompt(input_data)

    # Calculate approximate token count (rough estimate: 1 token ≈ 4 chars)
    estimated_tokens = len(prompt) // 4
    print(f"📊 Estimated prompt tokens: {estimated_tokens}")

    # If still too large, reduce further
    if estimated_tokens > 10000:
        print("⚠️  Prompt still too large, reducing evidence further...")
        formatted_evidence = format_evidence(input_data.evidence, max_evidence_per_question=3)
        prompt = prompt.replace(
            format_evidence(input_data.evidence, max_evidence_per_question=5),
            formatted_evidence
        )
        print(f"📊 New estimated tokens: {len(prompt) // 4}")

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2000,  # Limit response tokens
        )

        raw_content = response.choices[0].message.content

        # --- Clean output (remove ```json fences) ---
        cleaned = extract_json_string(raw_content)

        # --- Parse JSON ---
        try:
            parsed: Dict[str, Any] = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Writer Agent returned invalid JSON: {e}\nRaw: {raw_content}"
            )

        # --- Validate / normalize output ---
        parsed = validate_writer_output(parsed)

        # --- Return final output ---
        return WriterOutput(**parsed)

    except Exception as e:
        print(f"❌ Writer Agent error: {e}")
        # Return a fallback response
        return WriterOutput(
            review_text=f"Error generating review: {str(e)}. Please try again with fewer papers or a more specific query.",
            sections={
                "introduction": "Error occurred during review generation.",
                "key_findings": "",
                "comparisons": "",
                "gaps_and_open_questions": "",
                "conclusion": ""
            }
        )