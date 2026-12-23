"""共用基礎設施套件：桂林理工大學南寧分校（空港校區）3D 重建專案。"""

from pathlib import Path

PROJECT_ROOT = Path(r"F:\Blender\GUI")
MODEL_DIR = PROJECT_ROOT / "模型"
SCRIPTS_DIR = MODEL_DIR / "scripts"
COMMON_SCRIPTS_DIR = SCRIPTS_DIR / "common"
BUILDINGS_SCRIPTS_DIR = SCRIPTS_DIR / "buildings"
RENDERS_DIR = MODEL_DIR / "renders"
REFERENCES_DIR = PROJECT_ROOT / "素材" / "references"
ASSETS_DIR = PROJECT_ROOT / "素材" / "assets"
DOCS_DIR = PROJECT_ROOT / "開發文檔"

__all__ = [
    "PROJECT_ROOT",
    "MODEL_DIR",
    "SCRIPTS_DIR",
    "COMMON_SCRIPTS_DIR",
    "BUILDINGS_SCRIPTS_DIR",
    "RENDERS_DIR",
    "REFERENCES_DIR",
    "ASSETS_DIR",
    "DOCS_DIR",
]
