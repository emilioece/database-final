from difflib import SequenceMatcher


def score_guess(guess: str, accepted_answers: list[str]) -> float:
    if not accepted_answers:
        return 0.0
    normalized_guess = _normalize(guess)
    best = 0.0
    for answer in accepted_answers:
        normalized_answer = _normalize(answer)
        if normalized_guess == normalized_answer:
            return 100.0
        ratio = SequenceMatcher(None, normalized_guess, normalized_answer).ratio()
        best = max(best, round(ratio * 100, 2))
    return best


def _normalize(value: str) -> str:
    return " ".join(value.lower().split())
