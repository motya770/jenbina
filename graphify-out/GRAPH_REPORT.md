# Graph Report - objective-shirley  (2026-12-21)

## Corpus Check
- 234 files · ~585,361 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 5618 nodes · 12929 edges · 231 communities (190 shown, 41 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 701 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5c227caa`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- InnerMonologueSystem
- _make_mock_llm
- WorldLauncher
- CLAUDE.md Project Instructions
- Design
- MetaCognitiveSystem
- .ready
- Conversation
- PaloAltoLocationSystem
- SocialCognitionSystem
- shared_init.py
- call_counter.py
- Design
- InsightSystem
- load_limits
- Autobiography
- TestPerson
- choose_outreach_target
- CuriositySystem
- TestTalk
- TestLearningSystem
- SelfNarrativeSystem
- generate_return_greeting
- evaluation/__init__.py
- make_experience
- MinecraftBridge
- DynamicEventsSystem
- StreamCapture
- BeingStore
- get_llm
- simulation_runner.py
- chat_handler.py
- make_mock_llm
- PlanningSystem
- RhythmConfig
- TestEmotion
- TestMemoryIntegration
- TestLearningFromSurprise
- create_action_decision_chain
- LearningSystem
- WorkingMemorySystem
- actions.js
- EventLog
- Any
- TestSocialInteractionTracker
- TestEmotionSystem
- make_goal
- Goal
- Any
- ScriptedLLM
- handle_chat_interaction
- TestLegacyNeed
- PlanStep
- TestLesson
- EmotionSystem
- HostCase
- test_plan_commitment.py
- TestHybridMemorySystem
- MinecraftWorld
- UserDatabase
- compute_metrics
- JenbinaHost
- generate_first_greeting
- TestRecording
- WorldState
- build.py
- pytest
- WeatherData
- bridge/package.json
- FirebaseAuth
- fresh
- Deep Emotional Mirror Implementation Plan
- Plan
- with
- make_owner_id
- File Structure
- TestMaslowNeedsSystem
- File Structure
- EnvironmentSimulator
- steps
- pixel_theme.py
- Person
- scene.py
- .run_iteration
- Jenbina's Minecraft world
- TestOwnership
- build_scene
- test_timeline.py
- .update_all
- average
- .manager
- Lesson
- Inhabitants: someone to talk to in her Minecraft world
- test_evaluation.py
- MaslowNeedsSystem
- voice_prompt
- test_type
- replay.py
- bridge.js
- SocialInteractionTracker
- adoption.py
- TestRunnerInMinecraft
- rail.py
- TestBeatWithCompany
- test_pixel_ui.py
- StatusRail
- Step
- .from_dict
- steps
- words.js
- test_autobiography.py
- Design
- recent_conversation_window
- WorkingMemoryItem
- ChatTurn
- Jenbina Blob Character
- TestStateAndEvents
- main
- observe.js
- _invoke_and_parse
- Blade Runner 2049 Theme Redesign
- fix_llm_json
- TestMalformedStepTexts
- init_session_state
- File Structure
- Calibration
- make_plan
- TestHostLooksBack
- SocialInteraction
- art.py
- _manager
- core/__init__.py
- _plan_fixture
- TestPeople
- test_goal_system.py
- two_people
- streamlit_server
- TestUiExports
- timeline.py
- Review Focus
- say.test.js
- TestConversation
- TestPerform
- TestCheckInjectionBlock
- Experience
- Deploying Jenbina to Railway
- hunt.test.js
- TestProfiles
- Design
- world.py
- render_sheet
- TestHostLeavesTheWorld
- heartbeat/__init__.py
- test_social_interaction_tracker.py
- test_live.py
- ChromaMemoryManager
- .waiting
- Emotion
- TestResolveAction
- TestScriptedLLM
- PersonModel
- session.test.js
- test_working_memory.py
- TestEvents
- test_sprites.py
- SimpleEmbeddings
- run_server.sh
- setup_server.sh
- TestHostStartsAndStopsTheWorld
- Situation
- compose
- os
- build_person
- TestTalkingDuringAMoment
- HybridMemorySystem
- setup_inhabitants.sh
- The design
- TestUserCRUD
- history_context
- GoalSystem
- MemoryEvent
- plan_evidence
- Minecraft world: Jenbina lives in a real place
- TestChainEdgeCases
- test_prediction.py
- TestPredictionInTheBeat
- WorldUnavailable
- TestMessages
- make_needs
- .from_dict
- Inner Life Surfacing via Prompt Engineering
- display_jenbina_image
- _streamlit
- TestMemoryEvent
- TestStructuredDecision
- TestPersonState
- .add_conversation
- world_from_env
- build_search_query
- Any
- _build_subsystem_context
- TestTheScriptOpensThePersistentStore
- TestFocusNoise
- TestBufferCapacity
- TestAdoption
- holds_key
- TestCookieKey
- dependencies
- TestPromptTemplates
- TestAdminOnlyPages
- TestResearchUser
- _StatusSink
- Working Memory Design
- TestSafetyGate
- .from_dict
- .add_note
- railway.ts
- TestSelfReflectionInTheAssessment
- .test_store_memory
- .test_get_temporal_memories
- .test_get_needs_history
- .test_get_memory_stats
- .test_error_handling
- ref_node_assert

## God Nodes (most connected - your core abstractions)
1. `Person` - 207 edges
2. `GoalSystem` - 104 edges
3. `PlanningSystem` - 87 edges
4. `MaslowNeedsSystem` - 86 edges
5. `WorkingMemorySystem` - 76 edges
6. `UserDatabase` - 69 edges
7. `JenbinaHost` - 66 edges
8. `InnerMonologueSystem` - 64 edges
9. `EventLog` - 63 edges
10. `BeingStore` - 61 edges

## Surprising Connections (you probably didn't know these)
- `create_maslow_goal_setter()` --semantically_similar_to--> `Goal System Design`  [INFERRED] [semantically similar]
  core/needs/maslow_decision_chain.py → docs/plans/2026-02-07-goal-system-design.md
- `run_single_iteration_headless()` --semantically_similar_to--> `app.py Simulation Data Flow (6-step button-click pipeline + chat flow)`  [INFERRED] [semantically similar]
  core/simulation_runner.py → CURRENT_ARCHITECTURE_DIAGRAMS.md
- `search_web()` --semantically_similar_to--> `query_llm_knowledge() (planned function)`  [INFERRED] [semantically similar]
  core/research/user_research.py → docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md
- `create_action_decision_chain()` --references--> `Goal System Design`  [INFERRED]
  core/cognition/action_decision_chain.py → docs/plans/2026-02-07-goal-system-design.md
- `create_action_decision_chain()` --references--> `Planning System Design`  [INFERRED]
  core/cognition/action_decision_chain.py → docs/plans/2026-02-07-planning-system-design.md

## Import Cycles
- None detected.

## Communities (231 total, 41 thin omitted)

### Community 0 - "InnerMonologueSystem"
Cohesion: 0.05
Nodes (38): InnerMonologueSystem, InnerThought, Any, Enum, Generates Jenbina's internal stream of consciousness between decisions., Determine which thought mode to activate based on current state. Priority…, Use the LLM to generate an inner-monologue thought in the given mode., Main entry point: select mode, generate thought, return it. Call this once per… (+30 more)

### Community 1 - "_make_mock_llm"
Cohesion: 0.06
Nodes (26): _make_mock_llm(), _make_mock_llm_failing(), _make_mock_person(), Tests for GPT-generated greeting functions., LLM response is returned when generation succeeds., The prompt sent to the LLM includes the user's display name., The prompt includes the person's emotional state., Goals are included in the prompt when the goal system exists. (+18 more)

### Community 2 - "WorldLauncher"
Cohesion: 0.09
Nodes (17): is_local(), Path, The port the server listens on: ``MC_PORT``, else ``server.properties``., Owns the server, bridge and inhabitants processes this process started., Start whichever of the server and the bridge is not running. Returns as soon as…, Start what is missing and wait until the world can be joined. Costs two quick…, Mindcraft is installed and there is at least one character to play., Something answers on Mindcraft's own port (it binds ``localhost`` only). (+9 more)

### Community 3 - "CLAUDE.md Project Instructions"
Cohesion: 0.10
Nodes (52): .coveragerc coverage config, GitHub Actions Workflows README, Playwright E2E Tests Workflow, JENBINA_SKIP_AUTH E2E Auth Bypass Flag, Feedback Loop E2E Test Workflow, Run Unit Tests Workflow (PR gate), Codecov Coverage Upload, Pytest Coverage PR Comment (MishaKav action) (+44 more)

### Community 4 - "Design"
Cohesion: 0.17
Nodes (11): 1. Sprite system, 2. Device shell and visual language, 3. Code changes, 4. Error handling, 5. Testing, Design, Goal, Out of scope (+3 more)

### Community 5 - "MetaCognitiveSystem"
Cohesion: 0.06
Nodes (30): CognitiveProcess, MetaCognitiveInsight, MetaCognitiveSystem, _parse_json_object(), Any, BaseLLM, Represents a single cognitive process/decision, Reflect on a process and suggest strategies in one LLM call. Returns the… (+22 more)

### Community 6 - ".ready"
Cohesion: 0.05
Nodes (14): inhabitant_settings(), Mindcraft's settings for her world, passed to it as ``SETTINGS_JSON``.…, FakeBridge, FakeProcess, InhabitantsCase, LauncherCase, A world that is up, with Mindcraft set up beside it., The real watcher thread, ticking fast, against fake processes. (+6 more)

### Community 7 - "Conversation"
Cohesion: 0.08
Nodes (18): Conversation, Message, Represents a single message in a conversation, Get conversation history with a specific outsider, Get all conversations, Represents a conversation with a specific outsider, Add a new message to the conversation, Get the most recent messages from the conversation (+10 more)

### Community 8 - "PaloAltoLocationSystem"
Cohesion: 0.10
Nodes (17): Location, PaloAltoLocationSystem, any, datetime, Initialize neighborhoods in Palo Alto and surrounding areas, Get a specific location by name, Get a specific neighborhood by name, Get all locations of a specific type (+9 more)

### Community 9 - "SocialCognitionSystem"
Cohesion: 0.12
Nodes (9): Initialize social cognition / theory-of-mind system., Tracks social models and chooses social strategy for conversations., Update person model from an incoming message., Estimate relationship drift after Jenbina's response strategy., Choose when to be nice, polite, or assertive., Predict likely reaction from relationship + inferred emotional state., Build a concise ToM context block for LLM prompting. Reads only the model kept…, SocialCognitionSystem (+1 more)

### Community 10 - "shared_init.py"
Cohesion: 0.04
Nodes (74): _latest_world(), main(), Jenbina's home screen: a private conversation beside her shared live state., World and chosen action from the host's most recent moment. The world summary…, process_host(), The one host of this process, built on first use. Kept on ``sys`` rather than…, Jenbina — Environment & Debug page., Jenbina — Console Log page. (+66 more)

### Community 11 - "call_counter.py"
Cohesion: 0.10
Nodes (17): Attached, CallCounter, kind_of(), Any, BaseCallbackHandler, Count the calls a replay makes to a model that does not count them itself. The…, The prompt kind of a call: a known marker's kind, else ``other``., A callback handler that counts the model calls it sees, by prompt kind. (+9 more)

### Community 12 - "Design"
Cohesion: 0.12
Nodes (17): Actions, Code changes, Death, Design, Leaving the world safely, Needs the world owns, Observation, One beat in Minecraft (+9 more)

### Community 13 - "InsightSystem"
Cohesion: 0.09
Nodes (13): InsightSystem, Any, Check if conditions are met to generate a subtle insight.…, Generate a subtle perceptive observation about the user. Returns the insight…, Generates deep perceptive observations about users mid-conversation., Check if we should fire the bold first-impression insight., Generate a bold, striking first-impression observation. Returns the insight…, date (+5 more)

### Community 14 - "load_limits"
Cohesion: 0.08
Nodes (17): email_allowed(), get_limits(), _int(), load_limits(), message_refusal(), Build the limits from ``environ`` (the process environment by default)., The process-wide limits, read from the environment on first use., Whether this account may sign in. Everyone may when no list is set. (+9 more)

### Community 15 - "Autobiography"
Cohesion: 0.07
Nodes (17): Autobiography, datetime, Her memory of her own life over a life-event log and a day book. ``events`` is…, Episodes of the newest ``limit`` life events (the window), oldest first., The ``k`` best episodes for ``query_text`` at ``now``, best first. score =…, The latest ``n`` day summaries, oldest first., The remembered moments and recent days as prompt text, capped at ``limit``…, For a chat reply: her last days and the moments the message calls up. The… (+9 more)

### Community 16 - "TestPerson"
Cohesion: 0.05
Nodes (19): Test Person functionality, Test person initialization, Test person with default name, Test updating all needs, Test adding a new conversation, Test adding conversation with existing person, Test receiving a message from outsider, Test sending a message to outsider (+11 more)

### Community 17 - "choose_outreach_target"
Cohesion: 0.23
Nodes (5): choose_outreach_target(), datetime, Choose one recent conversation partner for a proactive message., Prefer closeness, then the newest message, after recency and cooldown checks., TestOutreachTarget

### Community 18 - "CuriositySystem"
Cohesion: 0.10
Nodes (9): CuriositySystem, NoveltyEvent, Any, An outcome differed from what she expected by ``surprise`` (0..1). It raises…, Tracks curiosity, boredom, novelty, and exploration opportunities., Update curiosity state from current world and repetition patterns., Initialize curiosity / exploration system., TestCuriositySystem (+1 more)

### Community 19 - "TestTalk"
Cohesion: 0.12
Nodes (6): chatty_voice(), A voice that says ``lines`` in turn, each ``(text, end)``, then falls silent., scripted_voice(), TalkCase, TestHearingAcrossBeats, TestTalk

### Community 20 - "TestLearningSystem"
Cohesion: 0.11
Nodes (10): Test LearningSystem without LLM (unit-level), Test system initializes with empty state, Test recording a single experience, Test that deltas are computed correctly, Test emotion delta computation, Test that experiences are capped at MAX_EXPERIENCES, Test that extract_lessons is called every LESSON_EXTRACTION_INTERVAL experiences, Test that the counter resets after extraction (+2 more)

### Community 21 - "SelfNarrativeSystem"
Cohesion: 0.11
Nodes (10): Identity / self-narrative submodule., NarrativeEvent, Any, Self-narrative and identity system for Jenbina. Builds a stable-but-evolving…, What she learned looking back on a day nudges her values, as a lesson does…, Tracks identity and narrative continuity from experiences., Update identity from a new experience and current lessons., SelfNarrativeSystem (+2 more)

### Community 22 - "generate_return_greeting"
Cohesion: 0.15
Nodes (8): generate_proactive_message(), generate_return_greeting(), Generate a 1-3 sentence natural message Jenbina sends on her own. Built only…, Generate a dynamic return greeting based on Jenbina's state and relationship.…, _make_mock_person(), Create a minimal mock Person with all subsystems stubbed., TestGenerateProactiveMessage, TestGenerateReturnGreeting

### Community 23 - "evaluation/__init__.py"
Cohesion: 0.08
Nodes (32): LabelledAction, One chosen action with the key and destination a careful human gives it., The case as the decision dict the beat sees, for resolvers that read one., CreditingScore, current_resolvers(), decision_resolvers(), format_score(), invalid_decision() (+24 more)

### Community 24 - "make_experience"
Cohesion: 0.21
Nodes (3): make_experience(), TestGoalSystemMilestone, TestGoalSystemProgress

### Community 25 - "MinecraftBridge"
Cohesion: 0.11
Nodes (10): MinecraftBridge, Any, Log her in if needed and return the observation., Log her out. Never raises: leaving must not break a beat., Run one bounded routine and return its outcome., Whisper one line to another player and wait for what they say back. Returns…, HTTPError, TestSay (+2 more)

### Community 26 - "DynamicEventsSystem"
Cohesion: 0.13
Nodes (15): DynamicEventsSystem, Event, Get events from multiple sources, Get venues from multiple sources, Fetch events from Eventbrite API, Fetch events from Ticketmaster API, Fetch events from Yelp API, Fetch venues from Yelp API (+7 more)

### Community 27 - "StreamCapture"
Cohesion: 0.10
Nodes (12): install_capture(), Tee-style stream wrapper that captures output and forwards to original stream., Copy the global log buffer into session state. Call on every page load., The captured lines, oldest first, as a list., snapshot(), StreamCapture, Tests for core/log_capture.py — StreamCapture and global log buffer., Tests for the StreamCapture tee-style stream wrapper. (+4 more)

### Community 28 - "BeingStore"
Cohesion: 0.09
Nodes (18): account_key(), BeingStore, Lease, Connection, datetime, timedelta, Save only for the current lease holder when an owner is supplied., The newest events, oldest first, in UserDatabase.get_events format. (+10 more)

### Community 29 - "get_llm"
Cohesion: 0.08
Nodes (19): get_llm(), get_recommended_llm(), model_for(), Get LLM with recommended configuration for specific use case. Args: use_case:…, The model name for ``provider``: ``JENBINA_FAST_MODEL`` for "openai",…, Use a finite positive timeout, falling back to sixty seconds., Get LLM instance based on provider preference. Args: provider: Which LLM…, timeout_from_env() (+11 more)

### Community 30 - "simulation_runner.py"
Cohesion: 0.04
Nodes (59): concurrent_futures, analyze_emotion_impact(), Analyze a situation and return emotion adjustments. Args: llm: Language model…, should_fall_asleep(), address_name(), How she addresses an account: its display name, else "User". Only for words in…, BeatAbandoned, _canonical() (+51 more)

### Community 31 - "chat_handler.py"
Cohesion: 0.08
Nodes (23): Safety Constraints (Asimov check chain + guardrails), basic_needs_to_json(), _chat_avatar(), create_metadata_from_person_state(), format_recalled_memories(), Create metadata dictionary from person state and other context, Avatar for a chat row: Jenbina's portrait, or Streamlit's own user icon.…, Roughly how long ago an ISO timestamp was, in words. (+15 more)

### Community 32 - "make_mock_llm"
Cohesion: 0.17
Nodes (4): make_mock_llm(), TestGoalSystem, TestGoalSystemGeneration, TestGoalSystemStats

### Community 33 - "PlanningSystem"
Cohesion: 0.10
Nodes (15): Initialize the planning system with an LLM instance. Called separately because…, PlanningSystem, Any, Decomposes goals into plans and tracks execution across cycles., Planning System Design, Multi-step Chain-of-Thought Planning, Plan Step Completion Detection & Replan Trigger, make_mock_llm() (+7 more)

### Community 34 - "RhythmConfig"
Cohesion: 0.09
Nodes (16): Ask the heart for a moment now, without waiting for it. The heart takes it on…, beats_today(), _elapsed(), lost_time(), next_beat_at(), datetime, timedelta, Earliest due time, including attention postponement and failure back-off. (+8 more)

### Community 35 - "TestEmotion"
Cohesion: 0.07
Nodes (14): Test individual Emotion functionality, Intensity above baseline should decay downward, Intensity below baseline should rise toward it, Decay should not go below baseline when coming from above, Recovery should not go above baseline when coming from below, No time passed should leave intensity unchanged, Negative hours should leave intensity unchanged, At baseline, decay should have no effect (+6 more)

### Community 36 - "TestMemoryIntegration"
Cohesion: 0.06
Nodes (17): Test storing action memory, Test storing action memory with people and location, Test storing need change memory, Test storing need change memory with current needs state, Test MemoryIntegration functionality, Test getting relevant context for a query, Test getting context for a specific person, Test getting recent memories (+9 more)

### Community 38 - "create_action_decision_chain"
Cohesion: 0.03
Nodes (61): callable, Code Conventions (PascalCase classes, snake_case funcs, dataclasses, LangChain chains, factory functions, type hints), create_action_decision_chain(), ``text`` without C0 control characters (tab, newline and carriage return kept)…, Return a callable that runs a 3-step chain-of-thought action decision. Steps:…, strip_control_characters(), _as_bool(), create_asimov_check_system() (+53 more)

### Community 39 - "LearningSystem"
Cohesion: 0.04
Nodes (44): LearningSystem, Any, Records experiences, extracts lessons via LLM, and formats them for prompts., The most confident active lessons, one per line; ``with_ids`` puts each…, One line on how her predictions have turned out., Decay all lessons and prune dead ones., make_experience(), make_mock_llm() (+36 more)

### Community 40 - "WorkingMemorySystem"
Cohesion: 0.13
Nodes (5): Maintains a salience-ranked buffer of what Jenbina is currently thinking about., WorkingMemorySystem, TestContextSwitch, TestFormatting, TestSalienceScoring

### Community 41 - "actions.js"
Cohesion: 0.17
Nodes (32): {
  ANIMALS, CRAFT_WHITELIST, FOODS, PLAIN_NAME, SIDES, SIGHT, STONE_BLOCKS,
  blockIds, inventoryCounts, isSheltered, isSolid, logIds, tableWithinReach
}, approachPlayer(), carried(), count(), craft(), craftOnce(), { DIRECTIONS, bestTool }, done() (+24 more)

### Community 42 - "EventLog"
Cohesion: 0.07
Nodes (15): datetime, Decay needs, emotions, lessons and goals by elapsed real time., Move decay clocks past time when the heart was not running., EventLog, Persists events through ``UserDatabase`` when it has a user, otherwise keeps…, Store ``event`` and return it. Never raises: a storage failure is printed and…, The most recent ``limit`` events, oldest first., A surprising outcome of her own action (``core/learning/prediction.py``… (+7 more)

### Community 43 - "Any"
Cohesion: 0.12
Nodes (9): Any, Store a memory of need state changes Args: need_name: Name of the need that…, Get relevant context for decision making Args: query: Query to search for…, Get comprehensive context about a person Args: person_name: Name of the person…, Get recent memories within a time window Args: hours: Number of hours to look…, Get trends in needs satisfaction over time Args: need_name: Optional specific…, Get a summary of all memory statistics Returns: Dictionary containing memory…, Store a conversation memory with full context Args: person_name: Name of the… (+1 more)

### Community 45 - "TestEmotionSystem"
Cohesion: 0.08
Nodes (13): Test EmotionSystem functionality, Should initialize with 8 Plutchik emotions, Check Jenbina's character baselines, Initially, intensity should equal base_intensity, Should spike the named emotion, Triggering unknown emotion should be a no-op, Should apply multiple adjustments at once, Should return top-k emotions by intensity (+5 more)

### Community 46 - "make_goal"
Cohesion: 0.12
Nodes (3): make_goal(), TestGoal, TestGoalIds

### Community 47 - "Goal"
Cohesion: 0.12
Nodes (7): Goal, new_goal_id(), The ids a decision named, when they can be used; ``None`` to fall back. No ids…, Update goal progress based on a new experience. Returns goals that advanced.…, Ask LLM whether a goal has been achieved., A short id a decision can name a goal by; it survives saving., A goal Jenbina is pursuing.

### Community 48 - "Any"
Cohesion: 0.09
Nodes (15): parse_basic_needs_from_json(), Any, datetime, Embed ``text``, reusing the last result when the text is the same., Generate a unique ID for the embedding, Store a conversation message in Chroma Args: person_name: Name of the person…, Chroma ``where`` for the documents that involve ``person_name``., Recall the stored messages with this person most similar to ``current_message``… (+7 more)

### Community 49 - "ScriptedLLM"
Cohesion: 0.09
Nodes (22): ast, _bullets(), _intention(), _number(), _plan_line(), Random, A deterministic stand-in for the LLM that answers every prompt of a beat.…, The value of a ``Step category``/``Step place`` line, ``None`` if absent. (+14 more)

### Community 50 - "handle_chat_interaction"
Cohesion: 0.22
Nodes (7): handle_chat_interaction(), Handle chat interactions with Jenbina using Chroma memory.…, _make_mock_llm(), _make_mock_st(), Create a mock Streamlit module., TestChatRecall, TestHandleChatInteraction

### Community 51 - "TestLegacyNeed"
Cohesion: 0.18
Nodes (6): Test the legacy Need class, Test legacy Need initialization, Test legacy Need update, Test legacy Need satisfy, Test legacy Need critical and low detection, TestLegacyNeed

### Community 52 - "PlanStep"
Cohesion: 0.10
Nodes (13): _canonical(), defer_reason(), PlanStep, A single step in a plan., ``value`` as a step's text when it is a non-empty string, else ``None`` (null,…, The category a step names when it is one of ``categories``, else ``None``…, The place a step names, spelt as in ``places``, else ``None``., A decision's ``plan_defer_reason`` when it is one of ``DEFER_REASONS``. (+5 more)

### Community 53 - "TestLesson"
Cohesion: 0.09
Nodes (11): Test Lesson dataclass, Test lesson stores all fields, Test that reinforce increases confidence and confirm count, Test that confidence doesn't exceed 1.0, Test that contradict decreases confidence, Test that confidence doesn't go below 0.0, Test that decay reduces confidence over time, Test decay doesn't go below 0 (+3 more)

### Community 54 - "EmotionSystem"
Cohesion: 0.14
Nodes (9): EmotionSystem, Any, Serialize to dictionary., Complete emotion system with decay toward character baselines., Initialize Jenbina's default character emotions (Plutchik's wheel)., Spike a specific emotion by amount (positive or negative)., Apply a dict of emotion adjustments, e.g. {"joy": 15, "fear": -10}., Get the top-k emotions by intensity. (+1 more)

### Community 55 - "HostCase"
Cohesion: 0.09
Nodes (4): HostCase, TestLostTime, TestSleep, TestTurnsAndStepOnce

### Community 56 - "test_plan_commitment.py"
Cohesion: 0.13
Nodes (13): What a beat shows about the current step. ``attempted_key``: the category of…, StepEvidence, experience(), llm_answering(), Plans as commitments: structured steps, following and completion judged from…, A beat in the described world judges the step from what it credited., structured_plan(), system_with() (+5 more)

### Community 57 - "TestHybridMemorySystem"
Cohesion: 0.11
Nodes (10): Clean up test fixtures, Test system initialization, Test storing memory with auto-generated ID, Test semantic memory retrieval, Test temporal memory retrieval with event type filter, Test getting history for all needs, Test person relationships when Neo4j is not available, Test HybridMemorySystem functionality (+2 more)

### Community 58 - "MinecraftWorld"
Cohesion: 0.08
Nodes (27): Jenbina's Minecraft world: a real, persistent place she perceives and acts in.…, MinecraftWorld, Outcome, Any, datetime, The Minecraft world as the simulation runner sees it. A beat calls ``observe``…, Start the world's processes if they are ours to start. Returns once they are…, Stop the processes ``start`` launched. Never raises. It does not log her out:… (+19 more)

### Community 59 - "UserDatabase"
Cohesion: 0.04
Nodes (29): Connection, datetime, SQLite-backed storage for users, conversations, and person state., Lookup a user by Firebase UID. Returns dict or None., Lookup a user by their integer primary key. Returns dict or None., Return all users as a list of dicts., Store a chat message. Returns the new row id., Retrieve the most recent messages for a user, oldest-first. (+21 more)

### Community 60 - "compute_metrics"
Cohesion: 0.07
Nodes (31): _acted(), action_metrics(), _agreement(), compute_metrics(), _events(), format_table(), goal_and_plan_metrics(), longest_run() (+23 more)

### Community 61 - "JenbinaHost"
Cohesion: 0.09
Nodes (17): JenbinaHost, datetime, timedelta, Attach the lock-releasing callback to an LLM the beats use., Stop the heart, save her and release the lease. With ``patience`` (seconds) it…, Give her thinking back the note it left itself before a restart., Save the latest note her thinking left itself, with her situation., Put on her timeline each consequence of unmet needs that began or ended. (+9 more)

### Community 62 - "generate_first_greeting"
Cohesion: 0.11
Nodes (13): generate_first_greeting(), Generate a personalized first greeting for a new user, from their own model…, TestGenerateFirstGreeting, Tests for generate_first_greeting., LLM response is returned for a new user with no dossier., Prompt for user without dossier mentions meeting for the first time., LLM response is returned for a new user with existing dossier., Prompt for user with dossier includes their data. (+5 more)

### Community 64 - "WorldState"
Cohesion: 0.11
Nodes (18): get_world_state_summary(), Any, Get a comprehensive summary of the world state for display or processing. Args:…, WorldState, format_needs_for_prompt(), format_pressing_needs(), need_ceilings(), pressing_needs() (+10 more)

### Community 65 - "build.py"
Cohesion: 0.13
Nodes (22): argparse, check(), _file_matches(), frame_layers(), main(), _pixels(), png_bytes(), FrameSpec (+14 more)

### Community 66 - "pytest"
Cohesion: 0.09
Nodes (25): playwright_sync_api, pytest, skip, fixture, Page, Playwright E2E test — verify the simulation feedback loop: 1. Actions affect…, Over 5 iterations, Jenbina should not repeat the exact same action every single…, After running an iteration, need bars should be visible in the UI. (+17 more)

### Community 67 - "WeatherData"
Cohesion: 0.11
Nodes (10): Calculate how environment affects mood, TimeData, WeatherData, Tests for core/environment/environment_simulator.py., Tests for the WeatherData dataclass., Tests for the TimeData dataclass., Tests for EnvironmentSimulator., TestEnvironmentSimulator (+2 more)

### Community 68 - "bridge/package.json"
Cohesion: 0.08
Nodes (24): canvas, dependencies, mineflayer, mineflayer-collectblock, mineflayer-pathfinder, vec3, description, engines (+16 more)

### Community 69 - "FirebaseAuth"
Cohesion: 0.17
Nodes (7): FirebaseAuth, Build config dict from environment variables., Sign in with email and password. Returns Pyrebase user dict., Create a new account. Returns Pyrebase user dict., Retrieve account info from a Firebase ID token., Placeholder — Google OAuth handled by streamlit-google-auth. In the Streamlit…, Wraps Pyrebase auth for email/password and OAuth sign-in. Usage:: config = {…

### Community 70 - "fresh"
Cohesion: 0.13
Nodes (12): fresh(), live(), A need a real world's body owns keeps its value and its clock follows it., Decay at exactly the nominal rate., Over a simulated day of meals, drinks and rest, every need moves as plain decay…, Advance ``needs`` in 15-minute steps, calling ``each(needs, now)`` first., steady(), TestANeglectedDay (+4 more)

### Community 71 - "Deep Emotional Mirror Implementation Plan"
Cohesion: 0.18
Nodes (20): Plan Document Format (Goal/Architecture/Tech Stack/Tasks with files, steps, tests, commit), Superpowers executing-plans Workflow, generate_user_dossier(), parse_research_results(), Any, Background user research for the Deep Emotional Mirror feature. Searches the…, Full pipeline: search web -> parse -> generate dossier. Returns a dossier dict,…, Call the SerpAPI web search API (serpapi.com). Returns raw JSON response from… (+12 more)

### Community 72 - "Plan"
Cohesion: 0.08
Nodes (15): format_categories(), format_places(), Plan, An ordered sequence of steps to achieve a goal., Mark current step completed and move to next., One line per category with its meaning., Use LLM to decompose a goal into steps. ``categories`` are the action…, Extract steps array from various LLM response formats. (+7 more)

### Community 73 - "with"
Cohesion: 0.05
Nodes (38): jobs, test, python-version, name, on, pull_request, permissions, contents (+30 more)

### Community 74 - "make_owner_id"
Cohesion: 0.24
Nodes (7): make_owner_id(), owner_is_dead(), _pid_namespace(), Identify the local PID namespace where the platform exposes it., Identify this host process and this particular attempt to host her., Only a missing PID in this machine's namespace proves an owner is dead., TestOwnerIdentity

### Community 75 - "File Structure"
Cohesion: 0.12
Nodes (15): File Structure, Global Constraints, Minecraft Inhabitants Implementation Plan, Review Focus, Task 10: Live check and documents, Task 1: Try Mindcraft on this machine, Task 2: Bridge hearing, Task 3: Bridge sees players (+7 more)

### Community 76 - "TestMaslowNeedsSystem"
Cohesion: 0.07
Nodes (15): Test the complete Maslow needs system, Test system initialization with all needs, Test updating all needs over time, Test satisfying a specific need, Test getting average satisfaction for a level, Test overall satisfaction calculation, Test getting critical needs, Test getting low needs (+7 more)

### Community 77 - "File Structure"
Cohesion: 0.13
Nodes (14): File Structure, Global Constraints, Pixel Art UI Implementation Plan, Review Focus, Task 10: Visual verification and e2e, Task 1: Palette and compositor, Task 2: Body, hair, faces and the emotion states, Task 3: Props, effects and the action states (+6 more)

### Community 78 - "EnvironmentSimulator"
Cohesion: 0.11
Nodes (13): EnvironmentSimulator, any, Fetch real weather data from OpenWeatherMap, Simulate realistic weather based on time and season, Update time-related data, Get complete environment state, Get local events based on Palo Alto location system, Get a natural language description of the current environment (+5 more)

### Community 79 - "steps"
Cohesion: 0.07
Nodes (28): JENBINA_SKIP_AUTH, OPENAI_API_KEY, environment, runs-on, steps, timeout-minutes, iterations_per_test, default (+20 more)

### Community 80 - "pixel_theme.py"
Cohesion: 0.07
Nodes (26): base64, _data_uri(), dialog_html(), icon_html(), nav_icon_css(), portrait_caption_html(), The UI theme: the page CSS and the HTML helpers for timeline rows, markers, the…, The name strip under the rail portrait. (+18 more)

### Community 81 - "Person"
Cohesion: 0.04
Nodes (24): Person, Any, Initialize the insight system with an LLM instance., Get current needs as a flat dict (for learning system), Get current emotions as a flat dict (for learning system), Get a summary of conversation with a specific outsider, How much she talks, told to ``partner`` (a person key). Nobody but ``partner``…, Her social day in the first person, told to ``partner``; nobody else is named. (+16 more)

### Community 82 - "scene.py"
Cohesion: 0.06
Nodes (46): clean_line(), inhabitant_key(), _known_lines(), Her voice in the Minecraft world: the one prompt that writes what she says…, The name she knows an inhabitant of the world by in her social memory, kept…, Her line, safe to say aloud: one line, never a command, at most ``MAX_LINE``…, How things stand between her and ``partner``, from her social memory. Only…, _read_answer() (+38 more)

### Community 83 - ".run_iteration"
Cohesion: 0.10
Nodes (7): HeadlessFixture, TestAfterTheAction, TestHeadlessParity, TestHeadlessProactive, TestSleepGate, TestStructuredDecisionInTheBeat, TestUnusableDecisions

### Community 84 - "Jenbina's Minecraft world"
Cohesion: 0.17
Nodes (12): Checking it by hand, Company, Jenbina's Minecraft world, Requirements, Run, Set up, once, Settings, The world's rules (+4 more)

### Community 85 - "TestOwnership"
Cohesion: 0.08
Nodes (3): TestBeats, TestOwnership, TestUnreadableState

### Community 86 - "build_scene"
Cohesion: 0.13
Nodes (11): build_scene(), place_label(), ``Home`` near her home position, otherwise the biome in plain words., ``heard`` is what other players said since she last looked; ``can_talk`` is…, talks(), TestPlayersInTheScene, with_players(), labels() (+3 more)

### Community 87 - "test_timeline.py"
Cohesion: 0.06
Nodes (53): format_duration(), lessons_text(), make_action(), make_body(), make_gap(), make_goal(), make_mood(), make_move() (+45 more)

### Community 89 - "average"
Cohesion: 0.18
Nodes (8): BaseChatModel, average(), Average numbers key by key, recursively; lists and text are dropped. A key…, One line per n/a metric: why it is unknown, or that there was nothing to…, unavailable_notes(), A LangChain chat model that answers like the scripted LLM but, like a live…, StandInChatModel, TestLiveCounting

### Community 90 - ".manager"
Cohesion: 0.18
Nodes (6): ManagerTestCase, Offline bag-of-words embeddings: texts sharing words are close., TestDegradedStore, TestRecallIsPrivate, TestSemanticRecall, WordEmbeddings

### Community 91 - "Lesson"
Cohesion: 0.08
Nodes (13): Learning system for Jenbina - extracts lessons from experiences, Lesson, A learned pattern extracted from experiences., Test from_dict(to_dict()) preserves data, Test format_lessons_for_prompt, No lessons should return default message, Active lessons should appear in formatted text, Lessons should be sorted by confidence descending (+5 more)

### Community 92 - "Inhabitants: someone to talk to in her Minecraft world"
Cohesion: 0.17
Nodes (12): Anti-goals, Approaches, Code changes, Goals, How it works today, Inhabitants: someone to talk to in her Minecraft world, Intent, Left to the builder (+4 more)

### Community 93 - "test_evaluation.py"
Cohesion: 0.06
Nodes (56): collections, Firebase authentication wrapper using pyrebase4., _bounded_reflection(), format_destinations(), Her last note about her own thinking, kept to one short line., The places a decision may name as its destination; the described world's places…, Curiosity and exploration system for Jenbina. Implements: - Information-seeking…, Cognition and Decision Making Submodule This submodule handles all aspects of… (+48 more)

### Community 94 - "MaslowNeedsSystem"
Cohesion: 0.03
Nodes (53): LLM JSON Parsing via fix_llm_json, get_json_llm(), Get LLM configured for reliable JSON output. Args: provider: Which LLM service…, analyze_maslow_progress(), create_maslow_action_executor(), create_maslow_goal_setter(), Create an action executor that can satisfy needs based on actions taken Args:…, Create a goal-setting system based on current needs and growth stage Args:… (+45 more)

### Community 95 - "voice_prompt"
Cohesion: 0.11
Nodes (9): Writes her next line in a talk. Never raises: when no usable line comes, the…, The whole prompt for her next line to ``partner``. ``last_lines`` are the last…, _state_lines(), Voice, voice_prompt(), Answers only what the voice may read; anything else fails the test., StrictPerson, TestVoice (+1 more)

### Community 96 - "test_type"
Cohesion: 0.08
Nodes (25): test_type, jobs, test, name, on, push, workflow_dispatch, branches (+17 more)

### Community 97 - "replay.py"
Cohesion: 0.09
Nodes (33): attach(), Start counting ``llm``'s calls when it does not count them itself. A model with…, _beat(), bind_decay_to(), _counts(), _difference(), _event_summary(), _fall_asleep() (+25 more)

### Community 98 - "bridge.js"
Cohesion: 0.10
Nodes (30): act(), { ACTIONS, stopMoving }, BRIDGE_PORT, BridgeError, { cleanLine, sayAndListen }, { createHearing }, { createSession }, hearing (+22 more)

### Community 99 - "SocialInteractionTracker"
Cohesion: 0.15
Nodes (10): Initialize social interaction tracker., Return interactions from today (or since *day_start_ts*)., Return unique person names encountered today., How many distinct people Jenbina interacted with today., A first-person summary of her social day, told to ``partner``. Only ``partner``…, Short context block suitable for injection into LLM prompts. Nobody is ever…, Everything, names included: for the admin's Debug Info page only, never for a…, Tracks all of Jenbina's social interactions during the session. Only the… (+2 more)

### Community 100 - "adoption.py"
Cohesion: 0.17
Nodes (14): adopt_existing(), AdoptionReport, choose_user_to_adopt(), _experience_count(), _import_partner(), datetime, Adopt one existing mind and retain each account's own relationship with her., Choose the most experienced readable state, breaking ties by user id. Accounts… (+6 more)

### Community 101 - "TestRunnerInMinecraft"
Cohesion: 0.12
Nodes (4): The real runner with every LLM chain mocked and a fake bridge for a world., TestRunnerInMinecraft, Only what the bridge says happened counts., TestPredictionInMinecraft

### Community 102 - "rail.py"
Cohesion: 0.13
Nodes (22): HeartStatus, _about_you_lines(), _card_title(), _goal_lines(), heartbeat_lines(), _lesson_lines(), _plan_lines(), datetime (+14 more)

### Community 103 - "TestBeatWithCompany"
Cohesion: 0.18
Nodes (5): FakeBridge, A bridge that can be spoken through. ``replies`` has one entry per say: a list…, The real runner with every LLM chain mocked, a fake bridge with Mira in it, and…, TalkBridge, TestBeatWithCompany

### Community 104 - "test_pixel_ui.py"
Cohesion: 0.08
Nodes (27): Streamlit session_state Persistence, marker_html(), A centered time/place divider between timeline rows., Redraw mood, place, doing/goal lines, needs bars and emotion chips., Render Maslow needs as thin bars; a need below 30% is marked critical., Render the strongest emotions (above 15, at most four) as text chips; the…, Render a badge with Jenbina's dominant mood, styled positive or negative., render_emotion_chips() (+19 more)

### Community 105 - "StatusRail"
Cohesion: 0.08
Nodes (12): The system stage pill in the status rail., stage_pill_html(), env_line_html(), NullRail, Append a row to the timeline's live slot (a thought or action in progress)., A rail that draws nothing: headless runs and tests., ``Jenbina's House · Night · Clear skies, 15°C``; the bare home name when there…, Handles on the Now card's placeholders, plus the timeline's live slot. (+4 more)

### Community 106 - "Step"
Cohesion: 0.22
Nodes (10): decide(), effective_interval(), is_night(), Choose one action without mutating the situation or consulting the clock.…, Step, asleep(), awake(), Pure heartbeat decisions on a fixed clock, with no services or waiting. (+2 more)

### Community 107 - ".from_dict"
Cohesion: 0.33
Nodes (3): Deserialize from dictionary., to_dict -> from_dict should preserve state, from_dict with empty data should produce system with no emotions

### Community 108 - "steps"
Cohesion: 0.08
Nodes (23): environment, runs-on, steps, timeout-minutes, JENBINA_SKIP_AUTH, OPENAI_API_KEY, jobs, e2e (+15 more)

### Community 109 - "words.js"
Cohesion: 0.17
Nodes (17): GONE, { inventoryDiff, outcomeSummary }, OVERRUN, runRoutine(), settle(), assert, {
  DIRECTIONS, bestTool, hasSameOrBetterTool, inventoryDiff, itemPhrase, itemsPhrase, outcomeSummary
}, test (+9 more)

### Community 110 - "test_autobiography.py"
Cohesion: 0.06
Nodes (51): ago(), _clamp(), consolidation_prompt(), day_start(), DaySummary, Episode, episode_from_event(), episodes_from_events() (+43 more)

### Community 111 - "Design"
Cohesion: 0.10
Nodes (19): 1. One owner, 2. One record, 3. The rhythm, 4. Sleep, 5. Lost time, 6. Chat, 7. Many people, one Jenbina, 8. The home screen (+11 more)

### Community 112 - "recent_conversation_window"
Cohesion: 0.44
Nodes (3): ``"sender: content"`` lines for the newest stored messages, oldest first.…, recent_conversation_window(), TestRecentConversationWindow

### Community 113 - "WorkingMemoryItem"
Cohesion: 0.15
Nodes (6): Any, Buffer capacity based on focus: 3 (exhausted) to 7 (rested)., An item currently in working memory., Recalculate working memory from current state. Called once per cycle., WorkingMemoryItem, TestWorkingMemoryItem

### Community 114 - "ChatTurn"
Cohesion: 0.11
Nodes (17): ChatTurn, _feel_and_credit(), _get_user_display_name(), handle_user_input(), Handle one submitted chat message and return the chat result, or ``None`` when…, After an accepted message: the emotion analysis and the social credit., Return the authenticated user's display name, or 'User' as fallback., patch (+9 more)

### Community 115 - "Jenbina Blob Character"
Cohesion: 0.50
Nodes (5): Jenbina Favicon (assets/favicon.png), Content/Happy Expression (soft smile, round eyes), Jenbina Blob Character, Streamlit Page Icon / Browser Tab Favicon, Tamagotchi Mascot Design Language

### Community 116 - "TestStateAndEvents"
Cohesion: 0.11
Nodes (3): StoreTestCase, TestLease, TestStateAndEvents

### Community 118 - "observe.js"
Cohesion: 0.11
Nodes (24): ANIMALS, biomeAt(), CRAFT_WHITELIST, craftable(), FOODS, { hasSameOrBetterTool }, HOSTILES, inventoryCounts() (+16 more)

### Community 119 - "_invoke_and_parse"
Cohesion: 0.16
Nodes (11): _invoke_and_parse(), Any, BaseLLM, Invoke the LLM and parse the JSON response, repairing if needed., _make_mock_llm(), patch, Tests for the _invoke_and_parse helper., Tests for create_action_decision_chain. (+3 more)

### Community 120 - "Blade Runner 2049 Theme Redesign"
Cohesion: 0.12
Nodes (16): 1. Palette, 2. Type, 3. Shell, 4. Timeline, 5. Status rail, 6. Code changes, 7. Sidebar and tab icon, Anti-goals (what would make this a failure even if it works) (+8 more)

### Community 121 - "fix_llm_json"
Cohesion: 0.16
Nodes (9): fix_llm_json(), Any, BaseLLM, Attempts to fix and parse JSON from LLM output that may be malformed. Args:…, Use LLM to propose new goals based on current state., patch, Tests for core/fix_llm_json.py — JSON repair utility., Tests for fix_llm_json function. (+1 more)

### Community 122 - "TestMalformedStepTexts"
Cohesion: 0.19
Nodes (4): A saved step, or ``None`` when it has no usable description., A planner answer or a saved step with unusable texts never breaks a beat., TestMalformedStepTexts, TestPlanningSystemSerialization

### Community 123 - "init_session_state"
Cohesion: 0.50
Nodes (4): init_session_state(), Persist the shared being through her owner., Initialize session resources; the host owns the live mind., save_person_state()

### Community 124 - "File Structure"
Cohesion: 0.11
Nodes (17): Changes made after the tasks, from review, Decisions this plan makes inside the spec's "left to the builder", File Structure, Global Constraints, Heartbeat Implementation Plan, Review Focus, Task 10: End-to-end tests, docs, final check, Task 1: Storage for the being (+9 more)

### Community 125 - "Calibration"
Cohesion: 0.23
Nodes (4): Calibration, Her last ``CALIBRATION_WINDOW`` checked predictions as (chance, held)., One line: how her expectations have compared with what happened., TestCalibration

### Community 126 - "make_plan"
Cohesion: 0.17
Nodes (6): make_experience(), make_plan(), Tests for the planning system., TestPlan, TestPlanningSystemEvaluation, TestPlanStepAnswer

### Community 127 - "TestHostLooksBack"
Cohesion: 0.35
Nodes (3): FakeJsonLLM, Answers the look back; checks the mind lock is free while it waits., TestHostLooksBack

### Community 128 - "SocialInteraction"
Cohesion: 0.17
Nodes (7): Record a chat-based interaction. Only the tone is stored — no message content…, Record a simulated social action (e.g. 'talk to neighbor'). The…, A single recorded social interaction. Only stores *who* Jenbina talked to,…, Generate a simple automatic sentiment string., Try to extract a person/entity name from a simulated action string. The action…, SocialInteraction, TestSocialInteraction

### Community 129 - "art.py"
Cohesion: 0.12
Nodes (10): _frame(), FrameSpec, Pixel art for Jenbina, as palette-key strings. Every layer is ``(x, y, rows)``…, icon_path(), Pixel sprite assets for the Jenbina UI. Only paths and constants live here;…, Path of the 96x48 sheet for ``state``; unknown states get the ``base`` sheet., Path of the 8x8 icon ``name`` (may not exist for unknown names)., sprite_path() (+2 more)

### Community 133 - "_manager"
Cohesion: 0.39
Nodes (4): _collection_with(), _manager(), TestClearMemory, TestMemoryPrintsNoContent

### Community 136 - "core/__init__.py"
Cohesion: 0.03
Nodes (63): Jenbina AGI System - Core Module This is the main core module for the Jenbina…, Needs Management Submodule This submodule handles all aspects of the AI's needs…, create_maslow_decision_chain(), Create a decision-making chain based on Maslow's hierarchy of needs Args:…, BasicNeeds, create_basic_needs_chain(), MaslowNeed, Need (+55 more)

### Community 137 - "_plan_fixture"
Cohesion: 0.50
Nodes (3): _plan_fixture(), Two plans: one finished earlier, one whose last step completes this iteration;…, TestPlanCompletionEvents

### Community 138 - "TestPeople"
Cohesion: 0.22
Nodes (3): A person key belongs to one account, forever, and never comes from a name., A key registered before keys were made from the account id., TestPeople

### Community 139 - "test_goal_system.py"
Cohesion: 0.22
Nodes (4): Tests for the goal system., Test: generate → advance → decay → abandon., TestGoalCompletion, TestGoalSystemIntegration

### Community 140 - "two_people"
Cohesion: 0.16
Nodes (9): CapturingLLM, chat(), What a chat turn writes that a later prompt for someone else, a beat or the…, Two people both called Alex: two keys, two conversations, two models., One chat turn for the person under ``key``, as the app takes it., TestAChatLeavesNothingInSharedState, TestNothingCrossesBetweenPeople, TestTwoAccountsWithOneName (+1 more)

### Community 141 - "streamlit_server"
Cohesion: 0.29
Nodes (7): _free_port(), fixture, Return an available TCP port on localhost., Block until Streamlit is accepting connections., Launch Streamlit for the test session and tear it down afterwards. Yields the…, streamlit_server(), _wait_for_server()

### Community 143 - "timeline.py"
Cohesion: 0.11
Nodes (20): action_icon(), delta_badge_html(), event_html(), The icon name for an action's row, by keyword; the star when none fits., One timeline row for a life event: a kind tag, the title, then badge and meta.…, The satisfaction badge ``83% → 85% (+1.7%)`` with data attributes for tests., action_details_text(), _event_row_html() (+12 more)

### Community 144 - "Review Focus"
Cohesion: 0.12
Nodes (15): Global Constraints, Review Focus, Task 10: The headless runner records the same events, Task 11: The home screen, and removal of the Chat page and dead renderers, Task 12: E2E tests, docs and the knowledge graph, Task 1: Events table in UserDatabase, Task 2: Event vocabulary, title builders and EventLog, Task 3: Recording helpers shared by both runners (+7 more)

### Community 145 - "say.test.js"
Cohesion: 0.09
Nodes (15): createHearing(), assert, { createHearing }, test, { ACTIONS }, assert, { cleanLine, sayAndListen }, { createHearing } (+7 more)

### Community 146 - "TestConversation"
Cohesion: 0.13
Nodes (8): Test Conversation functionality, Test conversation initialization, Test adding messages to conversation, Test adding message with specific type, Test getting recent messages, Test getting messages by type, Test that last_interaction updates when adding messages, TestConversation

### Community 148 - "TestCheckInjectionBlock"
Cohesion: 0.06
Nodes (15): build_system_message(), make_refusal_response(), In-character vague deflection for blocked messages., Return the system prompt, optionally with a warning addendum., Tests for core/interaction/guardrails.py — prompt injection detection., Normal messages should return (False, False)., Tests for build_system_message., Tier 1 BLOCK patterns should return (True, *). (+7 more)

### Community 149 - "Experience"
Cohesion: 0.07
Nodes (20): decision_ids(), decision_plan_step(), Experience, new_lesson_id(), Expected X, got Y" for lesson extraction; empty without a prediction., Record an action's before and after, learn from it, and sometimes extract…, A short id a decision can name a lesson by; it survives saving., Ids a decision named, as a list of strings; ``None`` when it named none.… (+12 more)

### Community 150 - "Deploying Jenbina to Railway"
Cohesion: 0.22
Nodes (8): Deploying, Deploying Jenbina to Railway, Environment variables, Optional: Neo4j, Railway configuration (`.railway/railway.ts`), Setting up from scratch, The existing deployment, The heartbeat on Railway

### Community 151 - "hunt.test.js"
Cohesion: 0.11
Nodes (14): ACTIONS, minecraft_bridge_run_died, { ACTIONS }, assert, { EventEmitter }, test, { Vec3 }, assert (+6 more)

### Community 153 - "Design"
Cohesion: 0.11
Nodes (18): 10. Code changes, 1. Pages, 2. Shell, 3. Left column: the timeline, 4. The event log, 5. Right column: the status rail, 6. The runner, 7. Bug fixes in scope (+10 more)

### Community 154 - "world.py"
Cohesion: 0.24
Nodes (12): _mood_factors(), datetime, Random, A described-world state for a given moment, with no wall clock and no network.…, The same bands as ``EnvironmentSimulator.update_time_data``., The Palo Alto world at ``now`` around ``person_location``. Weather is drawn…, A ``world_state_factory`` for the beat's context that reads ``clock``., season() (+4 more)

### Community 155 - "render_sheet"
Cohesion: 0.24
Nodes (4): The 96x48 two-frame sheet for ``state``; unknown state raises KeyError., render_sheet(), TestActionSheets, TestEmotionSheets

### Community 156 - "TestHostLeavesTheWorld"
Cohesion: 0.15
Nodes (3): She is never left standing in a running world while asleep or stopped., True when another thread could take her mind right now., TestHostLeavesTheWorld

### Community 158 - "test_social_interaction_tracker.py"
Cohesion: 0.22
Nodes (6): infer_emotional_tone(), Social interaction tracker for Jenbina. Records each social interaction (chat,…, Return a simple emotional-tone label from message text. This is a *stateless*…, Tests for the SocialInteractionTracker system., Test the intended usage: infer tone separately, pass only tone., TestInferEmotionalTone

### Community 159 - "test_live.py"
Cohesion: 0.14
Nodes (10): ChatRefused, NotHostingError, Exception, RuntimeError, She is not (or no longer) living in this process., A message refused under the mind lock; ``notice`` says why, kindly., runpy, Live drawing and shared-host session integration without external services. (+2 more)

### Community 160 - "ChromaMemoryManager"
Cohesion: 0.07
Nodes (20): clear_memory(), main(), MemoryStoreUnavailable, RuntimeError, The persistent conversation store could not be opened; nothing was cleared., Delete every document in the conversation memory collection. Returns the number…, ChromaMemoryManager, ``persistent``, ``in_memory`` or ``unavailable``. (+12 more)

### Community 161 - ".waiting"
Cohesion: 0.23
Nodes (4): _MindLockRelease, BaseCallbackHandler, Lets go of the mind lock while a beat only waits for an LLM. A moment of her…, For the beat's own waits that are not a single LLM call on its thread, such as…

### Community 162 - "Emotion"
Cohesion: 0.29
Nodes (4): Emotion, Decay intensity toward base_intensity over time., Spike (or reduce) this emotion's intensity., Represents a single emotion with intensity that decays toward a baseline.

### Community 164 - "TestScriptedLLM"
Cohesion: 0.28
Nodes (3): Whether an action sentence makes sense at this time of day., suits_time(), TestScriptedLLM

### Community 165 - "PersonModel"
Cohesion: 0.24
Nodes (4): Social cognition submodule (Theory of Mind)., PersonModel, Any, RelationshipState

### Community 166 - "session.test.js"
Cohesion: 0.16
Nodes (9): createSession(), join(), start(), sessionEnded(), assert, { createSession }, fakeWorld(), world (+1 more)

### Community 167 - "test_working_memory.py"
Cohesion: 0.17
Nodes (6): Tests for the working memory system., Needs can be plain floats (no level info) — defaults to level 1., Simulate multiple cycles and verify working memory evolves., TestIntegration, TestSimpleNeeds, TestStats

### Community 169 - "test_sprites.py"
Cohesion: 0.13
Nodes (9): One 8x8 icon; unknown name raises KeyError., render_icon(), all_layers(), Tests for the pixel sprite pipeline (core.ui.sprites)., TestArtLayers, TestIcons, TestPalette, TestPortraits (+1 more)

### Community 170 - "SimpleEmbeddings"
Cohesion: 0.17
Nodes (7): Record a degraded store and say so once, loudly, without content., Open the Chroma store on disk; fall back to memory, then to none. A fallback is…, Simple hash-based embeddings for when OpenAI is not available, Generate a simple hash-based embedding, Embed multiple documents, Initialize Chroma-based memory manager Args: embeddings_provider: Which…, SimpleEmbeddings

### Community 174 - "Situation"
Cohesion: 0.20
Nodes (4): Restore valid fields independently; old or malformed fields default., Situation, TestSituation, TestSavedWorldMemory

### Community 175 - "compose"
Cohesion: 0.36
Nodes (3): compose(), Draw ``layers`` in order onto a transparent RGBA canvas. A ``"."`` pixel leaves…, TestCompose

### Community 176 - "os"
Cohesion: 0.04
Nodes (73): atexit, contextlib, copy, SQLite user database for authentication and conversation persistence., HTTP client for the Node bridge that is Jenbina's body in Minecraft. The bridge…, port_open(), Start and stop the processes her Minecraft world needs. Besides her mind, the…, True when something accepts connections there. (+65 more)

### Community 177 - "build_person"
Cohesion: 0.36
Nodes (3): build_person(), Restore her state, fill missing systems, and bind the insight LLM., TestBuildPerson

### Community 179 - "HybridMemorySystem"
Cohesion: 0.05
Nodes (45): chromadb, chromadb_config, check_chromadb_status(), clear_chromadb(), Clear the ChromaDB database and reset collections, Check the current status of ChromaDB, ConversationMemory, Represents a conversation memory entry (+37 more)

### Community 181 - "The design"
Cohesion: 0.20
Nodes (10): Cost, Hearing, Her voice, Remembering, Seeing, Settings, Starting and stopping them, Talking (+2 more)

### Community 182 - "TestUserCRUD"
Cohesion: 0.20
Nodes (3): Test user create / read / update operations., COALESCE(?, col) keeps old value when new value is None., TestUserCRUD

### Community 183 - "history_context"
Cohesion: 0.27
Nodes (6): history_context(), ``section[key]`` for the nested world-summary shape, the value itself for a…, ``(recent_actions, world_context)`` read from the records the runners append to…, _summary_field(), history_context reads the records the runners append to simulation_history., TestHistoryContext

### Community 184 - "GoalSystem"
Cohesion: 0.10
Nodes (13): GoalSystem, Any, Generates, tracks, and manages goals across time horizons., Set experience list for milestone checking., Decay confidence and abandon dead goals., Active goals, one per line; ``with_ids`` puts each goal's id first so a…, Goal System Design, Goal Generation Prompt (needs, traits, emotions, lessons -> up to 3 goals) (+5 more)

### Community 185 - "MemoryEvent"
Cohesion: 0.19
Nodes (8): MemoryEvent, Store a memory event across all three databases Args: event: MemoryEvent object…, Generate a unique event ID, Store event in ChromaDB for semantic search, Store event relationships in Neo4j, Represents a memory event with all its components, Store event in SQLite for chronological tracking, Test that memories persist across system restarts

### Community 186 - "plan_evidence"
Cohesion: 0.28
Nodes (5): credit_completed_plan(), plan_evidence(), Finishing a plan advances the goal it was made for, once, and reaches a short-…, What a beat shows about her plan step (pure). In the described world what she…, TestEvidenceAndFinishing

### Community 187 - "Minecraft world: Jenbina lives in a real place"
Cohesion: 0.22
Nodes (9): Anti-goals, Approaches, Goals, How it works today, Intent, Left to the builder, Minecraft world: Jenbina lives in a real place, Non-goals (+1 more)

### Community 188 - "TestChainEdgeCases"
Cohesion: 0.22
Nodes (5): Test edge cases and boundary conditions for chains, Test chains with empty or minimal needs, Test chains with extreme need values, Test chains with very large world descriptions, TestChainEdgeCases

### Community 189 - "test_prediction.py"
Cohesion: 0.09
Nodes (22): _chance(), compare(), Comparison, full_needs(), improved_needs(), _need_name(), Outcome, parse_prediction() (+14 more)

### Community 191 - "WorldUnavailable"
Cohesion: 0.06
Nodes (10): RuntimeError, The Minecraft world cannot be reached or did not answer usefully., WorldUnavailable, FakeBridge, ProviderCase, Her body owns hunger there: its clock follows the food bar and nothing is…, Records every call; answers with whatever the test sets., TestObserve (+2 more)

### Community 193 - "make_needs"
Cohesion: 0.39
Nodes (3): make_needs(), Create needs dict with level info., TestFocusCalculation

### Community 195 - "Inner Life Surfacing via Prompt Engineering"
Cohesion: 0.33
Nodes (9): .env.example template, Environment Variables (.env / .env.example), Deep Emotional Mirror Design Doc, Deep Emotional Mirror (Wow Effect), LLM-Generated Greetings (first-time & returning), Inner Life Surfacing via Prompt Engineering, Insight Generation (one deep observation), Model Split: GPT-5.2 user-facing, GPT-5-nano JSON internals (+1 more)

### Community 196 - "display_jenbina_image"
Cohesion: 0.16
Nodes (8): display_jenbina_image(), Show the painterly portrait for the state named by ``image_path``, unaltered in…, patch, TestChatHandlerAvatars, TestInjectCss, TestNavIcon, TestPortrait, TestWideShell

### Community 197 - "_streamlit"
Cohesion: 0.38
Nodes (3): _streamlit(), TestAdmin, TestLocalRequest

### Community 198 - "TestMemoryEvent"
Cohesion: 0.29
Nodes (4): Test MemoryEvent functionality, Test memory event initialization, Test memory event with default values, TestMemoryEvent

### Community 201 - ".add_conversation"
Cohesion: 0.33
Nodes (3): Start a new conversation with an outsider, Receive a message from an outsider, Send a message to an outsider

### Community 202 - "world_from_env"
Cohesion: 0.29
Nodes (5): ``JENBINA_MINECRAFT_TALKS_PER_DAY``: a whole number of 0 or more, else the…, The world chosen by ``JENBINA_WORLD``; ``None`` keeps the Palo Alto world., _talks_per_day(), world_from_env(), TestWorldFromEnv

### Community 203 - "build_search_query"
Cohesion: 0.47
Nodes (3): build_search_query(), Build a web search query from user info., TestBuildSearchQuery

### Community 205 - "_build_subsystem_context"
Cohesion: 0.43
Nodes (3): _build_subsystem_context(), Extract formatted context from all person subsystems. ``partner`` is the key of…, TestBuildSubsystemContext

### Community 207 - "TestFocusNoise"
Cohesion: 0.40
Nodes (3): At 100% focus, noise range is 0., At low focus, salience values may vary between updates., TestFocusNoise

### Community 210 - "holds_key"
Cohesion: 0.50
Nodes (3): holds_key(), Whether ``person`` already keeps anything under ``key``., Whether a conversation, person model or insight state is already kept under…

### Community 212 - "dependencies"
Cohesion: 0.50
Nodes (3): railway, dependencies, railway

### Community 217 - "Working Memory Design"
Cohesion: 0.67
Nodes (3): Working Memory Design, Focus Tied to Sleep Need, Salience-Based Working Memory Buffer (3-7 items)

## Ambiguous Edges - Review These
- `research_user()` → `query_llm_knowledge() (planned function)`  [AMBIGUOUS]
  docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md · relation: calls

## Knowledge Gaps
- **332 isolated node(s):** `railway`, `partial`, `{ goals }`, `{ Vec3 }`, `{ DIRECTIONS, bestTool }` (+327 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **41 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **What is the exact relationship between `research_user()` and `query_llm_knowledge() (planned function)`?**
  _Edge tagged AMBIGUOUS (relation: calls) - confidence is low._
- **Why does `Person` connect `Person` to `InnerMonologueSystem`, `_make_mock_llm`, `CLAUDE.md Project Instructions`, `MetaCognitiveSystem`, `Conversation`, `core/__init__.py`, `SocialCognitionSystem`, `shared_init.py`, `two_people`, `InsightSystem`, `TestPerson`, `choose_outreach_target`, `CuriositySystem`, `SelfNarrativeSystem`, `Experience`, `test_social_interaction_tracker.py`, `PlanningSystem`, `TestMemoryIntegration`, `create_action_decision_chain`, `WorkingMemorySystem`, `EventLog`, `Any`, `os`, `build_person`, `HybridMemorySystem`, `EmotionSystem`, `HostCase`, `GoalSystem`, `test_plan_commitment.py`, `TestChainEdgeCases`, `JenbinaHost`, `WorldUnavailable`, `WorldState`, `Deep Emotional Mirror Implementation Plan`, `TestStructuredDecision`, `.add_conversation`, `holds_key`, `.run_iteration`, `TestOwnership`, `build_scene`, `Working Memory Design`, `test_evaluation.py`, `MaslowNeedsSystem`, `TestSelfReflectionInTheAssessment`, `voice_prompt`, `replay.py`, `SocialInteractionTracker`, `adoption.py`, `rail.py`, `test_pixel_ui.py`, `test_autobiography.py`, `ChatTurn`, `_invoke_and_parse`?**
  _High betweenness centrality (0.160) - this node is a cross-community bridge._
- **Why does `GoalSystem` connect `GoalSystem` to `CLAUDE.md Project Instructions`, `test_goal_system.py`, `Experience`, `generate_return_greeting`, `make_experience`, `make_mock_llm`, `PlanningSystem`, `create_action_decision_chain`, `make_goal`, `Goal`, `os`, `test_plan_commitment.py`, `plan_evidence`, `Inner Life Surfacing via Prompt Engineering`, `Deep Emotional Mirror Implementation Plan`, `Plan`, `TestStructuredDecision`, `Person`, `.from_dict`, `test_evaluation.py`, `MaslowNeedsSystem`, `fix_llm_json`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._
- **Why does `JenbinaHost` connect `JenbinaHost` to `RhythmConfig`, `MetaCognitiveSystem`, `Step`, `shared_init.py`, `Situation`, `Autobiography`, `os`, `Person`, `test_autobiography.py`, `main`, `TestOwnership`, `HostCase`, `BeingStore`, `TestHostLooksBack`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **Are the 46 inferred relationships involving `Person` (e.g. with `bind_decay_to()` and `_counts()`) actually correct?**
  _`Person` has 46 INFERRED edges - model-reasoned connections that need verification._
- **Are the 16 inferred relationships involving `GoalSystem` (e.g. with `MaslowNeedsSystem` and `Jenbina README`) actually correct?**
  _`GoalSystem` has 16 INFERRED edges - model-reasoned connections that need verification._
- **Are the 13 inferred relationships involving `PlanningSystem` (e.g. with `TestStructuredDecision` and `TestHonestDeferral`) actually correct?**
  _`PlanningSystem` has 13 INFERRED edges - model-reasoned connections that need verification._