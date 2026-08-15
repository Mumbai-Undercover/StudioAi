"""
Production OS navigation registry — Game, World, AI Studio sections.
Data-only; no duplication of feature_intelligence or registries.
"""

from pydantic import BaseModel, Field


class NavSection(BaseModel):
    id: str
    label: str
    icon: str = ""
    children: list[str] = Field(default_factory=list)


class GameCategory(BaseModel):
    """Top-level Game workspace category with sub-sections."""

    id: str
    label: str
    nav_target: str = ""  # dashboard view id
    children: list[str] = Field(default_factory=list)


class WorldNode(BaseModel):
    """District or world sub-item with optional production status."""

    id: str
    label: str
    status: str = ""  # current | planned | in_production | complete
    nav_target: str = ""


class WorldSection(BaseModel):
    """Section in the World workspace (MMR, DISTRICTS, WORLD SYSTEMS)."""

    id: str
    label: str
    nodes: list[WorldNode] = Field(default_factory=list)


# ── 15 Main Navigation Sections ─────────────────────────────────────────────

MAIN_NAV: list[NavSection] = [
    NavSection(id="command-center", label="Command Center", icon="🎯"),
    NavSection(id="producer", label="StudioAI Producer", icon="🎬"),
    NavSection(id="roadmap", label="Production Roadmap", icon="🗺️"),
    NavSection(id="current-phase", label="Current Phase", icon="📍"),
    NavSection(id="game", label="Game", icon="🎮"),
    NavSection(id="world", label="World", icon="🌍"),
    NavSection(id="features", label="Features", icon="⚙️"),
    NavSection(id="assets", label="Assets", icon="🎨"),
    NavSection(id="ai-studio", label="AI Studio", icon="🤖"),
    NavSection(id="pipeline", label="Production Pipeline", icon="🏭"),
    NavSection(id="unreal", label="Unreal Engine", icon="🔷"),
    NavSection(id="qa", label="QA & Validation", icon="✅"),
    NavSection(id="reports", label="Production Reports", icon="📊"),
    NavSection(id="documentation", label="Documentation", icon="📚"),
    NavSection(id="settings", label="Settings", icon="⚙️"),
]


# ── Game Workspace (hierarchical) ───────────────────────────────────────────

GAME_WORKSPACE: list[GameCategory] = [
    GameCategory(id="story", label="Story", nav_target="documentation", children=[
        "Chapters", "Missions", "Characters", "Cinematics",
    ]),
    GameCategory(id="police", label="Police", nav_target="features", children=[
        "Police Career", "Wanted System", "Pursuits", "Police HQ",
    ]),
    GameCategory(id="criminal", label="Criminal", nav_target="features", children=[
        "Criminal Career", "Organizations", "Heists", "Empire",
    ]),
    GameCategory(id="life", label="Life", nav_target="game", children=[
        "Business", "Professions", "Economy", "Social",
    ]),
    GameCategory(id="entertainment", label="Entertainment", nav_target="game", children=[
        "Film Industry", "Sports", "Race Course", "Fictional Number Game",
    ]),
    GameCategory(id="online", label="Online", nav_target="game", children=[
        "Multiplayer", "Battle Royale", "Persistent World",
    ]),
]

# Flat top-level list (backward compatible)
GAME_SECTIONS = [cat.label for cat in GAME_WORKSPACE]


# ── World Workspace (hierarchical) ──────────────────────────────────────────

WORLD_WORKSPACE: list[WorldSection] = [
    WorldSection(id="mmr", label="MMR", nodes=[
        WorldNode(id="mumbai", label="Mumbai"),
        WorldNode(id="thane", label="Thane"),
        WorldNode(id="navi_mumbai", label="Navi Mumbai"),
    ]),
    WorldSection(id="districts", label="DISTRICTS", nodes=[
        WorldNode(id="colaba", label="Colaba", status="current", nav_target="assets"),
        WorldNode(id="fort", label="Fort", status="planned", nav_target="world"),
        WorldNode(id="churchgate", label="Churchgate", status="planned", nav_target="world"),
        WorldNode(id="dadar", label="Dadar", status="planned", nav_target="world"),
        WorldNode(id="bandra", label="Bandra", status="planned", nav_target="world"),
        WorldNode(id="andheri", label="Andheri", status="planned", nav_target="world"),
        WorldNode(id="powai", label="Powai", status="planned", nav_target="world"),
        WorldNode(id="juhu", label="Juhu", status="planned", nav_target="world"),
    ]),
    WorldSection(id="world_systems", label="WORLD SYSTEMS", nodes=[
        WorldNode(id="traffic", label="Traffic", nav_target="features"),
        WorldNode(id="population", label="Population", nav_target="world"),
        WorldNode(id="weather", label="Weather", nav_target="world"),
        WorldNode(id="day_night", label="Day/Night", nav_target="world"),
        WorldNode(id="economy", label="Economy", nav_target="game"),
        WorldNode(id="festivals", label="Festivals", nav_target="world"),
        WorldNode(id="streaming", label="Streaming", nav_target="unreal"),
        WorldNode(id="ai_director", label="AI Director", nav_target="ai-studio"),
    ]),
]

WORLD_SECTIONS = ["MMR", "DISTRICTS", "WORLD SYSTEMS"]


# ── AI Studio Workspace (hierarchical) ────────────────────────────────────────

class StudioSection(BaseModel):
    """Section in AI Studio or Pipeline workspace."""

    id: str
    label: str
    nav_target: str = ""
    children: list[str] = Field(default_factory=list)


class ProducerModule(BaseModel):
    """Single pillar in the StudioAI Producer chain."""

    id: str
    label: str
    description: str = ""
    nav_target: str = ""


PRODUCER_WORKSPACE: list[ProducerModule] = [
    ProducerModule(
        id="gdd",
        label="GDD",
        description="Game Design Document — vision, pillars, systems, narrative",
        nav_target="documentation",
    ),
    ProducerModule(
        id="roadmap",
        label="Roadmap",
        description="14-phase AAA production roadmap",
        nav_target="roadmap",
    ),
    ProducerModule(
        id="phase",
        label="Phase",
        description="Current active production phase & exit criteria",
        nav_target="current-phase",
    ),
    ProducerModule(
        id="dependencies",
        label="Dependencies",
        description="Feature & asset dependency graph for Colaba slice",
        nav_target="features",
    ),
    ProducerModule(
        id="assets",
        label="Assets",
        description="Manifests, staging, and production queue",
        nav_target="assets",
    ),
    ProducerModule(
        id="unreal",
        label="Unreal",
        description="Ground truth verification & editor command queue",
        nav_target="unreal",
    ),
    ProducerModule(
        id="build",
        label="Build",
        description="Playable build, compilation, and packaging",
        nav_target="reports",
    ),
    ProducerModule(
        id="qa",
        label="QA",
        description="Validation, acceptance tests, verification",
        nav_target="qa",
    ),
    ProducerModule(
        id="time",
        label="Time",
        description="Estimated vs actual production hours",
        nav_target="reports",
    ),
    ProducerModule(
        id="storage",
        label="Storage",
        description="Disk, Git LFS, staging, and backup usage",
        nav_target="settings",
    ),
]

PRODUCER_SECTIONS = [m.label for m in PRODUCER_WORKSPACE]


AI_STUDIO_WORKSPACE: list[StudioSection] = [
    StudioSection(id="providers", label="Providers", nav_target="ai-studio", children=[
        "OpenAI", "Claude", "Gemini", "DeepSeek", "Groq", "Ollama", "Qwen", "SuperCode", "OpenCode",
    ]),
    StudioSection(id="autonomous", label="Autonomous Coding", nav_target="autonomous-coding", children=[
        "SuperCode AI", "OpenCode AI",
    ]),
    StudioSection(id="agents", label="Agents", nav_target="producer", children=[
        "Game Designer", "Programmer", "Technical Artist", "Level Designer",
        "Narrative Designer", "QA Agent", "Producer Agent",
    ]),
    StudioSection(id="systems", label="Systems", nav_target="features", children=[
        "NPC AI", "Police AI", "Criminal AI", "Traffic AI", "Economy AI", "AI Director",
    ]),
]

AI_STUDIO_SECTIONS = [s.label for s in AI_STUDIO_WORKSPACE]

# Map workspace provider labels to capability registry names
PROVIDER_REGISTRY_ALIASES: dict[str, str] = {
    "OpenAI": "ChatGPT",
}

PIPELINE_WORKSPACE: list[StudioSection] = [
    StudioSection(id="3d", label="3D", nav_target="pipeline", children=[
        "Blender", "ZBrush", "Houdini", "Alpha3D",
    ]),
    StudioSection(id="animation", label="Animation", nav_target="pipeline", children=[
        "Cascadeur",
    ]),
    StudioSection(id="engine", label="Engine", nav_target="unreal", children=[
        "Unreal Engine",
    ]),
    StudioSection(id="development", label="Development", nav_target="pipeline", children=[
        "C++", "Blueprints", "Git", "Git LFS",
    ]),
]

PIPELINE_SECTIONS = [s.label for s in PIPELINE_WORKSPACE]

# Flat list (backward compatible)
PIPELINE_TOOLS = [
    tool for section in PIPELINE_WORKSPACE for tool in section.children
]

# Map pipeline tool labels to production adapter ids
TOOL_ADAPTER_MAP: dict[str, str] = {
    "Blender": "blender",
    "ZBrush": "zbrush",
    "Houdini": "houdini",
    "Alpha3D": "alpha3d",
    "Krea AI": "alpha3d",  # deferred — legacy alias
    "Meshy": "alpha3d",  # legacy alias
    "Tripo": "alpha3d",  # deferred — legacy alias
    "Cascadeur": "cascadeur",
    "Unreal Engine": "unreal",
}

# Automatic routing — user never picks provider manually for normal ops
AUTOMATIC_ROUTING: list[dict[str, str]] = [
    {"task": "Game Design / Reasoning", "routes_to": "Claude"},
    {"task": "Long Documentation / Research", "routes_to": "Gemini"},
    {"task": "C++ / Code Generation", "routes_to": "DeepSeek · Groq"},
    {"task": "Fast Inference", "routes_to": "Groq"},
    {"task": "Local / Private Tasks", "routes_to": "Ollama · Qwen"},
    {"task": "3D Mesh Generation", "routes_to": "Alpha3D"},
    {"task": "Animation", "routes_to": "Cascadeur"},
    {"task": "Procedural Environment", "routes_to": "Houdini"},
    {"task": "Retopology / UV / Processing", "routes_to": "Blender · ZBrush"},
    {"task": "Unreal Integration", "routes_to": "Unreal Engine"},
    {"task": "Production Coordination", "routes_to": "Producer Agent"},
]


def get_game_workspace() -> list[dict]:
    return [cat.model_dump() for cat in GAME_WORKSPACE]


def get_world_workspace() -> dict:
    current = next(
        (n.label for s in WORLD_WORKSPACE if s.id == "districts" for n in s.nodes if n.status == "current"),
        "Colaba",
    )
    return {
        "title": "WORLD",
        "milestone": "COLABA VERTICAL SLICE",
        "current_district": current,
        "sections": [s.model_dump() for s in WORLD_WORKSPACE],
    }


def get_ai_studio_workspace() -> dict:
    return {
        "title": "AI STUDIO",
        "sections": [s.model_dump() for s in AI_STUDIO_WORKSPACE],
    }


def get_pipeline_workspace() -> dict:
    return {
        "title": "PRODUCTION PIPELINE",
        "sections": [s.model_dump() for s in PIPELINE_WORKSPACE],
        "automatic_routing": AUTOMATIC_ROUTING,
        "routing_principle": (
            "You should not need to choose which AI or tool to use. "
            "StudioAI routes every task to the best provider based on capability."
        ),
    }


def get_producer_workspace() -> dict:
    return {
        "title": "STUDIOAI PRODUCER",
        "agent": "Producer Agent",
        "principle": (
            "One unified production view — GDD → Roadmap → Phase → Dependencies → "
            "Assets → Unreal → Build → QA → Time → Storage. "
            "The Producer Agent recommends exactly one next action."
        ),
        "modules": [m.model_dump() for m in PRODUCER_WORKSPACE],
    }


def get_navigation_map() -> dict:
    return {
        "main_nav": [s.model_dump() for s in MAIN_NAV],
        "game": GAME_SECTIONS,
        "game_workspace": get_game_workspace(),
        "world": WORLD_SECTIONS,
        "world_workspace": get_world_workspace(),
        "ai_studio": AI_STUDIO_SECTIONS,
        "ai_studio_workspace": get_ai_studio_workspace(),
        "pipeline_tools": PIPELINE_TOOLS,
        "pipeline_sections": PIPELINE_SECTIONS,
        "pipeline_workspace": get_pipeline_workspace(),
        "producer": PRODUCER_SECTIONS,
        "producer_workspace": get_producer_workspace(),
    }
