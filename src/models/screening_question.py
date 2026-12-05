import sqlite3

MAX_QUESTIONS = 5
PROMPT_LIMIT = 300


def clean_prompts(prompts: list[str]) -> tuple[list[str], str | None]:
    cleaned = [prompt.strip() for prompt in prompts if prompt and prompt.strip()]
    if len(cleaned) > MAX_QUESTIONS:
        return cleaned, f"Add up to {MAX_QUESTIONS} screening questions."
    if any(len(prompt) > PROMPT_LIMIT for prompt in cleaned):
        return cleaned, f"Keep each question to {PROMPT_LIMIT} characters or fewer."
    return cleaned, None


def save_questions(connection: sqlite3.Connection, listing_id: int, prompts: list[str]) -> None:
    connection.executemany(
        "INSERT INTO questions (listing_id, position, prompt) VALUES (?, ?, ?)",
        [(listing_id, position, prompt) for position, prompt in enumerate(prompts)],
    )