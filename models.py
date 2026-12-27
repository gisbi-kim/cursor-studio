"""Data models, presets, and persistence for Cursor Studio."""
from __future__ import annotations

import copy
import json
import os
import re
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import List, Optional

CONFIG_DIR = Path.home() / ".config" / "cursor-studio"
STYLES_FILE = CONFIG_DIR / "styles.json"

QUICK_SWATCHES = [
    "#FFFFFF",
    "#0F172A",
    "#38BDF8",
    "#A855F7",
    "#F472B6",
    "#4ADE80",
    "#FDE047",
    "#FB7185",
    "#FB923C",
]

SHAPES = [
    ("classic", "클래식 화살표 (Classic)"),
    ("modern", "모던 슬릭 (Modern)"),
    ("rounded", "둥근 큐트 (Rounded)"),
    ("cyber", "사이버 네온 (Cyber)"),
    ("minimal", "미니멀 링 (Minimal)"),
    ("pixel", "레트로 픽셀 (Pixel)"),
    ("star", "스타 스파클 (Star)"),
    ("diamond", "크리스탈 다이아 (Diamond)"),
    ("heart", "러블리 하트 (Heart)"),
    ("sword", "판타지 소드 (Sword)"),
]

MOTIONS = [
    ("none", "없음 (정적)"),
    ("pulse", "숨쉬기 펄스 (Pulse)"),
    ("rainbow", "레인보우 컬러 (Rainbow)"),
    ("orbit", "궤도 스파클 (Orbit)"),
    ("float", "부드러운 부유 (Float)"),
    ("shimmer", "네온 반짝임 (Shimmer)"),
]

MOTION_SPEEDS = [
    ("slow", "느리게"),
    ("normal", "보통"),
    ("fast", "빠르게"),
]

SIZES = [24, 32, 40, 48, 64]

CURSOR_ROLES = [
    ("default", "기본"),
    ("pointer", "손가락"),
    ("text", "텍스트"),
    ("wait", "로딩"),
    ("crosshair", "십자"),
    ("move", "이동"),
]


@dataclass
class CursorStyle:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str = "새 마우스 스타일"
    shape: str = "modern"
    size: int = 32
    fill_color: str = "#FFFFFF"
    use_gradient: bool = False
    gradient_color: str = "#60A5FA"
    outline_color: str = "#111827"
    accent_color: str = "#38BDF8"
    outline_width: float = 1.6
    glow: float = 0.35
    shadow: bool = True
    motion: str = "none"
    motion_speed: str = "normal"

    def slug(self) -> str:
        safe = re.sub(r"[^a-z0-9]+", "-", self.id.lower()).strip("-")
        return f"cursor-studio-{safe or 'custom'}"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "CursorStyle":
        valid = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**valid)

    def clone(self, new_name: Optional[str] = None) -> "CursorStyle":
        d = self.to_dict()
        d["id"] = uuid.uuid4().hex[:8]
        d["name"] = new_name or f"{self.name} (복사본)"
        return CursorStyle.from_dict(d)


def animation_params(style: CursorStyle, role: str) -> tuple[int, int]:
    """Return (frame_count, delay_ms) for a cursor role and style."""
    speed_delay = {
        "slow": 75,
        "normal": 48,
        "fast": 28,
    }.get(style.motion_speed, 48)

    if role in ("wait", "progress"):
        return (16, max(28, speed_delay))

    if style.motion == "none":
        return (1, 50)

    return (18, speed_delay)


def default_presets() -> List[CursorStyle]:
    return [
        CursorStyle(
            id="neon-cyber",
            name="네온 사이버 (Neon Cyber)",
            shape="cyber",
            size=32,
            fill_color="#0F172A",
            use_gradient=True,
            gradient_color="#1E293B",
            outline_color="#22D3EE",
            accent_color="#38BDF8",
            outline_width=2.0,
            glow=0.85,
            shadow=True,
            motion="pulse",
            motion_speed="normal",
        ),
        CursorStyle(
            id="pastel-sakura",
            name="파스텔 사쿠라 (Sakura)",
            shape="rounded",
            size=32,
            fill_color="#FBCFE8",
            use_gradient=True,
            gradient_color="#F472B6",
            outline_color="#FFFFFF",
            accent_color="#EC4899",
            outline_width=2.0,
            glow=0.45,
            shadow=True,
            motion="orbit",
            motion_speed="normal",
        ),
        CursorStyle(
            id="rainbow-prism",
            name="레인보우 프리즘 (Rainbow)",
            shape="modern",
            size=32,
            fill_color="#FF5F6D",
            use_gradient=False,
            gradient_color="#FFC371",
            outline_color="#FFFFFF",
            accent_color="#A855F7",
            outline_width=1.8,
            glow=0.7,
            shadow=True,
            motion="rainbow",
            motion_speed="normal",
        ),
        CursorStyle(
            id="golden-star",
            name="골든 스타 (Golden Star)",
            shape="star",
            size=40,
            fill_color="#FDE047",
            use_gradient=True,
            gradient_color="#F59E0B",
            outline_color="#78350F",
            accent_color="#FEF08A",
            outline_width=1.6,
            glow=0.65,
            shadow=True,
            motion="shimmer",
            motion_speed="normal",
        ),
        CursorStyle(
            id="minimal-obsidian",
            name="미니멀 옵시디언 (Minimal)",
            shape="minimal",
            size=32,
            fill_color="#18181B",
            use_gradient=False,
            gradient_color="#3F3F46",
            outline_color="#FAFAFA",
            accent_color="#10B981",
            outline_width=2.0,
            glow=0.3,
            shadow=True,
            motion="float",
            motion_speed="slow",
        ),
        CursorStyle(
            id="retro-pixel",
            name="레트로 픽셀 (8-Bit)",
            shape="pixel",
            size=32,
            fill_color="#4ADE80",
            use_gradient=False,
            gradient_color="#22C55E",
            outline_color="#052E16",
            accent_color="#86EFAC",
            outline_width=1.5,
            glow=0.25,
            shadow=False,
            motion="none",
            motion_speed="normal",
        ),
        CursorStyle(
            id="emerald-crystal",
            name="에메랄드 크리스탈 (Crystal)",
            shape="diamond",
            size=32,
            fill_color="#34D399",
            use_gradient=True,
            gradient_color="#059669",
            outline_color="#ECFDF5",
            accent_color="#6EE7B7",
            outline_width=1.6,
            glow=0.75,
            shadow=True,
            motion="shimmer",
            motion_speed="normal",
        ),
        CursorStyle(
            id="lovely-heart",
            name="러블리 하트 (Heart)",
            shape="heart",
            size=32,
            fill_color="#FB7185",
            use_gradient=True,
            gradient_color="#E11D48",
            outline_color="#FFF1F2",
            accent_color="#FDA4AF",
            outline_width=1.8,
            glow=0.6,
            shadow=True,
            motion="pulse",
            motion_speed="normal",
        ),
        CursorStyle(
            id="fantasy-sword",
            name="판타지 블레이드 (Sword)",
            shape="sword",
            size=40,
            fill_color="#E2E8F0",
            use_gradient=True,
            gradient_color="#94A3B8",
            outline_color="#1E293B",
            accent_color="#38BDF8",
            outline_width=1.5,
            glow=0.7,
            shadow=True,
            motion="shimmer",
            motion_speed="fast",
        ),
        CursorStyle(
            id="ocean-wave",
            name="오션 웨이브 (Ocean)",
            shape="rounded",
            size=32,
            fill_color="#06B6D4",
            use_gradient=True,
            gradient_color="#2563EB",
            outline_color="#E0F2FE",
            accent_color="#22D3EE",
            outline_width=1.8,
            glow=0.55,
            shadow=True,
            motion="float",
            motion_speed="slow",
        ),
        CursorStyle(
            id="lavender-aurora",
            name="라벤더 오로라 (Aurora)",
            shape="cyber",
            size=32,
            fill_color="#C084FC",
            use_gradient=True,
            gradient_color="#6366F1",
            outline_color="#FAF5FF",
            accent_color="#E879F9",
            outline_width=1.8,
            glow=0.8,
            shadow=True,
            motion="orbit",
            motion_speed="normal",
        ),
    ]


class StyleStore:
    """Manages loading and saving user cursor styles."""

    def __init__(self, path: Path = STYLES_FILE):
        self.path = path
        self.styles: List[CursorStyle] = []
        self.active_id: Optional[str] = None
        self.load()

    def load(self) -> None:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                self.styles = [CursorStyle.from_dict(item) for item in raw.get("styles", [])]
                self.active_id = raw.get("active_id")
            except Exception:
                self.styles = []
        if not self.styles:
            self.styles = default_presets()
            self.save()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "active_id": self.active_id,
            "styles": [s.to_dict() for s in self.styles],
        }
        self.path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get(self, style_id: str) -> Optional[CursorStyle]:
        for s in self.styles:
            if s.id == style_id:
                return s
        return None

    def add(self, style: CursorStyle) -> None:
        self.styles.append(style)
        self.save()

    def remove(self, style_id: str) -> None:
        self.styles = [s for s in self.styles if s.id != style_id]
        if self.active_id == style_id:
            self.active_id = None
        if not self.styles:
            self.styles = [CursorStyle(name="기본 커스텀")]
        self.save()
