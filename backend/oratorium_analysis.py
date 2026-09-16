import re


FILLER_PATTERNS = [
    "um",
    "uh",
    "like",
    "you know",
    "eh",
    "este",
    "emm",
    "mmm",
    "o sea",
    "pues",
    "digamos",
]

CLOSING_PATTERNS = [
    "gracias",
    "para terminar",
    "para cerrar",
    "en resumen",
    "en conclusión",
    "thank you",
    "to conclude",
    "in conclusion",
    "to sum up",
]


def analyze_speech(transcript: str, words: list[dict]) -> dict:
    clean_transcript = transcript.strip()
    if not clean_transcript:
        return _empty_analysis()

    normalized_words = [word for word in words if word.get("word")]
    word_count = len(re.findall(r"[A-Za-zÀ-ÿ']+", clean_transcript))
    duration_seconds = _estimate_duration_seconds(normalized_words, word_count)

    silence = _analyze_silence(normalized_words, duration_seconds, word_count)
    diction = _analyze_diction(clean_transcript, normalized_words, word_count)
    structure = _analyze_structure(clean_transcript)
    overall_score = round((silence["score"] + diction["score"] + structure["score"]) / 3)

    return {
        "overall_score": overall_score,
        "duration_seconds": round(duration_seconds, 2),
        "word_count": word_count,
        "silence": silence,
        "diction": diction,
        "structure": structure,
    }


def format_speech_report(transcript: str, analysis: dict) -> str:
    silence = analysis["silence"]
    diction = analysis["diction"]
    structure = analysis["structure"]

    lines = [
        "Oratorium MVP Report",
        f"Score general: {analysis['overall_score']}/100",
        f"Duración estimada: {analysis['duration_seconds']} s · Palabras: {analysis['word_count']}",
        "",
        f"Silencios ({silence['score']}/100): {silence['summary']}",
        f"- Pausas largas: {silence['long_pause_count']} · Ritmo: {silence['words_per_minute']} ppm",
        f"Dicción ({diction['score']}/100): {diction['summary']}",
        f"- Muletillas: {diction['filler_count']} · Palabras poco claras: {diction['low_confidence_count']}",
        f"Estructura ({structure['score']}/100): {structure['summary']}",
        f"- Apertura: {'sí' if structure['has_opening'] else 'no'} · Cierre: {'sí' if structure['has_closing'] else 'no'}",
        "",
        "Transcripción:",
        transcript,
    ]
    return "\n".join(lines)


def _analyze_silence(words: list[dict], duration_seconds: float, word_count: int) -> dict:
    pauses = []
    for current_word, next_word in zip(words, words[1:]):
        pause = round(max(next_word["start"] - current_word["end"], 0.0), 2)
        if pause > 0:
            pauses.append(pause)

    long_pause_count = sum(1 for pause in pauses if pause >= 1.0)
    words_per_minute = round(word_count / (duration_seconds / 60), 1) if duration_seconds > 0 else 0.0

    score = 100
    score -= min(long_pause_count * 10, 30)
    if words_per_minute and (words_per_minute < 110 or words_per_minute > 180):
        score -= 10
    score = max(score, 35)

    if long_pause_count == 0:
        summary = "Ritmo bastante estable. No se detectaron pausas largas importantes."
    elif long_pause_count <= 2:
        summary = "Hay algunas pausas largas, pero el ritmo general sigue siendo entendible."
    else:
        summary = "Se detectan varias pausas largas. Conviene trabajar fluidez y continuidad."

    return {
        "score": score,
        "summary": summary,
        "long_pause_count": long_pause_count,
        "longest_pause_seconds": round(max(pauses, default=0.0), 2),
        "words_per_minute": words_per_minute,
    }


def _analyze_diction(transcript: str, words: list[dict], word_count: int) -> dict:
    lower_transcript = transcript.lower()
    filler_count = sum(_count_pattern(lower_transcript, pattern) for pattern in FILLER_PATTERNS)
    low_confidence_words = [word["word"] for word in words if word.get("confidence", 1.0) < 0.85]
    repeated_words = _count_repeated_words(transcript)

    filler_penalty = min(filler_count * 6, 24)
    confidence_penalty = min(len(low_confidence_words) * 4, 20)
    repetition_penalty = min(repeated_words * 4, 12)
    score = max(100 - filler_penalty - confidence_penalty - repetition_penalty, 30)

    if filler_count == 0 and not low_confidence_words:
        summary = "La claridad general es buena para una primera versión del análisis."
    elif filler_count <= 2 and len(low_confidence_words) <= 2:
        summary = "Hay pequeñas señales de dicción mejorable, pero el mensaje se entiende bien."
    else:
        summary = "Hay varias señales de dicción mejorable. Vale la pena trabajar claridad y muletillas."

    return {
        "score": score,
        "summary": summary,
        "filler_count": filler_count,
        "low_confidence_count": len(low_confidence_words),
        "low_confidence_examples": low_confidence_words[:5],
        "repeated_words": repeated_words,
        "word_density": round(word_count / max(len(transcript.split()), 1), 2),
    }


def _analyze_structure(transcript: str) -> dict:
    sentences = [sentence.strip() for sentence in re.split(r"[.!?]+", transcript) if sentence.strip()]
    lower_transcript = transcript.lower()

    has_opening = bool(sentences and len(sentences[0].split()) >= 6)
    has_body = len(sentences) >= 2 or len(transcript.split()) >= 25
    has_closing = any(pattern in lower_transcript for pattern in CLOSING_PATTERNS) or len(sentences) >= 3

    score = 30 * int(has_opening) + 40 * int(has_body) + 30 * int(has_closing)
    if score == 100:
        summary = "La intervención ya muestra apertura, desarrollo y cierre básicos."
    elif score >= 70:
        summary = "La estructura base está bastante clara, aunque todavía puede cerrarse mejor."
    else:
        summary = "La estructura todavía se siente incompleta. Hace falta ordenar mejor inicio, desarrollo y cierre."

    return {
        "score": score,
        "summary": summary,
        "has_opening": has_opening,
        "has_body": has_body,
        "has_closing": has_closing,
        "sentence_count": len(sentences),
    }


def _estimate_duration_seconds(words: list[dict], word_count: int) -> float:
    if words:
        start = words[0].get("start", 0.0)
        end = words[-1].get("end", 0.0)
        if end > start:
            return end - start
    return max(word_count / 2.4, 1.0)


def _count_pattern(text: str, pattern: str) -> int:
    return len(re.findall(rf"(?<!\w){re.escape(pattern)}(?!\w)", text))


def _count_repeated_words(transcript: str) -> int:
    tokens = [token.lower() for token in re.findall(r"[A-Za-zÀ-ÿ']+", transcript)]
    return sum(1 for current, nxt in zip(tokens, tokens[1:]) if current == nxt)


def _empty_analysis() -> dict:
    return {
        "overall_score": 0,
        "duration_seconds": 0.0,
        "word_count": 0,
        "silence": {"score": 0, "summary": "Sin contenido para analizar.", "long_pause_count": 0, "longest_pause_seconds": 0.0, "words_per_minute": 0.0},
        "diction": {"score": 0, "summary": "Sin contenido para analizar.", "filler_count": 0, "low_confidence_count": 0, "low_confidence_examples": [], "repeated_words": 0, "word_density": 0.0},
        "structure": {"score": 0, "summary": "Sin contenido para analizar.", "has_opening": False, "has_body": False, "has_closing": False, "sentence_count": 0},
    }