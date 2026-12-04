
import logging

from functools import lru_cache
from contextvars import ContextVar

from google import genai
from google.genai import types, errors

from app.config import (
    GEMINI_API_KEY,
    LLM_MODEL,
    LLM_FALLBACK_MODELS,
    LLM_MAX_OUTPUT_TOKENS,
    LLM_FALLBACK_ENABLED
)

from app.schemas import LLMAnswer


logger = logging.getLogger(__name__)


used_models = ContextVar(
    "used_models",
    default=()
)


def reset_used_models():

    used_models.set(())


def get_used_models():

    return list(used_models.get())


@lru_cache(maxsize=1)
def get_llm_client():

    if not GEMINI_API_KEY:

        raise RuntimeError(
            "GEMINI_API_KEY is not configured"
        )

    return genai.Client(
        api_key=GEMINI_API_KEY,

        http_options=types.HttpOptions(
            timeout=60000,

            retry_options=types.HttpRetryOptions(
                attempts=1
            )
        )
    )


def get_candidate_models():

    models = [LLM_MODEL]

    if LLM_FALLBACK_ENABLED:

        models.extend(
            LLM_FALLBACK_MODELS
        )

    # Remove duplicate model names

    return list(dict.fromkeys(models))


def generate_with_fallback(
    prompt,
    config
):

    client = get_llm_client()

    last_error = None

    for model in get_candidate_models():

        try:

            logger.info(
                "Requesting model: %s",
                model
            )

            response = (
                client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=config
                )
            )

            if not response.text:

                raise RuntimeError(
                    "LLM returned an empty response"
                )

            used_models.set(
                (*used_models.get(), model)
            )

            logger.info(
                "Generation successful: %s",
                model
            )

            return response.text

        except errors.APIError as error:

            last_error = error

            logger.warning(
                "Model %s failed: %s - %s",
                model,
                error.code,
                error.message
            )

            # Only fall back for quota or
            # temporary provider errors

            if error.code not in (
                429, 500, 502, 503, 504
            ):

                raise

            logger.warning(
                "Trying next eligible model"
            )

    if last_error is not None:

        raise last_error

    raise RuntimeError(
        "No language model available"
    )


def generate_text(
    prompt,
    system_prompt=None
):

    config = types.GenerateContentConfig(

        system_instruction=system_prompt,

        max_output_tokens=(
            LLM_MAX_OUTPUT_TOKENS
        )
    )

    return generate_with_fallback(
        prompt,
        config
    )


def generate_structured(
    prompt,
    system_prompt,
    schema
):

    config = types.GenerateContentConfig(

        system_instruction=system_prompt,

        response_mime_type="application/json",

        response_schema=schema,

        max_output_tokens=(
            LLM_MAX_OUTPUT_TOKENS
        )
    )

    text = generate_with_fallback(
        prompt,
        config
    )

    return schema.model_validate_json(
        text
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
