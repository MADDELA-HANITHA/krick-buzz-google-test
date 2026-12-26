import random
from typing import Optional

import httpx
from app.core.config import get_settings

settings = get_settings()

FOUR_LINES = [
    "Crisp drive through the covers from {batter}, racing away to the boundary!",
    "Short and wide from {bowler}, {batter} punches it through point for FOUR!",
    "{batter} leans into it and threads the gap at mid-off. Stunning FOUR!",
    "Textbook timing by {batter}! Straight back past {bowler} for four runs.",
]

SIX_LINES = [
    "BOOM! {batter} launches {bowler} deep into the stands for a massive SIX!",
    "Clean strike by {batter}! Right out of the middle, over long-on for SIX!",
    "{batter} dances down the track and dispatches {bowler} miles over mid-wicket!",
    "Maximum! {batter} flicks it effortlessly off the pads — six runs!",
]

WICKET_LINES = [
    "WICKET! {bowler} strikes! {batter} is dismissed ({wicket_type}). Big breakthrough!",
    "OUT! What a delivery from {bowler}! {batter} departs ({wicket_type}).",
    "Huge moment! {bowler} gets the edge and {batter} has to walk back ({wicket_type}).",
]

DOT_LINES = [
    "Good length from {bowler}, {batter} defends solidly. Dot ball.",
    "Tight line by {bowler}, beats the outside edge! No run.",
    "Played straight to mid-off by {batter}. Pressure building.",
    "Watchful leave outside off from {batter}. Dot ball.",
]

SINGLE_LINES = [
    "Tucked neatly into the leg side by {batter} for a quick single.",
    "Driven down to long-on by {batter}, easy single taken.",
    "Soft hands from {batter}, rotates strike with a single.",
]

DOUBLE_LINES = [
    "Placed nicely in the gap by {batter}, they push hard and take two!",
    "Good running between the wickets by {batter}, two more to the total.",
]

TRIPLE_LINES = [
    "Superb placement into the deep by {batter}, brilliant running for three!",
]


class AICommentaryService:
    """Generates one-line cricket commentary using Gemini/Groq if configured,
    with a fast deterministic fallback that never invents events.
    """

    @staticmethod
    def deterministic_commentary(
        batter: str,
        bowler: str,
        runs: int,
        extras: int,
        extra_type: Optional[str],
        wicket: bool,
        wicket_type: Optional[str],
    ) -> str:
        if wicket:
            return random.choice(WICKET_LINES).format(
                batter=batter, bowler=bowler, wicket_type=wicket_type or "out"
            )
        if extra_type == "wide":
            return f"Wide ball from {bowler}, straying down leg. {extras} extra run added."
        if extra_type == "noball":
            if runs > 0:
                return f"No-ball from {bowler}! {batter} punishes it for {runs} plus the extra!"
            return f"No-ball called against {bowler}! Free hit energy in the stadium."
        if extra_type == "bye":
            return f"Missed by the batter and keeper, {extras} bye(s) sneaked through."
        if extra_type == "legbye":
            return f"Off the pads of {batter}, they scamper {extras} leg-bye(s)."
        if runs == 6:
            return random.choice(SIX_LINES).format(batter=batter, bowler=bowler)
        if runs == 4:
            return random.choice(FOUR_LINES).format(batter=batter, bowler=bowler)
        if runs == 3:
            return random.choice(TRIPLE_LINES).format(batter=batter, bowler=bowler)
        if runs == 2:
            return random.choice(DOUBLE_LINES).format(batter=batter, bowler=bowler)
        if runs == 1:
            return random.choice(SINGLE_LINES).format(batter=batter, bowler=bowler)
        return random.choice(DOT_LINES).format(batter=batter, bowler=bowler)

    @classmethod
    async def generate_commentary_async(
        cls,
        batter: str,
        bowler: str,
        runs: int,
        extras: int,
        extra_type: Optional[str],
        wicket: bool,
        wicket_type: Optional[str],
    ) -> str:
        fallback = cls.deterministic_commentary(
            batter, bowler, runs, extras, extra_type, wicket, wicket_type
        )
        if not settings.GEMINI_API_KEY and not settings.GROQ_API_KEY:
            return fallback

        prompt = (
            f"Write ONE exciting, realistic cricket commentary sentence (max 20 words) "
            f"for this exact delivery. Do not invent any extra events.\n"
            f"Batter: {batter}, Bowler: {bowler}, Runs: {runs}, Extras: {extras} ({extra_type}), "
            f"Wicket: {wicket} ({wicket_type})."
        )
        try:
            async with httpx.AsyncClient(timeout=3.5) as client:
                if settings.GROQ_API_KEY:
                    res = await client.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
                        json={
                            "model": "llama-3.1-8b-instant",
                            "messages": [{"role": "user", "content": prompt}],
                            "max_tokens": 50,
                        },
                    )
                    if res.status_code == 200:
                        text = res.json()["choices"][0]["message"]["content"].strip()
                        if text:
                            return text
        except Exception:
            pass
        return fallback
