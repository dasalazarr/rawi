import asyncio
import os
from typing import Any

import aiofiles
from fastapi import UploadFile


async def save_upload_file(file: UploadFile, upload_dir: str = "uploads") -> str:
    os.makedirs(upload_dir, exist_ok=True)
    file_location = os.path.join(upload_dir, file.filename)

    contents = await file.read()
    async with aiofiles.open(file_location, "wb") as file_object:
        await file_object.write(contents)

    return file_location


def _transcribe_sync(file_location: str) -> dict:
    """Synchronous Deepgram transcription — run via asyncio.to_thread()."""
    deepgram_api_key = os.getenv("DEEPGRAM_API_KEY")
    if not deepgram_api_key:
        raise ValueError("DEEPGRAM_API_KEY not found in environment variables")

    from deepgram import DeepgramClient, FileSource, PrerecordedOptions

    deepgram = DeepgramClient(deepgram_api_key)
    with open(file_location, "rb") as audio_file:
        audio_data = audio_file.read()

    payload: FileSource = {"buffer": audio_data}
    options = PrerecordedOptions(
        model="nova-2",
        smart_format=True,
        punctuate=True,
        detect_language=True,
    )

    response = deepgram.listen.prerecorded.v("1").transcribe_file(payload, options)
    alternative = _get_primary_alternative(response)

    return {
        "transcription": getattr(alternative, "transcript", "") or "",
        "words": [_serialize_word(word) for word in getattr(alternative, "words", [])],
    }


async def transcribe_audio_file(file_location: str) -> dict:
    """Async wrapper: offloads the blocking Deepgram HTTP call to a thread pool."""
    return await asyncio.to_thread(_transcribe_sync, file_location)


def _get_primary_alternative(response: Any) -> Any:
    channels = getattr(getattr(response, "results", None), "channels", None) or []
    if not channels:
        return None

    alternatives = getattr(channels[0], "alternatives", None) or []
    if not alternatives:
        return None

    return alternatives[0]


def _serialize_word(word: Any) -> dict:
    if word is None:
        return {"word": "", "start": 0.0, "end": 0.0, "confidence": 0.0}

    return {
        "word": getattr(word, "word", "") or "",
        "start": float(getattr(word, "start", 0.0) or 0.0),
        "end": float(getattr(word, "end", 0.0) or 0.0),
        "confidence": float(getattr(word, "confidence", 0.0) or 0.0),
    }