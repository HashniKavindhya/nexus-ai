
from functools import lru_cache

from google import genai
from google.genai import types

from app.config import (
    GEMINI_API_KEY,
    LLM_MODEL
)

from app.schemas import LLMAnswer


@lru_cache(maxsize=1)
def get_llm_client():

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is not configured"
        )

    return genai.Client(
        api_key=GEMINI_API_KEY
    )


def generate_text(prompt, system_prompt=None):

    client = get_llm_client()

    response = client.models.generate_content(
        model=LLM_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=4096
        )
    )

    if not response.text:
        raise RuntimeError(
            "LLM returned an empty response"
        )

    return response.text




def generate_structured(
    prompt,
    system_prompt,
    schema
):

    client = get_llm_client()

    response = client.models.generate_content(
        model=LLM_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
            response_schema=schema,
            max_output_tokens=4096
        )
    )

    if not response.text:

        raise RuntimeError(
            "LLM returned an empty response"
        )

    return schema.model_validate_json(
        response.text
    )


def generate_structured_answer(
    prompt,
    system_prompt
):

    return generate_structured(
        prompt=prompt,
        system_prompt=system_prompt,
        schema=LLMAnswer
    )
