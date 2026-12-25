"""Ask the model for JSON and refuse anything that doesn't match the expected shape."""
import re
from pathlib import Path

from fastapi import HTTPException
from pydantic import BaseModel, ValidationError

from . import retrieval, sarvam_client


def generate(db, user_id, doc, prompt_file: str, schema: type[BaseModel]):
    system = (Path(__file__).parent.parent / "prompts" / prompt_file).read_text()
    context = retrieval.as_context(retrieval.spread(doc.chunks, 8))
    messages = [{"role": "system", "content": system}, {"role": "user", "content": context}]
    for _ in range(2):  # one retry
        text, _calls = sarvam_client.chat(db, user_id, messages, schema=schema, max_tokens=2000)
        try:
            return schema.model_validate_json(re.sub(r"^```(json)?|```$", "", text.strip()).strip())
        except ValidationError:
            continue
    raise HTTPException(502, "The model returned an unusable reply. Please try again.")
