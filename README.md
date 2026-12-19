# trinity-skills

The **public community skills library** for [Trinity](https://github.com/Abilityai/trinity) agents — the default skills-library source a Trinity instance syncs out of the box.

Each skill is a directory under `skills/<name>/` with a `SKILL.md` carrying the library's frontmatter contract — the SKILL.md format is harness-portable, so the catalog uses a vendor-neutral layout declared in [`catalog.yaml`](catalog.yaml) (skills root, category enum, credential-provider registry) rather than any harness's dotfolder. Trinity instances sync this repo pinned to a release tag, surface it in the Skills tab, and inject assigned skills into agents. Every skill also works in a plain Claude Code session — copy its directory into your agent's `.claude/skills/`.

**Status: seeding.** The v1 catalog (22 skills across 5 categories) is being promoted in from its authoring sources. The first release tag (`v0.1.0`) will be cut when the seed lands — until a `v*` tag exists, instances cannot pin this repo as a source.

## Skills

<!-- INDEX:BEGIN -->
### agent-development

| Skill | Version | Origin | Description |
|---|---|---|---|
| `add-git-sync` | 1.4.1 | mirrored · abilities | Add git-as-state hooks to an agent — auto-commits on Stop, rebases on SessionStart, snapshots on PreCompact |
| `add-memory` | 1.1.1 | mirrored · abilities | Add a memory system to an agent — file awareness, knowledge graph, structured state, or multi-session tracking |
| `add-pipeline` | 1.11 | mirrored · abilities | Scaffold a Trinity-compatible long-running pipeline inside any agent — creates projects/&lt;slug&gt;/{project.md, pipeline.yaml, instances/} |
| `adjust-playbook` | 1.14.1 | mirrored · abilities | Modify an existing playbook based on conversation context or explicit instructions |
| `agent-fleet-analysis` | 3.1 | mirrored · abilities | Audit a stack of automations and agents in ANY form — n8n workflow exports, a described list of Zapier or Make automations, LangChain/CrewAI |
| `agent-fleet-migrate` | 1.5 | mirrored · abilities | Build the agents an agent-fleet-analysis work order calls for, and nothing else |
| `apply-view` | 1.1 | library | The Trinity-native merge of a target-view proposal for installs without a git review flow (ruling 7) — validate the proposal against the tar |
| `compile-view` | 1.1 | library | Compile a fleet's target view into a Trinity SystemManifest build artifact (build/<fleet>.system.yaml — Trinity's native format only, no inv |
| `create-playbook` | 2.23.1 | mirrored · abilities | Create a new skill or playbook |
| `reconcile-fleet` | 1.2 | library | The Architect's scheduled tick — fetch the fleet's target view at a sha, observe the live fleet over Trinity MCP (agents, kinds, library ski |
| `subscribe` | 1.2 | library | Connect a resident Architect (agent-builder on a customer instance, a Regent on the control plane) to the hosted Architect — print the exact |
| `validate-pipeline` | 1.3 | mirrored · abilities | Lint a pipeline.yaml — schema check, DAG acyclicity, referenced-skill existence, precondition kind registration |

### documents-and-data

| Skill | Version | Origin | Description |
|---|---|---|---|
| `document-extractor` | 1.1 | library | Extracts key information from documents (PDFs, images, text files) in a folder and creates structured markdown summaries with the same filen |
| `epub-chapter-extractor` | 1.1.2 | library | Extract all chapters from an EPUB file into separate markdown files |
| `file-indexer` | 1.1 | library | Generate a comprehensive file system index with directory tree, file sizes, and modification dates |

### project-management

| Skill | Version | Origin | Description |
|---|---|---|---|
| `autoplan` | 1.0 | mirrored · abilities | Analyze a skill issue before implementing — reads the affected SKILL.md, identifies what changes are needed and any risks |
| `backlog` | 1.1 | mirrored · abilities | Show current GitHub Issues backlog — what's in progress, what's next, priorities |
| `claim` | 1.0 | mirrored · abilities | Claim the next issue from the backlog — picks highest priority todo, moves it to in-progress |
| `close` | 1.0 | mirrored · abilities | Close the current issue without a git commit — adds summary comment and marks done |
| `commit` | 1.1 | mirrored · abilities | Commit changed skill files and close the in-progress issue — writes a traceability commit message referencing the issue number |
| `groom` | 1.0 | mirrored · abilities | Groom the backlog — tag untagged issues with skill:* labels, verify priorities, surface stale in-progress work |
| `project-init` | 2.1.1 | mirrored · abilities | On a Trinity instance with Projects (standard 3.0, §28–§37) — create a project on Trinity Projects with its kickoff kit (intent, charter wit |
| `project-intake` | 2.0.0 | mirrored · abilities | Headless intake primitive |
| `project-plan` | 2.1 | mirrored · abilities | Plan a managed project and keep the plan true per the project standard (PROJECT_STANDARD.md, or fleet/project-standard.md on an orchestrator |
| `project-reconcile` | 1.5.0 | mirrored · abilities | On a Trinity instance with Projects (standard 3.0, §28) there is no projection — the platform is a project's only home — so this skill says  |
| `project-status` | 2.0 | mirrored · abilities | Status for ONE managed project |
| `project-steward` | 2.1 | mirrored · abilities | On a Trinity instance with Projects (standard 3.0, §28–§37), stewards a project in the platform only |
| `project-task` | 2.0.0 | mirrored · abilities | On a Trinity instance with Projects (standard 3.0, §28–§37), creates a task in the platform project only — create_project_task with the §33  |
| `propose-improvements` | 1.1 | library | The standard procedure by which an agent researches its market and its own record, then proposes improvements for a human or superior agent  |
| `roadmap` | 1.0 | mirrored · abilities | Strategic view of the agent backlog — open issues grouped by skill, showing which areas have the most work |
| `sprint` | 1.0 | mirrored · abilities | Human-supervised development cycle — orchestrates roadmap → claim → autoplan → implement → commit for one skill issue |
| `work-loop` | 1.3 | mirrored · abilities | Autonomous work loop — pick one backlog issue, execute it, close it, exit |

### research-and-analysis

| Skill | Version | Origin | Description |
|---|---|---|---|
| `change-review` | 1.0 | library | Review one proposed code change against the request it answers and give one verdict with its reasons, answer first - the review level is set |
| `gemini-critic` | 1.4.1 | library | Ask Gemini's most powerful model for an independent second opinion - critique code with fresh eyes, evaluate an article, challenge a plan |
| `nevermined-catalog` | 1.1 | library | Discover and pay per call for external AI and data services from the Nevermined catalog (x402/MPP services — web search, scraping, enrichmen |
| `repo-velocity` | 1.5 | library | Measure the development speed / velocity / activity of any GitHub repository using objective metrics from the GitHub API — commits, lines ad |

### visual-communication

| Skill | Version | Origin | Description |
|---|---|---|---|
| `animated-explainer` | 1.27 | library | Build an animated, data-driven explainer film for a real system — a canvas film that renders live from the product's own data and cannot dri |
| `create-explanatory-image` | 1.2 | library | Generate explanatory diagrams and infographics that visually communicate concepts |
| `create-website` | 1.4 | mirrored · abilities | Scaffold a complete, self-contained Next.js 15 website with Tailwind CSS, TypeScript, and Vercel deployment |
| `explain-visually` | 1.1.2 | library | Explain a complex topic back to you with visuals - the right diagram for each facet (flowchart, timeline, sequence, schema/ER, state machine |
| `microsite` | 1.7.1 | library | Build a brand-locked, animated single-page microsite (locked to YOUR palette - the shipped tokens are a swappable default) - a self-containe |
| `nano-banana-image-generator` | 1.1.2 | library | Generate images using Google's Nano Banana 2 (Gemini 3.1 Flash Image) |
| `one-pager` | 1.2.2 | library | Generate a brand-locked, information-dense single-page PDF that lets a reader understand an entire topic - a company, a product, a project,  |
| `presentation` | 1.3 | library | Generate a brand-locked multi-slide presentation deck (16:9, 1920x1080) and assemble into a PDF |

### workspace

| Skill | Version | Origin | Description |
|---|---|---|---|
| `declare-schedules` | 1.1 | library | Reconcile this agent's repo template.yaml `schedules:` block against its live Trinity schedules so the repo declares exactly what runs - eve |
| `self-diagnostic` | 1.1 | library | Run self-diagnostics on the agent to verify skills, commands, agents, and dependencies are working |
| `skill-builder` | 1.1.1 | library | Expert guide for creating Claude Code skills |
| `update-dashboard` | 1.2 | library | Refresh an agent's business metrics in one pass — compute every metric declared in template.yaml metrics:, refresh dashboard.yaml, and recor |
| `update-status` | 1.1.1 | library | Keep the agent's STATUS.md current — its own judgment of what it is in the middle of (now, open loops, next), rewritten in place under a siz |
| `workspace-discipline` | 1.1 | library | Enforce workspace organization rules when creating files, writing documents, or generating assets |
<!-- INDEX:END -->

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) — the conventions (layout, naming, categories, versioning, credentials), the trust model (merged ≠ shipped: releases are tags), and the review bar. `tools/validate.py` is the executable form of the contract; CI runs it on every push and PR.

## License

[Apache-2.0](LICENSE)
