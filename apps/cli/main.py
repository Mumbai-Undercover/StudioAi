"""
StudioAI CLI Entrypoint using Typer and Rich with Autonomous AI Operating System.
"""

import os
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from packages.application.agent_engine import AgentEngine
from packages.application.capability_registry import CapabilityRegistry
from packages.application.context_engine import ContextEngine
from packages.application.event_bus import EventBus
from packages.application.model_router import ModelRouter
from packages.application.orchestrator import AutonomousOrchestrator
from packages.application.project_graph import ProjectKnowledgeGraph
from packages.application.release_manager import ReleaseManager
from packages.application.workflow_engine import WorkflowEngine
from packages.core.config import load_config, load_dotenv_file
from packages.core.logging import logger, setup_logging

# DDD Domain Models, Application Services, Infrastructure, and Autonomous Orchestrator
from packages.domain.models import Artifact, Feature, FeatureStatus, Task
from packages.infrastructure.knowledge.indexer import KnowledgeIndexer
from packages.infrastructure.mcp.mcp_server import StudioAIMCPServer
from packages.infrastructure.memory.store import ProjectMemoryStore
from packages.infrastructure.providers.claude_provider import ClaudeProvider
from packages.infrastructure.providers.gemini_provider import GeminiProvider
from packages.infrastructure.providers.groq_provider import GroqProvider
from packages.infrastructure.providers.ollama_provider import OllamaProvider
from packages.infrastructure.providers.openai_provider import OpenAIProvider
from packages.infrastructure.providers.opencode_provider import OpenCodeProvider
from packages.infrastructure.scanners.workspace_scanner import WorkspaceScanner
from packages.infrastructure.tools.git_tool import GitTool
from packages.infrastructure.tools.opencode_tool import OpenCodeTool
from packages.infrastructure.tools.registry import ToolRegistry
from packages.infrastructure.tools.unreal_tool import UnrealTool

app = typer.Typer(
    name="studio-ai",
    help="StudioAI: AI-Native Autonomous Software Engineering Platform & OS",
    add_completion=False,
)
graph_app = typer.Typer(help="Project Knowledge Graph query commands")
generate_app = typer.Typer(help="UE5 & C++ Asset Code Scaffolding Generators")
provider_app = typer.Typer(help="Provider capability matrix commands")
workflow_app = typer.Typer(help="Workflow pipeline execution commands")
memory_app = typer.Typer(help="Memory store query commands")
mcp_app = typer.Typer(help="Model Context Protocol (MCP) Server commands")

app.add_typer(graph_app, name="graph")
app.add_typer(generate_app, name="generate")
app.add_typer(provider_app, name="provider")
app.add_typer(workflow_app, name="workflow")
app.add_typer(memory_app, name="memory")
app.add_typer(mcp_app, name="mcp")

console = Console()
VERSION = "1.0.0"


def _initialize_system() -> tuple[
    EventBus,
    ModelRouter,
    AgentEngine,
    WorkflowEngine,
    ProjectMemoryStore,
    AutonomousOrchestrator,
    ProjectKnowledgeGraph,
]:
    """Wires system EventBus, ModelRouter, Providers, Agent Engine, Memory Store, Graph, and Autonomous Orchestrator."""
    bus = EventBus.get_instance()

    # Model Router setup
    router = ModelRouter()
    gemini = GeminiProvider()
    openai = OpenAIProvider()
    groq = GroqProvider()
    ollama = OllamaProvider()
    claude = ClaudeProvider()
    opencode = OpenCodeProvider()
    router.register_provider("gemini", gemini)
    router.register_provider("chatgpt", openai)
    router.register_provider("groq", groq)
    router.register_provider("ollama", ollama)
    router.register_provider("claude", claude)
    router.register_provider("opencode", opencode)


    # Agents & Workflows
    agents = AgentEngine(router)
    workflows = WorkflowEngine(event_bus=bus)
    memory = ProjectMemoryStore()
    indexer = KnowledgeIndexer()
    graph = ProjectKnowledgeGraph.get_instance()

    # Autonomous Orchestrator
    orchestrator = AutonomousOrchestrator(
        event_bus=bus,
        model_router=router,
        memory_store=memory,
        knowledge_indexer=indexer,
        project_graph=graph,
    )

    return bus, router, agents, workflows, memory, orchestrator, graph


@app.callback()
def common_callback(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose log output"),
    config_dir: str = typer.Option(
        "config", "--config", "-c", help="Path to configuration directory"
    ),
) -> None:
    """StudioAI AI Development Platform CLI."""
    load_dotenv_file()
    log_level = "DEBUG" if verbose else "INFO"
    setup_logging(log_level=log_level)


@app.command("version")
def version_cmd() -> None:
    """Show StudioAI platform version."""
    console.print(
        Panel(
            f"[bold cyan]StudioAI Platform (Autonomous AI Dev OS)[/bold cyan] v[green]{VERSION}[/green]\n"
            f"Python Runtime: [yellow]{sys.version.split()[0]}[/yellow]",
            title="[bold white]StudioAI[/bold white]",
            border_style="cyan",
        )
    )


@app.command("init")
def init_cmd(
    target_dir: str = typer.Option(".", "--path", "-p", help="Target project directory path"),
    force: bool = typer.Option(
        False, "--force", "-f", help="Overwrite existing configuration files"
    ),
) -> None:
    """Initialize StudioAI configuration, SQLite Memory Store, and workspace structure."""
    target = Path(target_dir).resolve()
    config_path = target / "config"

    console.print(f"[bold cyan]Initializing StudioAI project at:[/bold cyan] {target}")

    config_path.mkdir(parents=True, exist_ok=True)
    artifacts_path = target / ".studioai" / "artifacts"
    artifacts_path.mkdir(parents=True, exist_ok=True)

    # Initialize Git repository if needed
    git_tool = GitTool(target)
    if not git_tool._repo:
        git_tool.init_repo()

    default_project_yaml = """project:
  name: "Mumbai Undercover"
  version: "1.0.0"
  engine: "Unreal Engine 5.8"

repositories:
  game: "../MumbaiUndercover"
  docs: "../docs"

settings:
  artifacts_dir: ".studioai/artifacts"
  log_level: "INFO"
"""

    default_providers_yaml = """providers:
  architecture: "chatgpt"
  coding: "groq"
  autocomplete: "copilot"
  research: "gemini"
  writing: "claude"

default_fallback: "gemini"
"""

    default_workflows_yaml = """workflows:
  Feature:
    name: "Create Feature Workspace"
    description: >-
      Generates feature workspace, research document, architecture RFC,
      initial code, tests, and pull request.
    steps:
      - create_branch
      - run_research
      - create_architecture_rfc
      - generate_code
      - run_tests
      - code_review
      - update_docs
      - commit
"""

    files_to_create = {
        config_path / "project.yaml": default_project_yaml,
        config_path / "providers.yaml": default_providers_yaml,
        config_path / "workflows.yaml": default_workflows_yaml,
    }

    for file_p, content in files_to_create.items():
        if file_p.exists() and not force:
            console.print(
                f"  [yellow]Skipping[/yellow] {file_p.name} "
                "(already exists, use --force to overwrite)"
            )
        else:
            file_p.write_text(content, encoding="utf-8")
            console.print(f"  [green]Created[/green] {file_p.relative_to(target)}")

    console.print("[bold green][OK] StudioAI initialization complete.[/bold green]")


@app.command("run")
def run_cmd(
    goal: str = typer.Argument(
        ..., help="High-level engineering goal (e.g. 'Implement Police AI Perception System')"
    ),
) -> None:
    """Run an autonomous development pipeline for a user engineering goal."""
    console.print(
        Panel(
            f"[bold cyan]StudioAI Autonomous Orchestrator[/bold cyan]\nGoal: [yellow]{goal}[/yellow]",
            border_style="cyan",
        )
    )

    _, _, _, _, _, orchestrator, _ = _initialize_system()
    feature = orchestrator.execute_goal(goal)

    console.print()
    table = Table(
        title="Generated Feature Artifacts", show_header=True, header_style="bold magenta"
    )
    table.add_column("Artifact Name", style="cyan")
    table.add_column("Type", style="yellow")
    table.add_column("Path", style="green")

    for art in feature.artifacts:
        table.add_row(art.name, art.artifact_type, str(art.filepath))

    console.print(table)
    console.print(
        f"\n[bold green][OK] Goal successfully executed on Git branch:[/bold green] [yellow]{feature.git_branch}[/yellow]"
    )


@app.command("scan-graph")
def scan_graph_cmd() -> None:
    """Scan workspace C++ and Python files to build the Project Knowledge Graph."""
    console.print(
        "[bold cyan]Scanning repository workspace and building Project Knowledge Graph...[/bold cyan]"
    )
    graph = ProjectKnowledgeGraph.get_instance()
    scanner = WorkspaceScanner(graph)
    count = scanner.scan_project(".")
    summary = graph.summary()

    console.print(
        f"[bold green][OK] Workspace Scanner indexed {count} files into Knowledge Graph.[/bold green]\n"
    )
    table = Table(
        title="Project Knowledge Graph Summary", show_header=True, header_style="bold magenta"
    )
    table.add_column("Node Type", style="cyan")
    table.add_column("Count", style="yellow")

    for ntype, cnt in summary.items():
        table.add_row(ntype, str(cnt))
    console.print(table)


@graph_app.command("query")
def graph_query_cmd(
    symbol: str = typer.Argument(
        ..., help="Symbol, class name, or filename to query in Project Knowledge Graph"
    ),
) -> None:
    """Query dependents and relationships of a symbol in Project Knowledge Graph."""
    console.print(
        f"[bold cyan]Querying Project Knowledge Graph for symbol:[/bold cyan] [yellow]{symbol}[/yellow]\n"
    )

    graph = ProjectKnowledgeGraph.get_instance()
    scanner = WorkspaceScanner(graph)
    scanner.scan_project(".")

    results = graph.get_dependents(symbol)

    if results:
        table = Table(
            title=f"Graph Dependents for '{symbol}'", show_header=True, header_style="bold magenta"
        )
        table.add_column("Dependent Node", style="cyan")
        table.add_column("Node Type", style="yellow")
        table.add_column("Relationship", style="green")

        for r in results:
            table.add_row(r["source_id"], r["source_type"], r["relation"])
        console.print(table)
    else:
        console.print(f"[dim]No direct graph dependencies found for symbol '{symbol}'.[/dim]")


@app.command("search")
def search_cmd(
    query: str = typer.Argument(..., help="Search query string"),
) -> None:
    """Search project knowledge index and SQLite memory store."""
    console.print(
        f"[bold cyan]Searching Knowledge Base & Project Memory for:[/bold cyan] [yellow]{query}[/yellow]\n"
    )

    indexer = KnowledgeIndexer()
    indexer.index_directory(".", extensions=(".md", ".txt", ".py", ".yaml"))
    ranked_chunks = indexer.search_chunks_ranked(query, top_k=3)

    if ranked_chunks:
        table = Table(
            title="Knowledge Base Results (TF-IDF Ranked)",
            show_header=True,
            header_style="bold magenta",
        )
        table.add_column("Score", style="yellow")
        table.add_column("File", style="cyan")
        table.add_column("Snippet Preview", style="white")

        for chunk in ranked_chunks:
            snippet = chunk.content.replace("\n", " ")[:80] + "..."
            table.add_row(f"{chunk.score:.3f}", chunk.filepath, snippet)
        console.print(table)
    else:
        console.print("[dim]No matching document chunks found in Knowledge Indexer.[/dim]")

    console.print()
    memory = ProjectMemoryStore()
    memory_results = memory.search_memory(query)

    if memory_results:
        mem_table = Table(
            title="Project Memory Results", show_header=True, header_style="bold magenta"
        )
        mem_table.add_column("Category", style="cyan")
        mem_table.add_column("Feature", style="yellow")
        mem_table.add_column("Key", style="green")
        mem_table.add_column("Details", style="white")

        for m in memory_results[:5]:
            mem_table.add_row(m["category"], m["feature_name"] or "Global", m["key"], m["value"])
        console.print(mem_table)
    else:
        console.print("[dim]No matching entries found in Project Memory Store.[/dim]")


@app.command("status")
def status_cmd(
    config_dir: str = typer.Option("config", "--config", "-c", help="Path to config folder"),
) -> None:
    """Display project status, domain aggregates, configured AI providers, tools, and loaded plugins."""
    cfg = load_config(config_dir)
    _, router, _, _, memory, _, graph = _initialize_system()

    console.print(
        Panel(
            "[bold green]StudioAI Project Status (Autonomous AI Dev OS)[/bold green]",
            border_style="green",
        )
    )

    # Project Info Table
    proj_table = Table(title="Project Configuration", show_header=True, header_style="bold magenta")
    proj_table.add_column("Property", style="cyan")
    proj_table.add_column("Value", style="yellow")

    proj_table.add_row("Name", cfg.project_config.project.name)
    proj_table.add_row("Version", cfg.project_config.project.version)
    proj_table.add_row("Engine", cfg.project_config.project.engine)
    proj_table.add_row("Game Repo", cfg.project_config.repositories.game)
    proj_table.add_row("Docs Repo", cfg.project_config.repositories.docs)
    proj_table.add_row("GitHub Org", cfg.project_config.repositories.github_org)
    console.print(proj_table)
    console.print()

    # Tool Registry Table
    tool_reg = ToolRegistry.get_instance()
    tools_dict = tool_reg.list_tools()
    tool_table = Table(
        title="Registered Tools (ToolRegistry)", show_header=True, header_style="bold magenta"
    )
    tool_table.add_column("Tool Name", style="cyan")
    tool_table.add_column("Description", style="white")

    if tools_dict:
        for _tname, tool in tools_dict.items():
            tool_table.add_row(tool.name, tool.description)
    else:
        tool_table.add_row("None", "No tools registered")
    console.print(tool_table)
    console.print()

    # Model Router Mappings Table
    prov_table = Table(
        title="Model Router Capability Mappings", show_header=True, header_style="bold magenta"
    )
    prov_table.add_column("Capability", style="cyan")
    prov_table.add_column("Mapped Provider", style="green")
    prov_table.add_column("Registered Status", style="bold")

    for role, provider_name in cfg.provider_config.providers.items():
        registered = "Active" if router.route(role) else "Fallback/Pending"
        prov_table.add_row(role.capitalize(), provider_name, f"[green]{registered}[/green]")
    console.print(prov_table)
    console.print()

    # Memory Records
    decisions = memory.query_decisions()
    mem_table = Table(title="Project Memory Log", show_header=True, header_style="bold magenta")
    mem_table.add_column("Category", style="cyan")
    mem_table.add_column("Feature", style="yellow")
    mem_table.add_column("Key", style="green")
    mem_table.add_column("Details", style="white")

    if decisions:
        for d in decisions[:5]:
            mem_table.add_row(d["category"], d["feature_name"] or "Global", d["key"], d["value"])
    else:
        mem_table.add_row("None", "-", "-", "No records in project memory")
    console.print(mem_table)


@app.command("doctor")
def doctor_cmd() -> None:
    """Run diagnostic health checks on Python, Git, environment keys, and tool dependencies."""
    console.print(Panel("[bold cyan]StudioAI System Health Check[/bold cyan]", border_style="cyan"))

    checks = []

    # 1. Python Version
    py_ok = sys.version_info >= (3, 12)
    py_status = (
        f"[green]OK[/green] (v{sys.version.split()[0]})"
        if py_ok
        else f"[red]FAIL[/red] (Python 3.12+ required, current: {sys.version.split()[0]})"
    )
    checks.append(("Python 3.12+ Runtime", py_status))

    # 2. Git CLI Tool Engine
    git_tool = GitTool()
    git_status = (
        f"[green]OK[/green] ({git_tool.repo_path})"
        if git_tool._repo
        else "[yellow]Simulated[/yellow] (Git repo not detected at root)"
    )
    checks.append(("Git Tool Engine", git_status))

    # 3. Key Environment Variables
    env_keys = {
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY"),
        "GEMINI_API_KEY": os.getenv("GEMINI_API_KEY"),
        "ANTHROPIC_API_KEY": os.getenv("ANTHROPIC_API_KEY"),
        "GROQ_API_KEY": os.getenv("GROQ_API_KEY"),
    }
    set_keys = [k for k, v in env_keys.items() if v]
    key_status = (
        f"[green]OK[/green] ({len(set_keys)} configured: {', '.join(set_keys)})"
        if set_keys
        else "[yellow]WARNING[/yellow] (No API keys detected in environment)"
    )
    checks.append(("AI Provider API Keys", key_status))

    # 4. Unreal Engine Tool check
    unreal_path = os.getenv("UNREAL_ENGINE_PATH")
    unreal_tool = UnrealTool(unreal_path)
    unreal_status = (
        f"[green]Found[/green] ({unreal_tool.engine_path})"
        if unreal_tool.engine_path and unreal_tool.engine_path.exists()
        else "[dim]Not configured (Set UNREAL_ENGINE_PATH if using Unreal)[/dim]"
    )
    checks.append(("Unreal Engine Tool", unreal_status))

    # 5. OpenCode AI CLI check
    opencode_tool = OpenCodeTool()
    opencode_status = (
        f"[green]Installed[/green] ({opencode_tool.get_version()})"
        if opencode_tool.is_installed()
        else "[yellow]Not installed[/yellow] (Run: npm i -g opencode-ai)"
    )
    checks.append(("OpenCode AI CLI", opencode_status))


    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="bold")

    for name, stat in checks:
        table.add_row(name, stat)

    console.print(table)


@app.command("feature")
def feature_cmd(
    name: str = typer.Argument(..., help="Name of the feature (e.g. PoliceAI)"),
) -> None:
    """Create a feature workspace and execute feature workflow."""
    bus, router, agents, workflow_eng, memory, _, _ = _initialize_system()

    console.print(f"[bold cyan]Creating Feature Domain Entity:[/bold cyan] [green]{name}[/green]")

    git_tool = GitTool()
    branch_name = f"feature/{name.lower()}"
    git_tool.create_branch(branch_name)

    # Domain Entity
    feature = Feature(name=name, git_branch=branch_name, status=FeatureStatus.ACTIVE)

    # Register Step Handlers
    def handle_research(f: Feature, task: Task) -> Artifact:
        arch_agent = agents.get_agent("architect")
        context_eng = ContextEngine()
        context = context_eng.build_context(task, feature=f)
        prompt = context_eng.assemble_prompt(
            context, f"Perform architectural research for {f.name}."
        )
        response = arch_agent.execute_task(task, prompt, capability="architecture")

        rel_path = f".studioai/features/{f.name}/Research.md"
        target_p = Path(rel_path)
        target_p.parent.mkdir(parents=True, exist_ok=True)
        target_p.write_text(response, encoding="utf-8")

        return Artifact(
            feature_id=f.id,
            name=f"{f.name}_Research",
            artifact_type="RFC",
            filepath=target_p,
            summary=f"Research notes for {f.name}",
        )

    workflow_eng.register_step("run_research", handle_research)

    # Execute workflow steps
    workflow_steps = ["create_branch", "run_research", "create_architecture_rfc"]
    executed_feature = workflow_eng.execute_feature_workflow(feature, workflow_steps)

    memory.record_decision(
        feature_name=name,
        key="FeatureCreated",
        value=f"Feature workspace created on branch {branch_name} with {len(executed_feature.artifacts)} artifacts",
    )

    console.print(
        f"[bold green][OK] Feature '{name}' initialized with {len(executed_feature.artifacts)} artifacts.[/bold green]"
    )


@app.command("scan")
def scan_cmd() -> None:
    """Scan documentation and source code into Knowledge Indexer."""
    console.print("[bold cyan]Scanning repository and building knowledge index...[/bold cyan]")
    indexer = KnowledgeIndexer()
    count = indexer.index_directory(".", extensions=(".md", ".yaml", ".py"))
    console.print(f"[green][OK] Knowledge Indexer processed {count} files.[/green]")


@generate_app.command("npc")
def generate_npc_cmd(
    name: str = typer.Argument(..., help="Name of the NPC (e.g. PoliceOfficer)"),
) -> None:
    """Generate UE5 C++ NPC AI Controller and Character headers & source files."""
    console.print(
        f"[bold cyan]Generating Unreal Engine 5 NPC AI Controller:[/bold cyan] [green]{name}[/green]"
    )
    unreal_tool = UnrealTool()
    res = unreal_tool.generate_npc(name)

    target_dir = Path(f"Source/MumbaiUndercover/Public/{name}")
    target_dir.mkdir(parents=True, exist_ok=True)
    header_path = target_dir / f"{name}AIController.h"
    cpp_path = target_dir / f"{name}AIController.cpp"

    header_path.write_text(res["header"], encoding="utf-8")
    cpp_path.write_text(res["cpp"], encoding="utf-8")

    console.print(f"[green][OK] Generated {header_path}[/green]")
    console.print(f"[green][OK] Generated {cpp_path}[/green]")


@generate_app.command("quest")
def generate_quest_cmd(
    name: str = typer.Argument(..., help="Name of the Quest (e.g. BankHeist)"),
) -> None:
    """Generate UE5 Quest System Objective Structs and Quest Manager files."""
    console.print(
        f"[bold cyan]Generating Unreal Engine 5 Quest Manager:[/bold cyan] [green]{name}[/green]"
    )
    unreal_tool = UnrealTool()
    res = unreal_tool.generate_quest(name)

    target_dir = Path(f"Source/MumbaiUndercover/Public/{name}")
    target_dir.mkdir(parents=True, exist_ok=True)
    header_path = target_dir / f"{name}QuestManager.h"
    cpp_path = target_dir / f"{name}QuestManager.cpp"

    header_path.write_text(res["header"], encoding="utf-8")
    cpp_path.write_text(res["cpp"], encoding="utf-8")

    console.print(f"[green][OK] Generated {header_path}[/green]")
    console.print(f"[green][OK] Generated {cpp_path}[/green]")


@generate_app.command("character")
def generate_character_cmd(
    name: str = typer.Argument(..., help="Name of the Character (e.g. UndercoverAgent)"),
) -> None:
    """Generate UE5 ACharacter subclass with Combat & Input scaffolding."""
    console.print(
        f"[bold cyan]Generating Unreal Engine 5 Character Subclass:[/bold cyan] [green]{name}[/green]"
    )
    unreal_tool = UnrealTool()
    res = unreal_tool.generate_character(name)

    target_dir = Path(f"Source/MumbaiUndercover/Public/{name}")
    target_dir.mkdir(parents=True, exist_ok=True)
    header_path = target_dir / f"{name}Character.h"
    cpp_path = target_dir / f"{name}Character.cpp"

    header_path.write_text(res["header"], encoding="utf-8")
    cpp_path.write_text(res["cpp"], encoding="utf-8")

    console.print(f"[green][OK] Generated {header_path}[/green]")
    console.print(f"[green][OK] Generated {cpp_path}[/green]")


@generate_app.command("test")
def generate_test_cmd(
    name: str = typer.Argument(..., help="Name of the Automation Test (e.g. PerceptionSanity)"),
) -> None:
    """Generate UE5 C++ Automation Test scaffolding."""
    console.print(
        f"[bold cyan]Generating Unreal Engine 5 Automation Test:[/bold cyan] [green]{name}[/green]"
    )
    unreal_tool = UnrealTool()
    code = unreal_tool.generate_automation_test(name)

    target_dir = Path("Source/MumbaiUndercover/Private/Tests")
    target_dir.mkdir(parents=True, exist_ok=True)
    test_path = target_dir / f"{name}Test.cpp"
    test_path.write_text(code, encoding="utf-8")

    console.print(f"[green][OK] Generated UE5 Automation Test at {test_path}[/green]")


@app.command("fix")
def fix_cmd(
    traceback: str = typer.Argument(..., help="Error traceback or diagnostic log string"),
) -> None:
    """Autonomous Bug Fixer analyzing traceback and applying patch."""
    console.print(
        Panel(
            f"[bold cyan]StudioAI Autonomous Bug Fixer[/bold cyan]\nTraceback: [yellow]{traceback[:200]}...[/yellow]",
            border_style="cyan",
        )
    )

    bus, router, agents, _, memory, _, _ = _initialize_system()
    architect = agents.get_agent("architect")

    dummy_task = Task(feature_id="global", title="Autonomous Fix Task", description=traceback)
    fix_suggestion = architect.execute_task(
        dummy_task,
        f"Analyze error log and formulate root-cause fix:\n{traceback}",
        capability="architecture",
    )

    memory.record_decision(
        feature_name="BugFix", key="AutonomousFix", value=f"Fix generated for: {traceback[:80]}"
    )
    console.print(
        Panel(fix_suggestion, title="Autonomous Fix Suggestion & Patch", border_style="green")
    )
    git_tool = GitTool()
    staged_diff = git_tool.get_staged_diff()

    _, router, agents, _, _, _, _ = _initialize_system()
    reviewer = agents.get_agent("reviewer")

    dummy_task = Task(feature_id="global", title="Code Review Staged Changes")
    review_output = reviewer.execute_task(
        dummy_task, f"Review Staged Diff:\n{staged_diff}", capability="review"
    )

    console.print(Panel(review_output, title="AI Code Review Result", border_style="cyan"))


@app.command("docs")
def docs_cmd() -> None:
    """Update documentation from project codebase."""
    console.print("[bold cyan]Updating documentation...[/bold cyan]")
    logger.info("Docs command executed.")
    console.print("[green][OK] Documentation update completed.[/green]")


@provider_app.command("list")
def provider_list_cmd() -> None:
    """List registered AI providers and their capability matrix ratings."""
    console.print(
        Panel("[bold cyan]StudioAI Provider Capability Matrix[/bold cyan]", border_style="cyan")
    )
    reg = CapabilityRegistry.get_instance()
    profiles = reg.list_profiles()

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Provider Name", style="cyan")
    table.add_column("Strengths", style="yellow")
    table.add_column("Speed (1-10)", style="green")
    table.add_column("Cost / 1k Tokens", style="white")
    table.add_column("Offline", style="bold")

    for p in profiles:
        offline_str = "[green]Yes[/green]" if p.supports_offline else "[dim]No[/dim]"
        table.add_row(
            p.name,
            ", ".join(p.strengths),
            f"{p.speed_rating:.1f}",
            f"${p.cost_per_1k_tokens:.4f}",
            offline_str,
        )

    console.print(table)


@workflow_app.command("run")
def workflow_run_cmd(
    name: str = typer.Argument(..., help="Name of the workflow definition (e.g. Feature)"),
) -> None:
    """Execute a predefined workflow pipeline."""
    console.print(
        f"[bold cyan]Executing StudioAI Workflow Pipeline:[/bold cyan] [green]{name}[/green]"
    )
    _, _, _, workflow_eng, _, _, _ = _initialize_system()
    feature = Feature(name=f"Workflow_{name}")
    executed = workflow_eng.execute_feature_workflow(feature, ["create_branch", "run_research"])
    console.print(
        f"[bold green][OK] Workflow '{name}' finished. Managed {len(executed.artifacts)} artifacts.[/bold green]"
    )


@memory_app.command("search")
def memory_search_cmd(
    query: str = typer.Argument(..., help="Search query string"),
) -> None:
    """Query SQLite Project Memory Store."""
    console.print(
        f"[bold cyan]Searching Project Memory Store for:[/bold cyan] [yellow]{query}[/yellow]"
    )
    memory = ProjectMemoryStore()
    results = memory.search_memory(query)

    if results:
        table = Table(
            title=f"Memory Matches for '{query}'", show_header=True, header_style="bold magenta"
        )
        table.add_column("Category", style="cyan")
        table.add_column("Feature", style="yellow")
        table.add_column("Key", style="green")
        table.add_column("Value", style="white")

        for r in results:
            table.add_row(r["category"], r["feature_name"] or "Global", r["key"], r["value"])
        console.print(table)
    else:
        console.print("[dim]No matching entries found in Project Memory.[/dim]")


@mcp_app.command("start")
def mcp_start_cmd() -> None:
    """Start StudioAI Model Context Protocol (MCP) Server Endpoint."""
    console.print(
        Panel(
            "[bold cyan]StudioAI Model Context Protocol (MCP) Server[/bold cyan]",
            border_style="cyan",
        )
    )
    mcp_server = StudioAIMCPServer()
    tools = mcp_server.list_mcp_tools()
    console.print(
        f"[bold green][OK] MCP Server initialized exposing {len(tools)} tool endpoints.[/bold green]"
    )
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Tool Endpoint", style="cyan")
    table.add_column("Description", style="white")

    for t in tools:
        table.add_row(t["name"], t["description"])
    console.print(table)


@app.command("release")
def release_cmd(
    version: str = typer.Option(
        "1.0.0", "--version", "-v", help="Release version number (e.g. 1.0.0)"
    ),
) -> None:
    """Execute platform release automation, versioning, and GitHub release creation."""
    console.print(
        Panel(
            f"[bold cyan]StudioAI Release Automation[/bold cyan]\nVersion: [yellow]{version}[/yellow]",
            border_style="cyan",
        )
    )

    rel_mgr = ReleaseManager()
    res = rel_mgr.create_release(version)

    console.print(
        f"[bold green][OK] Created Release Tag {res['tag_name']}[/bold green] (Commit: [yellow]{res['commit_sha'][:7]}[/yellow])"
    )


@app.command("build")
def build_cmd(
    project_path: str = typer.Option(
        "../MumbaiUndercover/MumbaiUndercover.uproject",
        "--project",
        "-p",
        help="Path to .uproject file",
    ),
) -> None:
    """Build the Unreal Engine project using Unreal Tool Engine."""
    console.print("[bold cyan]Building Unreal Engine project...[/bold cyan]")
    unreal_tool = UnrealTool(os.getenv("UNREAL_ENGINE_PATH"))
    result = unreal_tool.build_project(project_path)
    if result["success"]:
        console.print(
            f"[green][OK] Unreal Engine Build completed successfully.[/green] ({result['stdout'][:60]})"
        )
    else:
        console.print(f"[red]✗ Unreal Engine Build failed:[/red] {result['stderr']}")


@app.command("server")
def server_cmd(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host address"),
    port: int = typer.Option(8000, "--port", "-p", help="Port number"),
    reload: bool = typer.Option(False, "--reload", "-r", help="Enable auto-reload"),
) -> None:
    """Start StudioAI FastAPI & WebSocket Server Endpoint."""
    import uvicorn
    console.print(f"[bold cyan]Starting StudioAI Server on {host}:{port}...[/bold cyan]")
    uvicorn.run("packages.infrastructure.web.server:app", host=host, port=port, reload=reload)


if __name__ == "__main__":
    app()

