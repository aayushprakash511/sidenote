"""Original Obsidian Edition colour system."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Theme:
    name: str
    top: str
    bottom: str
    text: str
    muted: str
    accent: str
    light: bool = False

THEMES = {
    "obsidian": Theme("Obsidian Black", "#303238", "#131519", "#F2F3F5", "#BDC0C8", "#77818F"),
    "sapphire": Theme("Midnight Sapphire", "#354961", "#182638", "#F0F5FF", "#D0DBEA", "#8CA9D1"),
    "emerald": Theme("Forest Emerald", "#3B574D", "#182F29", "#F0F7F3", "#CDDCD3", "#86B49D"),
    "burgundy": Theme("Vintage Burgundy", "#65404D", "#341D28", "#FFF2F5", "#EAD0D9", "#C68C9D"),
    "champagne": Theme("Brushed Champagne", "#E8D9BD", "#B7A181", "#2D251C", "#403629", "#9F7E4C", True),
    "titanium": Theme("Titanium Silver", "#C3C8CE", "#858C96", "#171B21", "#282D35", "#5D6879", True),
    "amethyst": Theme("Smoked Amethyst", "#554C69", "#30293F", "#F4EEFF", "#DDD3EF", "#A89CCB"),
    "bronze": Theme("Burnished Bronze", "#775540", "#594033", "#FFF2E5", "#F1D9C3", "#C79470"),
}

LEGACY = {"lemon": "champagne", "rose": "burgundy", "mint": "emerald", "sky": "sapphire", "lilac": "amethyst", "peach": "bronze"}
DEFAULT = "obsidian"
