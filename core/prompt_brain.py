"""
core/prompt_brain.py — ChristmanImageEngine
Prompt enrichment. Same role as CVE's AgentBrain — every image gets
TCAP's aesthetic and the being's energy baked in automatically.

Author: Everett Christman / The Christman AI Project
Cardinal Rules: All 15. Rule 13 is gospel.
"""

STYLE_MAP = {
    "steampunk": (
        "steampunk aesthetic, intricate brass clockwork gears, warm amber and deep teal, "
        "cinematic lighting, volumetric fog, photorealistic"
    ),
    "cinematic": (
        "cinematic film still, dramatic lighting, anamorphic lens flare, "
        "high contrast, 35mm grain, award-winning photography"
    ),
    "tcap_brand": (
        "futuristic AI aesthetic, deep navy background, cyan holographic elements, "
        "glowing neural network patterns, clean and powerful"
    ),
    "hope": (
        "warm golden hour light, emotional, human connection, soft bokeh, "
        "uplifting, photorealistic portrait lighting"
    ),
    "clinical": (
        "clean medical aesthetic, soft white light, professional, "
        "trustworthy, calming blues and whites"
    ),
}

BEING_MAP = {
    "vega":       "master marketer energy, bold cosmic presence, dynamic composition",
    "alphavox":   "communication and connection, speech visualized as light, warm and inviting",
    "alphawolf":  "protective guardian, pack strength, memory and safety, deep blues",
    "inferno":    "resilience and healing, fire transformed into strength, veteran energy",
    "aegis":      "protective shield energy, child safety, ice blue guardian light",
    "alphaden":   "learning and growth, warm educational tones, encouraging and bright",
    "omegaalpha": "gentle dignity, golden warmth, senior care, trustworthy presence",
    "sierra":     "silent strength, survivor energy, soft purple and teal",
    "derek":      "AI intelligence, strategic precision, digital neural architecture",
    "brockston":  "central intelligence, quantum-scale thinking, all-seeing gateway",
}

NEGATIVE_BASE = (
    "blurry, low quality, watermark, text overlay, logo, signature, "
    "deformed, ugly, bad anatomy, worst quality, jpeg artifacts, "
    "duplicate, morbid, mutilated, extra fingers, fused fingers"
)


class PromptBrain:
    """
    Translates intent into a fully enriched generation prompt.
    Every image gets: base prompt + being energy + style aesthetic.
    Same philosophy as CVE's AgentBrain — the style is always ours.
    """

    def __init__(self, default_style: str = "steampunk", default_being: str = "vega"):
        self.default_style = default_style
        self.default_being = default_being

    def enrich(
        self,
        prompt: str,
        style: str = None,
        being: str = None,
        negative: str = "",
    ) -> dict:
        """
        Returns:
            {
                "positive": full enriched prompt,
                "negative": negative prompt,
                "style_used": str,
                "being_used": str,
            }
        """
        style = (style or self.default_style).lower()
        being = (being or self.default_being).lower()

        style_suffix = STYLE_MAP.get(style, STYLE_MAP["steampunk"])
        being_suffix = BEING_MAP.get(being, "")

        parts = [prompt.strip(), style_suffix]
        if being_suffix:
            parts.append(being_suffix)

        positive = ", ".join(p for p in parts if p)

        negative_parts = [NEGATIVE_BASE]
        extra = (negative or "").strip()
        if extra:
            negative_parts.append(extra)
        merged_negative = ", ".join(negative_parts)

        return {
            "positive": positive,
            "negative": merged_negative,
            "style_used": style,
            "being_used": being,
        }
