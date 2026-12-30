from functools import lru_cache
from html import escape
from pathlib import Path
from typing import Literal

SkillName = Literal["planning", "writing", "editing", "launches"]

FOLDER = Path(__file__).parent
END = "</material>"


@lru_cache
def read_prompt(name: str) -> str:
    return (FOLDER / "prompts" / f"{name}.md").read_text().strip()


@lru_cache
def read_skill(name: SkillName) -> str:
    return (FOLDER / "skills" / f"{name}.md").read_text().strip()


@lru_cache
def list_skills() -> str:
    lines: list[str] = []
    for path in sorted((FOLDER / "skills").glob("*.md")):
        _, when, *_ = path.read_text().split("\n\n")
        lines.append(f"- {path.stem}: {when.strip()}")
    return "\n".join(lines)


def mark_material(source: str, text: str) -> str:
    inside = text.replace(END, escape(END))
    return f'<material from="{escape(source)}">\n{inside}\n{END}'
