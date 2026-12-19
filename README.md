# AI-SDLC-MultiAgent

An AI-powered software engineering company simulator. Multiple specialized AI agents collaborate to execute the full Software Development Lifecycle (SDLC) — from planning through delivery.

## Architecture

```
User Input
    │
    ▼
┌──────────────────────────────────────────────────────┐
│                  WorkflowOrchestrator                 │
│  • Routes work through registered departments         │
│  • Validates artifact handoffs                        │
│  • Maintains pipeline state                           │
│  • Supports checkpoints                               │
└──┬──────┬──────┬──────┬──────┬──────┬───────────────┘
   │      │      │      │      │      │
   ▼      ▼      ▼      │      │      │
┌──────┐┌──────┐┌──────┐│      │      │
│Planner││Product││Arch. ││      │      │
└──────┘└──────┘└──────┘│      │      │
                        ▼      │      │
                     ┌────────┐ │      │
                     │Engineering│    │
                     └────────┘ │      │
                                ▼      │
                             ┌───────┐ │
                             │Quality│ │
                             └───────┘ │
                                       ▼
                                  ┌────────┐
                                  │Delivery│
                                  └────────┘
                                       │
                                       ▼
                              ┌─────────────────┐
                              │   Artifacts/     │
                              │ 01_planning/     │
                              │ 02_requirements/ │
                              │ 03_architecture/ │
                              │ 04_engineering/  │
                              │ 05_quality/      │
                              │ 06_delivery/     │
                              └─────────────────┘
```

## SDLC Workflow

| Step | Department | Artifact | Description |
|------|-----------|----------|-------------|
| 1 | Planner | `01_planning/execution_plan.md` | Analyses the idea, determines scope and complexity |
| 2 | Product | `02_requirements/prd.md` | Produces PRD with user stories and acceptance criteria |
| 3 | Architecture | `03_architecture/architecture.md` | Designs system architecture, tech stack, data model |
| 4 | Engineering | `04_engineering/implementation.md` | Generates source code and project structure |
| 5 | Quality | `05_quality/test_plan.md` | Reviews code and produces test plan |
| 6 | Delivery | `06_delivery/README.md` | Produces final documentation and deployment guide |

## Department Structure

Each department follows the same pattern:

```
departments/<name>/
├── __init__.py      # Exports the department class
├── <name>.py        # Department subclass with generate() logic
└── prompt.md        # LLM system prompt for this department
```

All departments inherit from `Department` (Template Method pattern), load their own `prompt.md`, call the LLM, save artifacts, and return an updated immutable `Project`.

## Project Structure

```
AI-SDLC-MultiAgent/
├── core/                  # Core engine (immutable, shared)
│   ├── project.py         # Project dataclass
│   ├── workflow.py        # Workflow / WorkflowStep dataclasses
│   ├── department.py      # Abstract Department base class
│   ├── orchestrator.py    # WorkflowOrchestrator
│   ├── artifact_manager.py# File-based artifact persistence
│   ├── memory.py          # In-memory context store
│   ├── llm.py             # LLM service (OpenRouter-compatible)
│   └── config.py          # Environment-based configuration
├── departments/           # Department implementations
│   ├── planner/
│   ├── product/
│   ├── architecture/
│   ├── engineering/
│   ├── quality/
│   └── delivery/
├── artifacts/             # Generated artifacts (auto-created)
│   ├── 01_planning/
│   ├── 02_requirements/
│   ├── 03_architecture/
│   ├── 04_engineering/
│   ├── 05_quality/
│   └── 06_delivery/
├── tests/                 # pytest unit tests
├── config/                # YAML configuration (future use)
├── docs/                  # Project documentation
├── prompts/               # Shared prompt registry (future use)
├── memory/                # Pipeline state persistence (future use)
├── main.py                # CLI entry point
├── requirements.txt       # Python dependencies
└── .env.example           # Environment variable template
```

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd AI-SDLC-MultiAgent

# Create a virtual environment
python -m venv .venv
.venv\Scripts\activate    # Windows
source .venv/bin/activate # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
copy .env.example .env    # Windows
# Edit .env with your OpenRouter API key
```

### Environment Variables

| Variable | Description |
|----------|-------------|
| `OPENROUTER_API_KEY` | Your OpenRouter API key |
| `OPENROUTER_BASE_URL` | OpenRouter API base URL |
| `MODEL_NAME` | LLM model name (e.g. `openai/gpt-4o`) |

## Usage

```bash
python main.py
```

You will be prompted:

```
Enter your software idea:
```

Type an idea such as:

```
Build a hotel booking application
```

The system will execute all 6 departments sequentially and generate artifacts in the `artifacts/` directory.

### Example Output

```
Project:  Build a hotel booking application
Status:   delivery
Artifacts:
  execution_plan: C:\...\artifacts\01_planning\execution_plan.md
  prd:            C:\...\artifacts\02_requirements\prd.md
  architecture:   C:\...\artifacts\03_architecture\architecture.md
  implementation: C:\...\artifacts\04_engineering\implementation.md
  test_plan:      C:\...\artifacts\05_quality\test_plan.md
  readme:         C:\...\artifacts\06_delivery\README.md
```

## Running Tests

```bash
pytest tests/ -v
```

## Key Design Decisions

- **No LangChain / CrewAI / AutoGen** — built on a custom, lightweight orchestration framework
- **Template Method Pattern** — `Department.execute()` defines the lifecycle; subclasses only override `generate()`
- **Immutable Project** — `Project` is a frozen dataclass; state changes produce new instances via `dataclasses.replace()`
- **Artifact-only communication** — departments never call each other directly; all data flows through validated artifacts
- **Configuration-driven** — workflow topology is defined in YAML-compatible dataclasses, not hard-coded in Python
- **OpenRouter-compatible** — works with OpenAI, Anthropic, Google, and any OpenRouter-supported provider

## Future Roadmap

- Parallel stage execution for independent departments
- Web dashboard for pipeline visualization
- Human-in-the-loop review checkpoints
- Database-backed persistence
- Multi-turn refinement with feedback loops
- Tool-using agents (git, shell, web search)
- CI/CD artifact export (GitHub Actions, Terraform)
- Model routing per department (different LLMs for different roles)

## License

MIT
