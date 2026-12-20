# Graph Report - jenbina  (2026-12-20)

## Corpus Check
- 233 files · ~250,876 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 5, .ipynb 5, .example 1)

## Summary
- 5677 nodes · 14114 edges · 218 communities (134 shown, 84 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 1892 edges (avg confidence: 0.89)
- Token cost: 919,872 input · 0 output

## Graph Freshness
- Built from commit: `c19a4205`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- InnerMonologueSystem
- _make_mock_llm
- WorldLauncher
- CLAUDE.md Project Instructions
- inject_pixel_css
- TestMetaCognitiveSystem
- .launcher
- Message
- autobiography.py
- SocialCognitionSystem
- app.py
- call_counter.py
- Design
- InsightSystem
- UserDatabase
- TestLegacyPerson
- TestPerson
- TestBasicNeedsBackwardCompatibility
- CuriositySystem
- TestTalk
- .record_experience
- SelfNarrativeSystem
- generate_return_greeting
- test_evaluation.py
- make_mock_llm
- say.test.js
- core/__init__.py
- StreamCapture
- BeingStore
- get_llm
- simulation_runner.py
- create_metadata_from_person_state
- GoalSystem
- PlanningSystem
- host.py
- TestEmotion
- test_prediction.py
- _invoke_and_parse
- LearningSystem
- WorkingMemorySystem
- actions.js
- EventLog
- TestMemoryIntegration
- TestSocialInteractionTracker
- TestEmotionSystem
- make_goal
- Goal
- ChromaMemoryManager
- ScriptedLLM
- handle_chat_interaction
- Need
- PlanStep
- TestLesson
- EmotionSystem
- .advance
- StepEvidence
- MemoryEvent
- MinecraftWorld
- UserDatabase
- compute_metrics
- JenbinaHost
- chat.py
- test_timeline.py
- Pixel Art UI Redesign
- build.py
- pytest
- build_host
- package.json
- FirebaseAuth
- test_real_stakes.py
- Deep Emotional Mirror Implementation Plan
- Plan
- with
- make_owner_id
- world_from_env
- test_simulation.py
- File Structure
- WeatherData
- steps
- pixel_theme.py
- Person
- scene.py
- .run_iteration
- Jenbina's Minecraft world
- HostCase
- observation
- timeline/__init__.py
- unavailable_notes
- .manager
- TestLearningSystemFormatting
- Inhabitants: someone to talk to in her Minecraft world
- typing
- MaslowNeedsSystem
- voice_prompt
- test_type
- replay.py
- bridge.js
- DaySummary
- saved_state
- TestRunnerInMinecraft
- test_rail.py
- TestBeatWithCompany
- test_pixel_ui.py
- StatusRail
- Step
- steps
- words.js
- Autobiography
- Design
- recent_conversation_window
- .ready
- ChatTurn
- Jenbina Blob Character
- requirements.txt Dependency Manifest
- main
- observe.js
- .voice
- Blade Runner 2049 Theme Redesign
- CognitiveProcess
- .from_dict
- shared_init.py
- TestTitles
- Calibration
- make_mock_llm
- TestHostLooksBack
- MetaCognitiveSystem
- .test_full_learning_cycle
- _manager
- WorldState
- build_env
- TestPeople
- .check_milestone
- two_people
- time
- TestUiExports
- timeline.py
- parse_consolidation
- hunt.test.js
- TestBridgeClient
- TestPerform
- TestCheckInjectionBlock
- learning_system.py
- TestLearningSystemStats
- build_scene
- TestProfiles
- meta_cognition.py
- .test_a_chat_reaches_no_episode_day_summary_or_recall
- render_sheet
- TestHostLeavesTheWorld
- at
- TestHomeScreen
- clear_memory
- _MindLockRelease
- TestResolveAction
- TestScriptedLLM
- .record
- rank
- TestSay
- TalkBridge
- test_sprites.py
- SimpleEmbeddings
- run_server.sh
- setup_server.sh
- TestHostStartsAndStopsTheWorld
- .fresh
- compose
- os
- test_emotions.py
- TestTalkingDuringAMoment
- HybridMemorySystem
- setup_inhabitants.sh
- Changes made after the tasks, from review
- LifeEventLog
- chat_handler.py
- test_goal_system.py
- TestObserve
- defer_reason
- TestPredictionInTheBeat
- parse_basic_needs_from_json
- TestWorldWithALauncher
- resolve_consequences
- .test_named_progress_reaches_completion
- render_icon
- Inner Life Surfacing via Prompt Engineering
- TestHearingAcrossBeats
- make_mock_llm
- ._decide
- FakeProcess
- .get_goal_stats
- TestWorldFromEnv
- .decision_memory
- record_mood
- FakeBridge
- TestPredictionInMinecraft
- holds_key
- TestHeartLoop
- _StatusSink
- TestMemoryIntegrationFactory
- TestPromptTemplates
- TestAdminOnlyPages
- TestSurpriseOnTheTimeline

## God Nodes (most connected - your core abstractions)
1. `Person` - 188 edges
2. `GoalSystem` - 103 edges
3. `PlanningSystem` - 87 edges
4. `MaslowNeedsSystem` - 78 edges
5. `WorkingMemorySystem` - 76 edges
6. `UserDatabase` - 73 edges
7. `JenbinaHost` - 67 edges
8. `BeingStore` - 65 edges
9. `InnerMonologueSystem` - 64 edges
10. `handle_chat_interaction()` - 62 edges

## Surprising Connections (you probably didn't know these)
- `run_single_iteration_headless()` --semantically_similar_to--> `app.py Simulation Data Flow (6-step button-click pipeline + chat flow)`  [INFERRED] [semantically similar]
  core/simulation_runner.py → CURRENT_ARCHITECTURE_DIAGRAMS.md
- `create_maslow_goal_setter()` --semantically_similar_to--> `Goal System Design`  [INFERRED] [semantically similar]
  core/needs/maslow_decision_chain.py → docs/plans/2026-02-07-goal-system-design.md
- `search_web()` --semantically_similar_to--> `query_llm_knowledge() (planned function)`  [INFERRED] [semantically similar]
  core/research/user_research.py → docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md
- `What is stored` --references--> `Situation`  [INFERRED]
  docs/plans/2026-11-17-minecraft-world-design.md → core/heartbeat/rhythm.py
- `Starting and stopping them` --references--> `WorldLauncher`  [INFERRED]
  docs/plans/2026-11-18-minecraft-inhabitants-design.md → core/environment/minecraft/launcher.py

## Import Cycles
- None detected.

## Communities (218 total, 84 thin omitted)

### Community 0 - "InnerMonologueSystem"
Cohesion: 0.06
Nodes (19): InnerMonologueSystem, InnerThought, ThoughtMode, Task 3: Recording helpers shared by both runners, make_emotions(), make_high_needs(), make_mock_llm(), make_needs() (+11 more)

### Community 1 - "_make_mock_llm"
Cohesion: 0.05
Nodes (6): _make_mock_llm(), _make_mock_llm_failing(), _make_mock_person(), TestCheckReturnGreetingIntegration, TestGenerateFirstGreeting, TestGenerateReturnGreeting

### Community 2 - "WorldLauncher"
Cohesion: 0.05
Nodes (10): WorldUnavailable, inhabitant_settings(), is_local(), port_open(), server_port(), WorldLauncher, watch(), Task 9: The inhabitants start and stop with her (+2 more)

### Community 3 - "CLAUDE.md Project Instructions"
Cohesion: 0.16
Nodes (29): CLAUDE.md Project Instructions, Code Conventions (PascalCase classes, snake_case funcs, dataclasses, LangChain chains, factory functions, type hints), Layered Architecture (UI -> Interaction -> Cognition -> Core -> DB -> LLM), Streamlit session_state Persistence, Current Architecture Diagrams, Database Schemas (Chroma collection, Neo4j graph, SQLite tables), Pure CSS/HTML Injection on Streamlit, Installation Guide (+21 more)

### Community 4 - "inject_pixel_css"
Cohesion: 0.15
Nodes (7): inject_pixel_css(), nav_icon_css(), 2. Device shell and visual language, Global Constraints, TestInjectCss, TestNavIcon, TestWideShell

### Community 6 - ".launcher"
Cohesion: 0.12
Nodes (4): LauncherCase, TestEnsureReady, TestStart, TestStop

### Community 7 - "Message"
Cohesion: 0.04
Nodes (8): choose_outreach_target(), Conversation, Message, TestOutreachTarget, TestConversation, TestMessage, TestConversation, TestMessage

### Community 8 - "autobiography.py"
Cohesion: 0.18
Nodes (11): _clamp(), Episode, episode_from_event(), episodes_from_events(), _lower_first(), _need_words(), _number(), _outcome_text() (+3 more)

### Community 9 - "SocialCognitionSystem"
Cohesion: 0.10
Nodes (5): PersonModel, RelationshipState, SocialCognitionSystem, How it works today, TestSocialCognitionSystem

### Community 10 - "app.py"
Cohesion: 0.10
Nodes (23): _latest_world(), main(), live_rail(), draw(), live_timeline(), draw(), _top_goal(), chat_refusal() (+15 more)

### Community 11 - "call_counter.py"
Cohesion: 0.08
Nodes (8): Attached, CallCounter, kind_of(), classify(), prompt_text(), ScriptedReply, TestTheBeatRemembers, invoke()

### Community 12 - "Design"
Cohesion: 0.08
Nodes (24): Actions, Anti-goals, Approaches, Code changes, Death, Design, Goals, Intent (+16 more)

### Community 13 - "InsightSystem"
Cohesion: 0.12
Nodes (5): InsightSystem, _make_mock_llm(), TestInsightSystem, TestPerPersonInsights, TestInsightAndResearchPrints

### Community 14 - "UserDatabase"
Cohesion: 0.05
Nodes (19): email_allowed(), get_limits(), _int(), load_limits(), message_refusal(), UsageLimits, get_cookie_key(), _get_credentials_path() (+11 more)

### Community 18 - "CuriositySystem"
Cohesion: 0.12
Nodes (4): CuriositySystem, NoveltyEvent, TestCuriositySystem, TestCuriosityFromSurprise

### Community 19 - "TestTalk"
Cohesion: 0.16
Nodes (3): chatty_voice(), scripted_voice(), TestTalk

### Community 20 - ".record_experience"
Cohesion: 0.09
Nodes (4): make_experience(), TestLearningSystem, TestLearningSystemReinforcement, experience_kwargs()

### Community 21 - "SelfNarrativeSystem"
Cohesion: 0.13
Nodes (3): NarrativeEvent, SelfNarrativeSystem, TestSelfNarrativeSystem

### Community 22 - "generate_return_greeting"
Cohesion: 0.17
Nodes (6): generate_proactive_message(), generate_return_greeting(), _make_mock_llm(), _make_mock_person(), TestGenerateProactiveMessage, TestGenerateReturnGreeting

### Community 23 - "test_evaluation.py"
Cohesion: 0.07
Nodes (16): LabelledAction, CreditingScore, current_resolvers(), decision_resolvers(), format_score(), invalid_decision(), _label(), labelled_decision() (+8 more)

### Community 24 - "make_mock_llm"
Cohesion: 0.20
Nodes (4): make_experience(), TestGoalIds, TestGoalSystemIntegration, TestGoalSystemProgress

### Community 25 - "say.test.js"
Cohesion: 0.15
Nodes (12): Task 2: Bridge hearing, Task 4: Bridge says a line and waits for the answer, createHearing(), drain(), cleanLine(), sayAndListen(), assert, test (+4 more)

### Community 26 - "core/__init__.py"
Cohesion: 0.04
Nodes (17): DynamicEventsSystem, Event, Venue, EnvironmentSimulator, EnvironmentState, Location, Neighborhood, PaloAltoLocationSystem (+9 more)

### Community 27 - "StreamCapture"
Cohesion: 0.11
Nodes (6): install_capture(), snapshot(), StreamCapture, TestBoundedBuffer, TestInstallCapture, TestStreamCapture

### Community 28 - "BeingStore"
Cohesion: 0.05
Nodes (8): account_key(), BeingStore, Lease, TestAdoption, StoreTestCase, TestStateAndEvents, TestTwoAccountsWithOneName, TestPersonState

### Community 29 - "get_llm"
Cohesion: 0.07
Nodes (12): LLM JSON Parsing via fix_llm_json, get_json_llm(), get_llm(), get_recommended_llm(), model_for(), timeout_from_env(), _run_research(), TestGetJsonLlm (+4 more)

### Community 30 - "simulation_runner.py"
Cohesion: 0.06
Nodes (23): get_world_state_summary(), BeatAbandoned, _canonical(), check_before_acting(), check_prediction(), _check_proactive_triggers(), credit_completed_plan(), _detect_location_from_action() (+15 more)

### Community 31 - "create_metadata_from_person_state"
Cohesion: 0.16
Nodes (4): basic_needs_to_json(), create_metadata_from_person_state(), TestBasicNeedsToJson, TestCreateMetadataFromPersonState

### Community 32 - "GoalSystem"
Cohesion: 0.15
Nodes (8): GoalSystem, Goal System Design, Goal Generation Prompt (needs, traits, emotions, lessons -> up to 3 goals), Goal Horizons (short / mid / long-term), Hybrid Goal Progress Tracking, Milestone Check Prompt (achieved + explanation), TestGoalSystem, TestGoalSystemSerialization

### Community 33 - "PlanningSystem"
Cohesion: 0.09
Nodes (6): PlanningSystem, Planning System Design, Multi-step Chain-of-Thought Planning, Plan Step Completion Detection & Replan Trigger, TestPlanningSystem, TestPlanningSystemCreation

### Community 34 - "host.py"
Cohesion: 0.15
Nodes (14): beats_today(), effective_interval(), _elapsed(), is_night(), lost_time(), next_beat_at(), RhythmConfig, should_fall_asleep() (+6 more)

### Community 37 - "test_prediction.py"
Cohesion: 0.08
Nodes (13): _chance(), compare(), Comparison, full_needs(), improved_needs(), _need_name(), Outcome, parse_prediction() (+5 more)

### Community 38 - "_invoke_and_parse"
Cohesion: 0.19
Nodes (4): _invoke_and_parse(), _make_mock_llm(), TestCreateActionDecisionChain, TestInvokeAndParse

### Community 39 - "LearningSystem"
Cohesion: 0.07
Nodes (6): Experience, LearningSystem, make_mock_llm(), TestDecisionFields, TestExperience, TestLearningSystemExtraction

### Community 40 - "WorkingMemorySystem"
Cohesion: 0.05
Nodes (19): WorkingMemoryItem, WorkingMemorySystem, Critical Missing Flow Components (gap analysis), Working Memory Design, Focus Tied to Sleep Need, Salience-Based Working Memory Buffer (3-7 items), make_needs(), TestBufferCapacity (+11 more)

### Community 41 - "actions.js"
Cohesion: 0.19
Nodes (29): approachPlayer(), carried(), count(), craft(), craftOnce(), done(), drink(), eat() (+21 more)

### Community 42 - "EventLog"
Cohesion: 0.21
Nodes (5): EventLog, record_surprise(), Global Constraints, Timeline UI Implementation Plan, TestHeadlessRunnerEvents

### Community 44 - "TestSocialInteractionTracker"
Cohesion: 0.05
Nodes (7): infer_emotional_tone(), SocialInteraction, SocialInteractionTracker, TestInferEmotionalTone, TestPromptWithoutNames, TestSocialInteraction, TestSocialInteractionTracker

### Community 48 - "ChromaMemoryManager"
Cohesion: 0.11
Nodes (5): ChromaMemoryManager, test_current_memory(), test_memory(), test_conversation_retrieval(), test_sender_receiver_functionality()

### Community 49 - "ScriptedLLM"
Cohesion: 0.09
Nodes (9): _bullets(), _intention(), _number(), _plan_line(), ScriptedLLM, _section(), suits_time(), _urgent() (+1 more)

### Community 50 - "handle_chat_interaction"
Cohesion: 0.14
Nodes (7): handle_chat_interaction(), Task 4: Return the insight text, not the prompt injection, _make_mock_st(), TestChatRecall, TestHandleChatInteraction, TestRecallStaysWithItsOwner, chat()

### Community 52 - "PlanStep"
Cohesion: 0.11
Nodes (5): PlanStep, TestStructuredDecision, TestMalformedStepTexts, make_step(), TestPlanStep

### Community 53 - "TestLesson"
Cohesion: 0.07
Nodes (3): Lesson, TestLearningSystemSerialization, TestLesson

### Community 55 - ".advance"
Cohesion: 0.07
Nodes (5): HostCase, TestLostTime, TestRealStakes, TestSleep, TestTurnsAndStepOnce

### Community 56 - "StepEvidence"
Cohesion: 0.17
Nodes (9): StepEvidence, experience(), llm_answering(), structured_plan(), system_with(), TestFollowingIsCheckedByStructure, TestHonestDeferral, TestStructuredSteps (+1 more)

### Community 57 - "MemoryEvent"
Cohesion: 0.07
Nodes (3): MemoryEvent, TestHybridMemorySystem, TestMemoryEvent

### Community 58 - "MinecraftWorld"
Cohesion: 0.07
Nodes (5): MinecraftBridge, MinecraftWorld, Outcome, _set_need(), Scene

### Community 59 - "UserDatabase"
Cohesion: 0.04
Nodes (13): UserDatabase, _get_user_db(), Task 1: Events table in UserDatabase, TestEventLog, TestCountRecentMessages, TestAdminMessageCounts, TestEvents, TestIsolation (+5 more)

### Community 60 - "compute_metrics"
Cohesion: 0.07
Nodes (20): _acted(), action_metrics(), _agreement(), compute_metrics(), _events(), format_table(), walk(), goal_and_plan_metrics() (+12 more)

### Community 61 - "JenbinaHost"
Cohesion: 0.08
Nodes (3): JenbinaHost, Task 6: The host, Task 7: Standalone runner

### Community 62 - "chat.py"
Cohesion: 0.09
Nodes (13): _hostname(), is_admin(), is_local_request(), render_debug_controls(), render_dynamic_events(), render_environment_sidebar(), render_full_sidebar(), render_location_exploration() (+5 more)

### Community 63 - "test_timeline.py"
Cohesion: 0.14
Nodes (7): make_thought(), record_action(), record_goal_changes(), record_move(), record_thought(), snapshot_goals(), TestRecording

### Community 64 - "Pixel Art UI Redesign"
Cohesion: 0.40
Nodes (4): Goal, Out of scope, Pixel Art UI Redesign, Problem

### Community 65 - "build.py"
Cohesion: 0.17
Nodes (9): check(), _file_matches(), main(), _pixels(), png_bytes(), render_all(), write_all(), Task 5: Build CLI, committed assets and path helpers (+1 more)

### Community 66 - "pytest"
Cohesion: 0.17
Nodes (4): Task 12: E2E tests, docs and the knowledge graph, _run_one_iteration(), sim_page(), TestFeedbackLoop

### Community 68 - "package.json"
Cohesion: 0.11
Nodes (22): dependencies, mineflayer@4.39.0, mineflayer-collectblock@1.6.0, mineflayer-pathfinder@2.4.5, vec3@0.1.10, description, engines, node (+14 more)

### Community 70 - "test_real_stakes.py"
Cohesion: 0.09
Nodes (13): nap_sleep_credit(), _drain_between(), fresh(), live(), steady(), TestANeglectedDay, TestAWellFedDay, TestBodyChangesAndLine (+5 more)

### Community 71 - "Deep Emotional Mirror Implementation Plan"
Cohesion: 0.12
Nodes (17): Plan Document Format (Goal/Architecture/Tech Stack/Tasks with files, steps, tests, commit), Superpowers executing-plans Workflow, build_search_query(), generate_user_dossier(), parse_research_results(), research_user(), search_web(), Background User Research -> Psychological Dossier (+9 more)

### Community 72 - "Plan"
Cohesion: 0.14
Nodes (5): format_places(), Plan, plan_evidence(), TestEvidenceAndFinishing, one_step_plan()

### Community 73 - "with"
Cohesion: 0.05
Nodes (38): jobs, test, python-version, name, on, pull_request, permissions, contents (+30 more)

### Community 74 - "make_owner_id"
Cohesion: 0.16
Nodes (5): make_owner_id(), owner_is_dead(), _pid_namespace(), TestLease, TestOwnerIdentity

### Community 75 - "world_from_env"
Cohesion: 0.08
Nodes (18): clean_line(), _read_answer(), Voice, repo_root(), _talks_per_day(), world_from_env(), File Structure, Global Constraints (+10 more)

### Community 77 - "File Structure"
Cohesion: 0.20
Nodes (9): File Structure, Global Constraints, Pixel Art UI Implementation Plan, Review Focus, Task 10: Visual verification and e2e, Task 1: Palette and compositor, Task 3: Props, effects and the action states, Task 8: Chat avatars (+1 more)

### Community 78 - "WeatherData"
Cohesion: 0.07
Nodes (11): TimeData, WeatherData, _mood_factors(), season(), simulated_world_state(), time_of_day(), _weather(), make() (+3 more)

### Community 79 - "steps"
Cohesion: 0.07
Nodes (28): JENBINA_SKIP_AUTH, OPENAI_API_KEY, environment, runs-on, steps, timeout-minutes, iterations_per_test, default (+20 more)

### Community 80 - "pixel_theme.py"
Cohesion: 0.08
Nodes (13): _data_uri(), dialog_html(), icon_html(), portrait_caption_html(), sprite_html(), stage_pill_html(), _css_token(), icon_path() (+5 more)

### Community 81 - "Person"
Cohesion: 0.05
Nodes (16): update_all_needs(), BeingStateError, build_person(), Person, Task 5: Building her, and moving the existing Jenbina, TestMalformedWorldDescription, TestSelfReflectionInTheAssessment, TestTheChatRemembers (+8 more)

### Community 82 - "scene.py"
Cohesion: 0.07
Nodes (28): inhabitant_key(), _known_lines(), _article(), available_actions(), best_food(), build_scene(), build_world_state(), celsius() (+20 more)

### Community 83 - ".run_iteration"
Cohesion: 0.08
Nodes (9): HeadlessFixture, TestAfterTheAction, TestHeadlessParity, TestHeadlessProactive, TestSafetyGate, check(), TestSleepGate, TestStructuredDecisionInTheBeat (+1 more)

### Community 84 - "Jenbina's Minecraft world"
Cohesion: 0.13
Nodes (12): Checking it by hand, Company, Jenbina's Minecraft world, Requirements, Run, Set up, once, Settings, The world's rules (+4 more)

### Community 85 - "HostCase"
Cohesion: 0.07
Nodes (6): BeatFailed, TestBeats, undecided(), reflecting(), TestOwnership, TestUnreadableState

### Community 86 - "observation"
Cohesion: 0.22
Nodes (4): labels(), observation(), TestAvailableActions, TestPlaceAndScene

### Community 87 - "timeline/__init__.py"
Cohesion: 0.19
Nodes (15): format_duration(), lessons_text(), make_action(), make_gap(), make_goal(), make_mood(), make_move(), make_sleep() (+7 more)

### Community 89 - "unavailable_notes"
Cohesion: 0.14
Nodes (4): unavailable_notes(), walk(), StandInChatModel, TestLiveCounting

### Community 90 - ".manager"
Cohesion: 0.18
Nodes (5): ManagerTestCase, TestDegradedStore, TestRecallIsPrivate, TestSemanticRecall, WordEmbeddings

### Community 92 - "Inhabitants: someone to talk to in her Minecraft world"
Cohesion: 0.09
Nodes (22): Anti-goals, Approaches, Code changes, Cost, Goals, Hearing, Her voice, How it works today (+14 more)

### Community 93 - "typing"
Cohesion: 0.06
Nodes (15): _bounded_reflection(), process_action_decision(), format_destinations(), _as_bool(), check_asimov_compliance(), decision_confidence(), known_location_names(), fix_llm_json() (+7 more)

### Community 94 - "MaslowNeedsSystem"
Cohesion: 0.02
Nodes (20): action_effects(), analyze_maslow_progress(), create_maslow_action_executor(), create_maslow_decision_chain(), create_maslow_goal_setter(), _hours_text(), MaslowNeed, MaslowNeedsSystem (+12 more)

### Community 95 - "voice_prompt"
Cohesion: 0.16
Nodes (4): _state_lines(), voice_prompt(), StrictPerson, TestVoicePrompt

### Community 96 - "test_type"
Cohesion: 0.08
Nodes (25): test_type, jobs, test, name, on, push, workflow_dispatch, branches (+17 more)

### Community 97 - "replay.py"
Cohesion: 0.09
Nodes (18): attach(), _beat(), bind_decay_to(), _counts(), _difference(), _event_summary(), _fall_asleep(), _look_back() (+10 more)

### Community 98 - "bridge.js"
Cohesion: 0.15
Nodes (22): act(), BRIDGE_PORT, BridgeError, hearing, http, leave(), log(), login() (+14 more)

### Community 99 - "DaySummary"
Cohesion: 0.14
Nodes (5): ago(), DaySummary, format_memories(), MemoryDayBook, TestStore

### Community 100 - "saved_state"
Cohesion: 0.13
Nodes (9): adopt_existing(), AdoptionReport, choose_user_to_adopt(), _experience_count(), _import_partner(), _read_state(), saved_state(), TestAdoptionSafety (+1 more)

### Community 102 - "test_rail.py"
Cohesion: 0.28
Nodes (5): HeartStatus, heartbeat_lines(), status(), TestHeartbeatAndMind, TestRequestedStep

### Community 104 - "test_pixel_ui.py"
Cohesion: 0.08
Nodes (26): display_jenbina_image(), _portrait_path(), render_emotion_chips(), render_mood_indicator(), render_needs_bars(), Tamagotchi UI Implementation Plan, Tamagotchi UI Redesign Design Doc, Playful Tamagotchi Aesthetic (cream #FFF8F0, coral #FF8FAB, red->yellow->green bars, pulse on critical) (+18 more)

### Community 105 - "StatusRail"
Cohesion: 0.07
Nodes (14): env_line_html(), NullRail, StatusRail, _weather_icon(), Task 9: The Streamlit runner updates the rail and records events instead of rendering, Anti-goals (what would make this a failure even if it works), Decisions made while writing this (my calls, open to change), Goal (+6 more)

### Community 106 - "Step"
Cohesion: 0.23
Nodes (7): decide(), Step, tick_and_stop(), asleep(), awake(), TestAsleep, TestAwake

### Community 108 - "steps"
Cohesion: 0.08
Nodes (23): environment, runs-on, steps, timeout-minutes, JENBINA_SKIP_AUTH, OPENAI_API_KEY, jobs, e2e (+15 more)

### Community 109 - "words.js"
Cohesion: 0.18
Nodes (17): GONE, OVERRUN, runRoutine(), settle(), assert, test, bestTool(), DIRECTIONS (+9 more)

### Community 111 - "Design"
Cohesion: 0.11
Nodes (18): 1. One owner, 2. One record, 3. The rhythm, 4. Sleep, 5. Lost time, 6. Chat, 7. Many people, one Jenbina, 8. The home screen (+10 more)

### Community 113 - ".ready"
Cohesion: 0.12
Nodes (4): InhabitantsCase, TestInhabitants, TestInhabitantsWatch, TestInhabitantsWatcher

### Community 114 - "ChatTurn"
Cohesion: 0.09
Nodes (18): analyze_emotion_impact(), ChatTurn, check_injection(), check_return_greeting(), ensure_greeting(), _feel_and_credit(), _get_user_db_and_id(), _get_user_display_name() (+10 more)

### Community 115 - "Jenbina Blob Character"
Cohesion: 0.50
Nodes (4): Jenbina Favicon (assets/favicon.png), Content/Happy Expression (soft smile, round eyes), Jenbina Blob Character, Streamlit Page Icon / Browser Tab Favicon

### Community 116 - "requirements.txt Dependency Manifest"
Cohesion: 0.14
Nodes (24): .coveragerc coverage config, .env.example template, GitHub Actions Workflows README, Playwright E2E Tests Workflow, JENBINA_SKIP_AUTH E2E Auth Bypass Flag, Feedback Loop E2E Test Workflow, Run Unit Tests Workflow (PR gate), Codecov Coverage Upload (+16 more)

### Community 118 - "observe.js"
Cohesion: 0.14
Nodes (20): ANIMALS, biomeAt(), CRAFT_WHITELIST, craftable(), FOODS, HOSTILES, inventoryCounts(), isSheltered() (+12 more)

### Community 120 - "Blade Runner 2049 Theme Redesign"
Cohesion: 0.12
Nodes (15): 1. Palette, 2. Type, 3. Shell, 4. Timeline, 5. Status rail, 7. Sidebar and tab icon, Anti-goals (what would make this a failure even if it works), Blade Runner 2049 Theme Redesign (+7 more)

### Community 121 - "CognitiveProcess"
Cohesion: 0.23
Nodes (3): CognitiveProcess, _make_mock_llm(), TestCognitiveProcess

### Community 123 - "shared_init.py"
Cohesion: 0.11
Nodes (11): render_user_header(), _adopt_user_id(), _build_host(), get_host(), init_llm(), init_session_state(), require_auth(), save_person_state() (+3 more)

### Community 126 - "make_mock_llm"
Cohesion: 0.12
Nodes (9): make_experience(), make_mock_llm(), make_plan(), TestPlan, TestPlanningSystemEvaluation, TestPlanningSystemIntegration, TestPlanningSystemReplan, TestPlanningSystemStats (+1 more)

### Community 128 - "MetaCognitiveSystem"
Cohesion: 0.29
Nodes (3): MetaCognitiveSystem, _process(), TestReflectAndSuggest

### Community 133 - "_manager"
Cohesion: 0.27
Nodes (4): _collection_with(), _manager(), TestClearMemory, TestMemoryPrintsNoContent

### Community 136 - "WorldState"
Cohesion: 0.03
Nodes (16): create_action_decision_chain(), create_asimov_check_system(), create_meta_cognitive_action_chain(), create_state_analysis_system(), create_world_description_system(), WorldState, BasicNeeds, create_basic_needs_chain() (+8 more)

### Community 137 - "build_env"
Cohesion: 0.16
Nodes (5): Task 10: The headless runner records the same events, TestTheBeat, build_env(), _plan_fixture(), TestPlanCompletionEvents

### Community 140 - "two_people"
Cohesion: 0.21
Nodes (5): CapturingLLM, chat(), TestAChatLeavesNothingInSharedState, TestNothingCrossesBetweenPeople, two_people()

### Community 141 - "time"
Cohesion: 0.09
Nodes (11): main(), _free_port(), streamlit_server(), _wait_for_server(), Test Suite README, main(), run_chain_tests(), run_specific_test() (+3 more)

### Community 143 - "timeline.py"
Cohesion: 0.05
Nodes (37): action_icon(), delta_badge_html(), event_html(), marker_html(), avatar_path(), action_details_text(), build_timeline(), _event_row_html() (+29 more)

### Community 144 - "parse_consolidation"
Cohesion: 0.25
Nodes (5): consolidation_prompt(), look_back(), parse_consolidation(), PendingDay, TestDay

### Community 145 - "hunt.test.js"
Cohesion: 0.06
Nodes (20): ACTIONS, createSession(), join(), start(), sessionEnded(), assert, { EventEmitter }, test (+12 more)

### Community 146 - "TestBridgeClient"
Cohesion: 0.23
Nodes (3): FakeResponse, TestBridgeClient, opener()

### Community 148 - "TestCheckInjectionBlock"
Cohesion: 0.06
Nodes (7): build_system_message(), make_refusal_response(), TestBuildSystemMessage, TestCheckInjectionBlock, TestCheckInjectionClean, TestCheckInjectionWarn, TestMakeRefusalResponse

### Community 149 - "learning_system.py"
Cohesion: 0.17
Nodes (4): decision_ids(), decision_plan_step(), new_lesson_id(), TestPersonSelfNarrativeSerialization

### Community 151 - "build_scene"
Cohesion: 0.19
Nodes (3): talks(), TestPlayersInTheScene, with_players()

### Community 153 - "meta_cognition.py"
Cohesion: 0.23
Nodes (4): MetaCognitiveInsight, _shorten(), TestBoundedHistory, TestMetaCognitiveInsight

### Community 155 - "render_sheet"
Cohesion: 0.24
Nodes (3): render_sheet(), TestActionSheets, TestEmotionSheets

### Community 158 - "at"
Cohesion: 0.30
Nodes (4): make_day_review(), action(), at(), TestEpisodes

### Community 159 - "TestHomeScreen"
Cohesion: 0.18
Nodes (4): ChatRefused, TestHomeScreen, fragment(), decorate()

### Community 160 - "clear_memory"
Cohesion: 0.21
Nodes (5): clear_memory(), main(), MemoryStoreUnavailable, TestClearMemory, TestTheScriptOpensThePersistentStore

### Community 165 - ".record"
Cohesion: 0.23
Nodes (5): make_plan(), next_step_description(), record_plan_finished(), record_plan_step(), record_replan()

### Community 166 - "rank"
Cohesion: 0.29
Nodes (4): day_start(), rank(), episode(), TestRecall

### Community 169 - "test_sprites.py"
Cohesion: 0.09
Nodes (7): _frame(), all_layers(), TestArtLayers, TestPalette, TestPaths, TestPortraits, TestTimelineIcons

### Community 174 - ".fresh"
Cohesion: 0.22
Nodes (3): Situation, TestSituation, TestSavedWorldMemory

### Community 175 - "compose"
Cohesion: 0.22
Nodes (5): compose(), frame_layers(), render_frame(), Task 2: Body, hair, faces and the emotion states, TestCompose

### Community 176 - "os"
Cohesion: 0.05
Nodes (5): check_chromadb_status(), clear_chromadb(), NotHostingError, process_host(), _Rerun

### Community 178 - "TestTalkingDuringAMoment"
Cohesion: 0.19
Nodes (8): TestTalkingDuringAMoment, chat(), during_the_beat(), during_the_beat(), _generate(), during_the_beat(), llm_fails(), during_the_beat()

### Community 179 - "HybridMemorySystem"
Cohesion: 0.11
Nodes (9): ConversationMemory, HybridMemorySystem, LocationNode, PersonNode, create_memory_integration(), example_usage(), MemoryIntegration, Entity-Relationship Model (Person / Needs / Memory / Environment / Cognition) (+1 more)

### Community 181 - "Changes made after the tasks, from review"
Cohesion: 0.29
Nodes (4): Changes made after the tasks, from review, Decisions this plan makes inside the spec's "left to the builder", Heartbeat Implementation Plan, Review Focus

### Community 183 - "chat_handler.py"
Cohesion: 0.08
Nodes (12): _build_subsystem_context(), _chat_avatar(), format_recalled_memories(), generate_first_greeting(), history_context(), recalled_memories(), _summary_field(), _when_said() (+4 more)

### Community 187 - "defer_reason"
Cohesion: 0.19
Nodes (5): _canonical(), defer_reason(), step_text(), valid_category(), valid_place()

### Community 191 - "TestWorldWithALauncher"
Cohesion: 0.15
Nodes (3): ProviderCase, TestRealStakesInMinecraft, TestWorldWithALauncher

### Community 192 - "resolve_consequences"
Cohesion: 0.12
Nodes (7): Consequences, match_action_key(), resolve_action_key(), resolve_consequences(), resolve_destination(), TestActionKeywordMatch, TestResolveConsequences

### Community 194 - "render_icon"
Cohesion: 0.33
Nodes (3): render_icon(), Task 4: Icons, TestIcons

### Community 195 - "Inner Life Surfacing via Prompt Engineering"
Cohesion: 0.27
Nodes (9): Safety Constraints (Asimov check chain + guardrails), JENBINA_SYSTEM_PROMPT, Deep Emotional Mirror Design Doc, Deep Emotional Mirror (Wow Effect), LLM-Generated Greetings (first-time & returning), Inner Life Surfacing via Prompt Engineering, Insight Generation (one deep observation), Model Split: GPT-5.2 user-facing, GPT-5-nano JSON internals (+1 more)

### Community 198 - "make_mock_llm"
Cohesion: 0.21
Nodes (3): make_mock_llm(), TestGoalSystemFormatting, TestGoalSystemGeneration

## Ambiguous Edges - Review These
- `research_user()` → `query_llm_knowledge() (planned function)`  [AMBIGUOUS]
  docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md · relation: calls

## Knowledge Gaps
- **7 isolated node(s):** `Single-Column Tamagotchi Screen Layout`, `Three-Tier Information Hierarchy`, `Streamlit Page Icon / Browser Tab Favicon`, `.coveragerc coverage config`, `Pytest Coverage PR Comment (MishaKav action)` (+2 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1824 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **84 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Person` connect `Person` to `InnerMonologueSystem`, `_make_mock_llm`, `CLAUDE.md Project Instructions`, `Message`, `SocialCognitionSystem`, `InsightSystem`, `TestLegacyPerson`, `TestPerson`, `core/__init__.py`, `GoalSystem`, `PlanningSystem`, `host.py`, `TestMemoryIntegration`, `WorkingMemorySystem`, `TestMemoryIntegration`, `TestSocialInteractionTracker`, `PlanStep`, `EmotionSystem`, `StepEvidence`, `test_real_stakes.py`, `Deep Emotional Mirror Implementation Plan`, `world_from_env`, `HostCase`, `observation`, `typing`, `MaslowNeedsSystem`, `voice_prompt`, `replay.py`, `saved_state`, `test_pixel_ui.py`, `StatusRail`, `Design`, `ChatTurn`, `WorldState`, `build_env`, `two_people`, `learning_system.py`, `meta_cognition.py`, `os`, `HybridMemorySystem`, `Changes made after the tasks, from review`, `TestWorldWithALauncher`, `._decide`, `holds_key`?**
  _High betweenness centrality (0.155) - this node is a cross-community bridge._
- **Are the 42 inferred relationships involving `Person` (e.g. with `adopt_existing()` and `_import_partner()`) actually correct?**
  _`Person` has 42 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Single-Column Tamagotchi Screen Layout`, `Three-Tier Information Hierarchy`, `Streamlit Page Icon / Browser Tab Favicon` to the rest of the system?**
  _7 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `InnerMonologueSystem` be split into smaller, more focused modules?**
  _Cohesion score 0.060542309490416085 - nodes in this community are weakly interconnected._
- **Why does `File Structure` connect `world_from_env` to `WorldLauncher`, `say.test.js`, `scene.py`?**
  _High betweenness centrality (0.075) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `GoalSystem` (e.g. with `MaslowNeedsSystem` and `Jenbina README`) actually correct?**
  _`GoalSystem` has 15 INFERRED edges - model-reasoned connections that need verification._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `research_user()` and `query_llm_knowledge() (planned function)`?**
  _Edge tagged AMBIGUOUS (relation: calls) - confidence is low._