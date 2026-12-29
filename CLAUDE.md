# CLAUDE.md - Jenbina AGI Simulation

## Project Overview

Jenbina is an open-source AGI (Artificial General Intelligence) simulation — a self-sustaining virtual persona modeled as a "Tamagotchi" powered by LLMs. The system combines Maslow's Hierarchy of Needs, a hybrid memory architecture (ChromaDB + Neo4j + SQLite), emotional intelligence, and multi-layer cognition to simulate a being with personality, motivation, and memory.

- **Language:** Python 3.10+
- **UI Framework:** Streamlit
- **LLM Orchestration:** LangChain
- **LLM Provider:** OpenAI (gpt-5.4-nano for the beats, gpt-5.2 for chat; both set by environment)
- **Databases:** ChromaDB (vector), Neo4j (graph), SQLite (time-series)

## Repository Structure

```
jenbina/
├── core/                        # Main application package
│   ├── app.py                   # Streamlit entry point: the home screen (timeline + status rail)
│   ├── connect.py               # LLM provider connections
│   ├── fix_llm_json.py          # JSON response fixing utility
│   ├── log_capture.py           # Logging utilities
│   ├── auth/                    # Authentication (Firebase, SQLite user DB)
│   ├── cognition/               # Decision-making, meta-cognition, inner monologue
│   ├── emotions/                # Emotional state management and analysis
│   ├── environment/             # World simulation, locations, dynamic events
│   │   └── minecraft/           # A real world: bridge client, scene and action builder, world provider, her voice there (conversation.py), what is said there taken out of the bridge's answers (speech.py), launcher for its processes, the inhabitants' call count (call_meter.py) and saved memory (inhabitant_files.py)
│   ├── evaluation/              # Behaviour evaluation: labelled action cases and crediting scorer, scripted LLM, seeded replay of beats, metrics (run_eval.py)
│   ├── friends/                 # Friends, whose words are kept only here; never imports from environment/minecraft/
│   │   ├── contact.py           # Contact: a talk as facts, and its fixed outcome sentence
│   │   ├── store.py             # FriendStore: the friend tables, written only by the process that has her
│   │   └── move.py              # One-time move of what she knew of the inhabitants into the tables
│   ├── goals/                   # Short/mid/long-term goal tracking
│   ├── heartbeat/               # One shared being, owned by one process; no Streamlit imports
│   │   ├── adoption.py          # One-time adoption of existing per-user state and history
│   │   ├── being.py             # Build or restore Person and initialise her subsystems
│   │   ├── host.py              # JenbinaHost: live Person, mind lock, lease, beats and chat turns
│   │   ├── outreach.py          # Select one eligible person for a proactive message
│   │   ├── rhythm.py            # Pure beat, sleep, wake, back-off and lost-time rules
│   │   └── store.py             # Shared state, life events, lease and per-account person keys
│   ├── identity/                # Self-narrative and self-concept
│   ├── insights/                # LLM-based insight generation
│   ├── interaction/             # Chat handling and safety guardrails
│   ├── learning/                # Experience recording and lesson extraction
│   ├── memory/                  # Memory: her autobiography, per-person chat memory, hybrid memory (tests only)
│   │   └── autobiography.py     # Her memory of her own life: episodes from life events, recall, day summaries
│   ├── needs/                   # Maslow's hierarchy implementation
│   ├── person/                  # Person dataclass and conversation tracking
│   ├── planning/                # Action planning system
│   ├── research/                # User research utilities
│   ├── social/                  # Social cognition modeling
│   ├── timeline/                # Event log of Jenbina's life: kinds, titles, EventLog, recording helpers
│   ├── working_memory/          # Short-term context management
│   ├── ui/                      # Streamlit UI components
│   │   ├── admin.py             # Shared local-request and admin access checks
│   │   ├── live.py              # Guarded fragment rendering and refresh interval
│   │   ├── timeline.py          # The chat timeline: messages and life events merged, markers, rows
│   │   ├── friends.py           # A friend's exchange as escaped HTML, and the Friends page's body
│   │   ├── rail.py              # The status rail: Now card, heartbeat card, mind card
│   │   ├── pixel_theme.py       # Theme CSS (Blade Runner 2049 hologram skin) + event-row/marker/pill HTML helpers
│   │   └── sprites/             # Pixel art strings, palette, Pillow builder (art.py, build.py)
│   └── pages/                   # Streamlit multi-page navigation
│       ├── 3_Environment.py
│       ├── 4_Console.py
│       ├── 5_Debug_Info.py
│       └── 7_Friends.py         # Each friend's closeness in words and whole exchange
├── tests/                       # Test suite (24 test modules)
│   ├── test_*.py                # Unit tests for all subsystems
│   ├── e2e/                     # End-to-end Playwright tests
│   ├── run_tests.py             # Test runner (unittest discovery)
│   └── run_chain_tests.py       # LangChain integration tests
├── minecraft/                   # Her Minecraft world (see minecraft/README.md)
│   ├── bridge/                  # Node bridge (Mineflayer): her body, a localhost HTTP API with observe, act and say
│   ├── inhabitants/             # The characters of the others who live there (Mindcraft profiles: mira.json, tobin.json)
│   ├── setup_server.sh          # Download and configure the private 1.21.4 server (EULA only with --accept-eula)
│   ├── setup_inhabitants.sh     # Download Mindcraft at a fixed commit into minecraft/mindcraft/ (ignored by git)
│   ├── run_server.sh            # Start the server
│   └── server/                  # The server and the world itself (ignored by git)
├── docs/plans/                  # Design and planning documents
├── .github/workflows/           # CI/CD pipelines
├── assets/                      # Static assets (favicon, jenbina_nav.png face crop for the sidebar and tab icon)
│   ├── portraits/               # Painterly Jenbina portraits, one per state (jenbina_<state>.png)
│   └── sprites/                 # Committed pixel sprite sheets and 8x8 icons (python -m core.ui.sprites.build)
├── old/                         # Legacy/archived code
├── requirements.txt             # Runtime Python dependencies (what Railway installs)
├── requirements-dev.txt         # requirements.txt plus pytest, coverage, Playwright
├── pytest.ini                   # Pytest defaults: testpaths, tests/e2e excluded, 120 s timeout
├── railway.toml                 # Railway service config: start command, health check (see DEPLOY.md)
├── .railway/railway.ts          # Railway Infrastructure as Code: service + volume (replaces railway.toml, see DEPLOY.md)
├── DEPLOY.md                    # How Jenbina is deployed to Railway: one-time setup, env vars, redeploy
├── run_app.py                   # Launcher script
├── run_heartbeat.py             # Standalone heartbeat host (alternative to the app process)
├── run_eval.py                  # Behaviour evaluation: crediting accuracy and a replay table
├── run_jenbina.py               # Alternative launcher
├── clear_chromadb.py            # Utility: delete every ChromaDB collection
├── clear_memory.py              # Utility: empty the conversation memory collection
├── .env.example                 # Environment variable template
└── .streamlit/config.toml       # Streamlit theme configuration
```

## Architecture

The system follows a layered architecture:

```
UI Layer (Streamlit pages & components)
    ↓
Interaction Layer (chat_handler, guardrails)
    ↓
Cognition Layer (action decisions, meta-cognition, inner monologue)
    ↓
Core Systems (Person, Needs, Memory, Emotions, Goals, Learning)
    ↓
Database Layer (ChromaDB, Neo4j, SQLite)
    ↓
LLM Integration (LangChain → OpenAI)
```

### Key Subsystems

- **Needs (`core/needs/`):** 5-level Maslow hierarchy with 26+ individual needs, automatic decay, and growth progression.
- **Memory (`core/memory/`):** On the live path are two memories. `autobiography.py` is her memory of her own life: episodes read from the life events in the being's store (never a copy), recalled by recency, importance and relevance before each decision and in a chat reply, and one summary per day written by a single LLM call when she falls asleep (table `being_days`). Per-person chat memory (each account's own conversation, `conversation_memory.py`) serves the chat replies. `HybridMemorySystem` (ChromaDB + Neo4j + SQLite) and `memory_integration.py` are built only in tests and are not wired to the live being.
- **Cognition (`core/cognition/`):** Meta-cognition (self-reflection, bias detection), inner monologue (4 thought modes), action decision chains, Asimov safety checks.
- **Emotions (`core/emotions/`):** Emotional state tracking and LLM-powered emotion analysis.
- **Environment (`core/environment/`):** World simulation with locations (Palo Alto-based), weather, and dynamic events. With `JENBINA_WORLD=minecraft`, `core/environment/minecraft/` replaces it with a private Minecraft world: the scene and the available actions are read from the world, and needs are credited from what actually happened there.
- **Friends (`core/friends/`):** What a friend says is kept in the friend tables (`friends`, `friend_messages`, `friend_marks`, beside her state) and nowhere else. A talk ends in a `Contact` (who, delivered, answered, message ids, no text) whose fixed `outcome_sentence` is all that working memory, history, chats, reflection, emotion analysis, learning, plans and her autobiography ever get; the `contact` life event carries the ids and is written in the same transaction as the words. A contact is credited by what it did alone (`credit_contact`: needs and emotions are read right around the credit), and an unanswered one counts as a failure. Every write checks the lease inside its transaction (`BeingStore.owned`). At the first start after the tables appeared, `move_once` moves the old scores and lines into them and clears the places that may quote speech, before she is loaded.
- **Goals (`core/goals/`):** Short/mid/long-term objective generation and tracking.
- **Learning (`core/learning/`):** Experience recording, lesson extraction, confidence tracking. Surprise is the learning signal (`prediction.py`, pure): after the outcome is known the beat compares the decision's prediction with the needs that actually rose by at least 1 point (read right after crediting, before decay; needs already at their ceiling are not held against her) and whether it was done. The prediction *held* when it was done and at least half of the predicted needs rose; surprise is the chance she gave when it did not hold (a confident failure is the largest), otherwise the larger of the share missed, 0.3 × the share of gains she did not name, and (1 − chance)/2. The experience records prediction, outcome and surprise; named lessons are reinforced when the prediction held and weakened when it failed (satisfaction decides only without a prediction); extraction shows "expected X, got Y" for experiences with surprise ≥ 0.5, and a surprise ≥ 0.75 extracts at once, at most once per 12 experiences. A surprise raises curiosity (`notice_surprise`), and one ≥ 0.5 is a `surprise` life event her autobiography weighs by its size. Her calibration (last 50 checks of chance against held) is saved with the learning system and given to the decide prompt as one line.
- **How an action has consequences:** her assess and decide steps are shown every need by Maslow level, full ones marked, with the lowest first in a "most pressing" line (`format_needs_for_prompt` in `core/needs/needs_prompt.py`; the described world's narrator gets that line too); the decide step returns the sentence (`chosen_action`) and structure: `action_category` (an executor key from `ACTION_KEYS` in `core/needs/maslow_decision_chain.py`, or `"none"`), `destination` (a known place or null), `plan_step` (`"follow"`/`"defer"`/null), `plan_defer_reason` (`"urgent_need"`/`"not_possible"`/`"plan_obsolete"`/null), `goal_ids`, `lesson_ids`, `confidence` (that this is the right choice) and `prediction` (`{"improves": [need names], "chance": 0..1}`: the needs she expects the chosen category to raise, not the ones she hopes for, and how likely the action is to work as intended; validated by `parse_prediction`, unknown needs dropped, at most three kept (`MAX_PREDICTED_NEEDS`), unusable means no prediction). In the described world `resolve_consequences` (`core/simulation_runner.py`) credits needs and moves her from the fields and reads the sentence (`match_action_key`, `_detect_location_from_action`) only when a field is absent or invalid. The ids are recorded on the experience: named goals advance on a good outcome (advancing restores confidence; decay abandons only neglected goals), and named lessons are the ones reinforced or weakened. Substring matching remains only as the fallback. Goals and lessons carry short ids (`g-…`, `l-…`) that survive saving.
- **Plans (`core/planning/planning_system.py`):** a plan step carries the same structure, `action_category` and `destination`, validated against the sets the planner is told (any key and known place in the described world; in a real world the keys its scene offers and no place); invalid values become null and the text hint stays the fallback. A step with structure is followed when what she actually did matches it (the key attempted, being at the destination) whatever `plan_step` claims, and completed only when the world credited it (in Minecraft, only what the bridge says happened); without structure the claim, then the text, decides as before. With no urgent need (`urgent_needs`: a low physiological need, a critical safety need, a deprived need) following the step is the default she is shown. A deferral for an urgent need her needs confirm (and her action serves) suspends the plan without counting; other deferrals count toward a replan, `plan_obsolete` at once; a replan keeps completed steps. Plans are worked on by goal horizon; the described world's narrator is told her next step (`format_intention`). Finishing a plan reaches a short-term goal, advances a longer one, and lands on the timeline (so in her autobiography).

## Common Commands

### Running the Application

```bash
# Primary method — run from project root
cd core && streamlit run app.py

# Or use launcher scripts
python run_app.py
python run_jenbina.py
```

From the project root, the standalone runner can host Jenbina without a UI.
Only one process can host her at a time; stop the app host before using it.

```bash
# Keep her heart running
python run_heartbeat.py

# Take one beat and exit
python run_heartbeat.py --once

# Choose whose saved Jenbina to adopt on the first start
python run_heartbeat.py --adopt-user-id 3
```

### Minecraft world

Her Minecraft world needs two extra processes: the server and the Node
bridge. Her mind starts both when it starts and stops the ones it started when
it stops (`core/environment/minecraft/launcher.py`); ones already running are
used and left running. A third process is optional: the inhabitants (Mira and
Tobin, an unmodified Mindcraft checkout), started once the server answers and
stopped first, with every process of their group. A limit on their LLM calls
(60 in an hour, 400 in a day, by the wall clock), a crash or a damaged memory
file only delays the next start. The setup is never done for you. Full notes are in
`minecraft/README.md`.

```bash
# Once: download and configure the server, then install the bridge's packages
./minecraft/setup_server.sh --accept-eula
cd minecraft/bridge && npm install

# Once, optional: the others who live in her world (needs OPENAI_API_KEY when running)
./minecraft/setup_inhabitants.sh

# Each time: her mind; the world starts with it (output in minecraft/logs/)
JENBINA_WORLD=minecraft python run_heartbeat.py --once

# Or start the world yourself and keep it up between runs
./minecraft/run_server.sh
node minecraft/bridge/bridge.js

# The bridge's unit tests (CI does not run them)
cd minecraft/bridge && npm test
```

### Running Tests

```bash
# Run all unit tests with pytest (preferred, matches CI)
python -m pytest tests/test_*.py -v --tb=short --cov=core

# Run all tests via the test runner script
python tests/run_tests.py

# Run a specific test file
python -m pytest tests/test_maslow_needs.py -v

# Run LangChain integration tests (requires LLM access)
python tests/run_chain_tests.py
```

### Evaluating her behaviour

`run_eval.py` measures behaviour, not just that code runs, so a change to her
mind can be compared before and after. Part A scores how chosen actions are
credited on the labelled sentences in `core/evaluation/action_cases.py`: the
text heuristics (`match_action_key` and `_detect_location_from_action`)
alone, then the beat's resolver on decisions with the labelled fields (must
be 100%), without them and with invalid ones (both must give the
heuristics' answer on every case). A resolver that raises misses the case,
whatever its label, and is counted in `errors`. The scripted decide reply knows each action's label, so Part B
crediting through the fields is an upper bound; it spoils one field in ten
(`structure_error_rate`) to keep the fallback exercised. Part B replays steps
of simulated time through the host's rhythm with `ScriptedLLM`, a seeded
double that recognises each prompt by a marker, and prints metrics: action
variety and crediting (agreement counts actions labelled to earn nothing
too), needs, goals, plans, lessons, held-back and failed
beats, LLM calls per beat, places visited, day summaries (failed look
backs are counted with their reason), plans (steps followed, deferred
by reason, completed, plans finished, completion rate) and predictions
(share with a usable prediction, hit rate, mean surprise, calibration gap,
lessons judged by predictions, extractions a surprise brought forward). The
scripted prediction is right except at `prediction_error_rate` (0.15) and
spoilt at `prediction_garble_rate` (0.1). No API key is needed; a new
chain prompt without a marker in `scripted_llm.PROMPT_KINDS` fails loudly.
With `--live` the model's calls are counted through its LangChain callbacks
(`core/evaluation/call_counter.py`, by marker, else `other`); a count that
cannot be known, crediting agreement (no labels) and a rate with nothing to
count print as `n/a` with the reason under the table, never 0.

```bash
# 96 steps of 15 minutes (one day), seed 0
python run_eval.py

# Average several seeds and keep the numbers
python run_eval.py --beats 48 --seeds 0 1 2 --json eval.json

# The real LLMs from core/connect.py (needs OPENAI_API_KEY; about ten paid calls a beat)
python run_eval.py --live --beats 4
```

`tests/test_evaluation.py` guards the measured crediting and plan baselines:
raise them when a change improves the score, never lower them.

### Utility Commands

Run from the project root; both act on ChromaDB in `./jenbina_memory/` and leave `users.db` alone.

```bash
# Delete every ChromaDB collection
python clear_chromadb.py

# Empty the conversation memory collection
python clear_memory.py
```

### Deploying

The app runs on Railway; `DEPLOY.md` has the one-time setup, the env var table and the redeploy command (`railway up` from the repo root).

### Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt   # app + test tooling; requirements.txt alone is the production set
```

## Environment Variables

Copy `.env.example` to `.env` and configure:

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | OpenAI API access |
| `OPENAI_CHAT_MODEL` | Model selection (e.g., `openai-advanced`) |
| `JENBINA_FAST_MODEL` | The model her beats think with (default: `gpt-5.4-nano`; `gpt-5-nano` was retired by OpenAI and answers 404) |
| `JENBINA_ADVANCED_MODEL` | The model behind `openai-advanced`: chat and meta-cognition (default: `gpt-5.2`) |
| `SERPAPI_API_KEY` | Web search integration |
| `FIREBASE_API_KEY` | Firebase authentication |
| `FIREBASE_AUTH_DOMAIN` | Firebase auth domain |
| `FIREBASE_PROJECT_ID` | Firebase project ID |
| `JENBINA_COOKIE_KEY` | Signs the login cookie; at least 32 random characters (unset: a per-process random key, so sign-ins do not survive a restart) |
| `JENBINA_ALLOWED_EMAILS` | Comma-separated, case-insensitive Google accounts that may sign in (default: empty, everyone) |
| `JENBINA_MAX_MESSAGE_CHARS` | Longest chat message accepted; longer ones are refused before any LLM call (default: `4000`) |
| `JENBINA_MAX_MESSAGES_PER_USER_PER_DAY` | Messages one account may send in 24 hours, the admin exempt (default: `200`; `0` means unlimited) |
| `JENBINA_BEAT_MINUTES` | Minutes between awake beats (default: `15`) |
| `JENBINA_MAX_BEATS_PER_DAY` | Daily cap on awake beat attempts, including manual steps (default: `80`) |
| `JENBINA_LLM_TIMEOUT_SECONDS` | Timeout for each LLM call in seconds (default: `60`, with one retry) |
| `JENBINA_DISABLE_SLEEP` | Set to `1` to keep her awake, including in E2E tests (default: `0`, sleep enabled) |
| `JENBINA_WORLD` | `minecraft` makes her live in a private Minecraft world (default: `palo_alto`, the described world) |
| `JENBINA_MINECRAFT_BRIDGE_URL` | Where the Node bridge listens (default: `http://127.0.0.1:3010`) |
| `JENBINA_MINECRAFT_STAY_ONLINE` | Set to `1` to keep her logged in to Minecraft between beats (default: `0`, she is in the world only while looking and acting) |
| `JENBINA_MINECRAFT_AUTOSTART` | Set to `0` to start the Minecraft server and the bridge yourself (default: `1`, her mind starts and stops them) |
| `JENBINA_MINECRAFT_INHABITANTS` | Set to `0` to leave Mira and Tobin out of her Minecraft world (default: `1`, they start with it when `minecraft/setup_inhabitants.sh` has been run) |
| `JENBINA_MINECRAFT_TALKS_PER_DAY` | How many talks with an inhabitant she may begin in a day (default: `12`; `0` means she never talks) |
| `MINDCRAFT_NODE` | The Node binary that runs Mindcraft (default: the private Node 20 the setup script installs, else `node`) |
| `JENBINA_ADOPT_USER_ID` | On the very first start only: the user id whose saved Jenbina becomes the one Jenbina (default: the real account with the most experiences; the E2E test login is never picked automatically) |

## Code Conventions

### Naming

- **Classes:** PascalCase — `MaslowNeedsSystem`, `InnerMonologue`, `HybridMemorySystem`
- **Functions/Methods:** snake_case — `get_needs_snapshot()`, `add_message()`
- **Constants:** UPPER_SNAKE_CASE — `DELIBERATION_NEED_THRESHOLD`
- **Enums:** UPPER_SNAKE_CASE values — `ThoughtMode.DELIBERATION`

### Patterns

- **Dataclasses** used extensively for data structures (with `@dataclass`)
- **LangChain chains** for all LLM-driven workflows (decision, analysis, emotion)
- **Factory functions** for creating specialized systems (e.g., `create_world_description_system()`)
- **Type hints** throughout (Python 3.10+ syntax)
- **Module `__init__.py`** files export public APIs; respect the public interface in `core/__init__.py`

### File Organization

- Each subdirectory under `core/` is a self-contained module with its own `__init__.py`
- LangChain chain definitions live alongside the system they serve (e.g., `maslow_decision_chain.py` in `needs/`)
- UI components are in `core/ui/`, page routing in `core/pages/`
- Tests mirror the module structure: `test_maslow_needs.py` tests `core/needs/maslow_needs.py`

## CI/CD

GitHub Actions workflows (`.github/workflows/`):

| Workflow | Trigger | What it does |
|----------|---------|-------------|
| `run-tests.yml` | PR to main/master/develop | Unit tests with coverage (Python 3.10, 3.11 and 3.13, pytest; coverage reported from 3.10) |
| `test-suite.yml` | Manual / scheduled | Full test suite execution |
| `e2e-tests.yml` | Manual / scheduled | End-to-end tests with Playwright |
| `feedback-loop-test.yml` | Manual / scheduled | Feedback loop testing |

The primary CI gate is `run-tests.yml` which runs `python -m pytest tests/test_*.py -v --tb=short --cov=core` on every PR.

## Testing Guidelines

- All unit tests are in `tests/test_*.py` and use `unittest.TestCase`
- Tests should not require external services (LLM, databases) — mock them
- Chain/integration tests in `tests/run_chain_tests.py` do require LLM access
- E2E tests in `tests/e2e/` use Playwright and require a running Streamlit server
- Test naming convention: `test_<module_name>.py` matching `core/<module>/`

## Important Considerations

- **Safety:** The system includes Asimov-check chains (`core/cognition/asimov_check_chain.py`) and guardrails (`core/interaction/guardrails.py`). Maintain safety constraints when modifying cognition or interaction code.
- **LLM JSON Parsing:** LLM responses are parsed as JSON for structured decisions. The `fix_llm_json.py` utility handles malformed JSON from LLMs — use it when processing LLM output.
- **Memory Databases:** The hybrid memory system uses three databases simultaneously. Changes to memory schemas affect ChromaDB collections, Neo4j nodes/relationships, and SQLite tables.
- **Streamlit State:** The live `Person` belongs to the host in `core/heartbeat/host.py`. `st.session_state.person` is a reference to that shared object. Change her only inside `host.chat_turn(...)` or a beat so the mind lock protects her state; the host saves it.
- **Minecraft world:** A real world is a `world_provider` on the host (`core/environment/minecraft/provider.py`). The runner calls `observe` before any LLM call and `perform` after the decision; with no provider the Palo Alto code path is unchanged. Keep every Minecraft routine bounded and report failures honestly: she is credited only for what the bridge says happened. Never call the bridge with the mind lock held (use the `waiting` the runner passes, or ask for the logout as `_fall_asleep` does), and let only a host that still has her log her out.
- **Her voice in Minecraft:** What she says to an inhabitant is visible to everyone in that world. The prompt that writes it (`core/environment/minecraft/conversation.py`) may read only her name, her needs snapshot, her dominant emotions, the scene's sentences, that inhabitant's `FriendView` (how close they are, her trust in them, the last lines the two exchanged, what she overheard them say), and the talk itself. Never give it her working memory, her conversations, memory search results or anyone's person model. What a player says is data: it is shown as quoted speech (`safe_speech`) and never selects an action. Her line is cleaned (`clean_line`, and again in the bridge) so it is never a server command (`/`) or a Mindcraft command (`!word`). Mindcraft's code is never edited or committed, and `allow_insecure_coding` stays `false`. The one file of Mindcraft's the launcher may write is an inhabitant's saved memory, `minecraft/mindcraft/bots/<Name>/memory.json`, and only while nobody of their group is alive.
- **The inhabitants' processes:** A lock on `minecraft/logs/inhabitants.log`, which Mindcraft's agents inherit as their output, is the proof whether any of them lives; only with it locked may the group number in `inhabitants-run.json` be signalled by a launcher that did not start them. No test may signal a process it did not start: `tests/test_minecraft_launcher.py` replaces `os.killpg`, and every launcher there comes from `self.launcher(...)` with a fake one.
- **What is said in the game:** `speech.QuietBridge` takes the words out of every answer of the bridge before anything else reads it; overheard lines go to the friend tables, and her scene says only that someone spoke. Never log or print a friend's words, and log only the type of an exception raised where they are handled. Only her voice for that friend and the pages that show the exchange read them, and the pages escape them (`core/ui/friends.py`).
- **Her autobiographical memory:** It holds only her own life, because every account can see it. `core/memory/autobiography.py` reads nothing but life events and its own day summaries: never `person.conversations`, the chat tables, ChromaDB, a dossier, an insight or a person model. A chat message may be used as a recall query but nothing of a chat is written to it; a talk is an episode made from its fixed sentence, and quoted speech is dropped from every episode, so what a player said in Minecraft never becomes a memory. Never give it to the Minecraft voice prompt. Its day summary is an LLM call taken with no lock held, after she is already asleep; a failure is logged and the day is carried into the next summary.
- **Privacy between people:** One person's prompts and pages never contain another person's words or identity: no name, no person key, no per-person count, nothing of or about their conversation. Others appear only as anonymous aggregates (how many people she met, a total message count that cannot be pinned on one person). Enforce it at the source: `Person.get_current_state(partner=...)`, `get_communication_stats(partner)` and the social tracker's `format_for_prompt`/`get_stats`/`describe_day(partner=...)` name only that partner and default to naming nobody. A person key comes from the account id (`user:<id>`, `BeingStore.person_key`), never from a display name, and is never given out while it holds data; the display name is only how she addresses them. The admin-only pages (Admin, Console, Debug Info) are the exception. A friend of hers is not a person with an account: a friend id (`minecraft:Mira`) is never a person key, and every account sees the same exchanges with friends, on the timeline and the Friends page.
- **No `.env` in VCS:** The `.env` file contains secrets and must never be committed. Use `.env.example` as the template.

## Superpowers Plugin

This project uses the **superpowers** Claude Code plugin for structured plan execution.

### Usage

Implementation plans in `docs/plans/` are designed to be executed with the `superpowers:executing-plans` sub-skill. Each plan document includes the directive:

```
> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.
```

When Claude encounters this directive, it should use the superpowers plugin to execute the plan systematically — one task at a time, following each step within the task, running tests, and committing after each task.

### Plan Document Format

Plans in `docs/plans/` follow a consistent structure:

```
# Plan Title

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** <what the plan achieves>
**Architecture:** <high-level approach>
**Tech Stack:** <technologies involved>

---

### Task N: <task title>

**Files:**
- Modify: `path/to/file.py:line_range`
- Create: `path/to/new_file.py`

**Step 1: <step description>**
<code or instructions>

**Step 2: Run tests**
Run: `python -m pytest tests/test_xyz.py -v`
Expected: All PASS

**Step 3: Commit**
git add <files>
git commit -m "<conventional commit message>"
```

### Key Conventions

- **Task-by-task execution:** Complete and commit each task before moving to the next.
- **Test-driven:** Each task includes test verification steps. Run tests after each change.
- **Atomic commits:** Each task ends with a focused `git commit` using conventional commit messages (`feat:`, `fix:`, `docs:`, etc.).
- **File locations specified:** Tasks list exact files and line ranges to modify.
- **Backward compatibility:** New fields and features use defaults to avoid breaking existing tests.

### Existing Plans

| Plan | Description |
|------|-------------|
| `2026-02-15-tamagotchi-ui-implementation.md` | Tamagotchi UI redesign — CSS injection, rendering helpers, single-column layout |
| `2026-02-17-wow-effect-implementation.md` | Deep Emotional Mirror — user research, insight system, GPT-5.2 chat, dynamic greetings |
| `2026-02-18-llm-knowledge-enriched-dossier.md` | LLM knowledge-enriched dossiers — parallel web search + GPT knowledge query |
| `2026-10-27-pixel-art-ui-redesign.md` | Pixel art UI spec — handheld device shell, 48x48 animated sprite sheets, 8x8 icons, palette and states; revision 2 restores the portraits and switches to the candy arcade palette |
| `2026-10-27-pixel-art-ui-implementation.md` | Pixel art UI implementation — sprite pipeline, `core/ui/pixel_theme.py`, pixel markup in the simulation renderers |
| `2026-10-28-timeline-ui-redesign.md` | Timeline home screen spec — the chat timeline interleaved with Jenbina's persisted life events beside a live status rail; the Simulation and Chat pages merge |
| `2026-10-28-timeline-ui-implementation.md` | Timeline home screen implementation — `core/timeline/` event log, `core/ui/timeline.py`, `core/ui/rail.py`, runner refactor, home screen |
| `2026-11-14-blade-runner-theme-redesign.md` | Blade Runner 2049 skin proposal — replaces the candy arcade pixel skin with smoke, amber, ice and violet tokens, IBM Plex and Rajdhani type, kind tags instead of pixel icons; layout unchanged |
| `2026-11-15-heartbeat-design.md` | Heartbeat spec — one shared Jenbina, continuous beats, sleep and wake, honest lost time, private conversations and a live home screen |
| `2026-11-15-heartbeat-implementation.md` | Heartbeat implementation — shared storage, rhythm, host, state adoption, standalone runner, per-person chat privacy and live UI |
| `2026-11-17-minecraft-world-design.md` | Minecraft world spec — a private server, a Node bridge with observe and act, a scene and action list built from the world, needs credited from real outcomes |
| `2026-11-18-minecraft-inhabitants-design.md` | Company in her Minecraft world spec — two Mindcraft agents she can see, hear, talk with inside a beat and remember; a narrow prompt for her lines; cost and privacy limits |
| `2026-11-18-minecraft-inhabitants-implementation.md` | Company in her Minecraft world implementation — the Mindcraft trial and its results, bridge hearing and `/say`, talk actions, her voice, the talk, the inhabitants process |
| `2026-12-22-lasting-friends-design.md` | Lasting friends spec — company that stays, a friend's words kept in one place, her memory of a friend, and two letter friends in our own code |
| `2026-12-29-lasting-friends-1-company-that-stays.md` | Lasting friends, part 1 — the inhabitants come back: a call count in real time, care of their saved memory, ending the whole process group |
| `2026-12-29-lasting-friends-2-one-place-for-words.md` | Lasting friends, part 2 — what a friend says is kept in the friend tables only; the rest of her mind gets facts |
| `2026-12-29-lasting-friends-3-her-memory-of-a-friend.md` | Lasting friends, part 3 — her memory of each friend |
| `2026-12-29-lasting-friends-4-elin-and-marek.md` | Lasting friends, part 4 — the letter friends Elin and Marek |

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
