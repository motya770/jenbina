# Graph Report - jenbina  (2026-12-19)

## Corpus Check
- 232 files · ~244,880 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 5, .ipynb 5, .example 1)

## Summary
- 5548 nodes · 13893 edges · 223 communities (134 shown, 89 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 1896 edges (avg confidence: 0.89)
- Token cost: 919,872 input · 0 output

## Graph Freshness
- Built from commit: `dadd6bca`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- InnerMonologueSystem
- _make_mock_llm
- WorldLauncher
- CLAUDE.md Project Instructions
- inject_pixel_css
- MetaCognitiveSystem
- .launcher
- Message
- test_autobiography.py
- SocialCognitionSystem
- streamlit
- MaslowNeed
- Design
- InsightSystem
- UserDatabase
- TestLegacyPerson
- TestPerson
- LearningSystem
- CuriositySystem
- TestTalk
- .record_experience
- SelfNarrativeSystem
- generate_return_greeting
- dataclasses
- make_mock_llm
- say.test.js
- PaloAltoLocationSystem
- StreamCapture
- BeingStore
- get_llm
- simulation_runner.py
- create_metadata_from_person_state
- GoalSystem
- PlanningSystem
- host.py
- TestEmotion
- TestMemoryIntegration
- test_prediction.py
- test_action_decision_chain.py
- TestExperience
- WorkingMemorySystem
- actions.js
- EventLog
- TestSocialInteractionTracker
- TestEmotionSystem
- make_goal
- Goal
- ChromaMemoryManager
- ScriptedLLM
- handle_chat_interaction
- Need
- Plan
- TestLesson
- EmotionSystem
- .advance
- StepEvidence
- MemoryEvent
- MinecraftWorld
- UserDatabase
- metrics.py
- JenbinaHost
- chat.py
- System Design Schema
- get_jenbina_image_for_emotion
- build.py
- pytest
- run_heartbeat.py
- package.json
- FirebaseAuth
- test_real_stakes.py
- Deep Emotional Mirror Implementation Plan
- event_html
- with
- WeatherData
- world_from_env
- test_simulation.py
- File Structure
- EnvironmentSimulator
- steps
- pixel_theme.py
- Person
- scene.py
- .run_iteration
- Jenbina's Minecraft world
- HostCase
- observation
- EventLog
- generate_proactive_message
- .manager
- TestLearningSystemFormatting
- Inhabitants: someone to talk to in her Minecraft world
- json
- MaslowNeedsSystem
- voice_prompt
- test_type
- replay.py
- bridge.js
- generate_first_greeting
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
- fix_llm_json
- make_plan
- shared_init.py
- TestLearningFromSurprise
- Calibration
- make_mock_llm
- TestHostLooksBack
- choose_outreach_target
- .test_full_learning_cycle
- _manager
- WorldState
- TestAdoption
- TestPeople
- .check_milestone
- two_people
- store.py
- TestUiExports
- timeline.py
- session.test.js
- hunt.test.js
- TestBridgeClient
- TestPerform
- TestCheckInjectionBlock
- record
- TestLearningSystemStats
- build_scene
- TestProfiles
- .from_dict
- .create_plan
- render_sheet
- TestHostLeavesTheWorld
- world.py
- TestHomeScreen
- clear_memory
- _MindLockRelease
- TestResolveAction
- TestInhabitantsWatch
- TestReplay
- .from_dict
- MinecraftBridge
- get_world_description
- test_sprites.py
- SimpleEmbeddings
- run_server.sh
- setup_server.sh
- LabelledAction
- .fresh
- compose
- os
- history_context
- TestTalkingDuringAMoment
- HybridMemorySystem
- setup_inhabitants.sh
- .test_near_identical_message_from_another_person_is_not_recalled
- test_chat_handler.py
- test_goal_system.py
- .store_message
- defer_reason
- TestPredictionInTheBeat
- parse_basic_needs_from_json
- test_minecraft_world.py
- resolve_consequences
- Minecraft world: Jenbina lives in a real place
- render_icon
- Inner Life Surfacing via Prompt Engineering
- TestScorer
- TestHearingAcrossBeats
- .format_goals_for_prompt
- InhabitantsCase
- FakeProcess
- .get_goal_stats
- match_action_key
- .get_planning_stats
- TestSelfReflectionInTheAssessment
- TestInhabitantsWatcher
- FakeBridge
- TestPredictionInMinecraft
- .person_key
- _StatusSink
- TestMemoryIntegrationFactory
- TestPromptTemplates
- WordEmbeddings
- inhabitant_settings
- TestAdminOnlyPages
- TestSurpriseOnTheTimeline
- format_table
- average

## God Nodes (most connected - your core abstractions)
1. `Person` - 194 edges
2. `GoalSystem` - 100 edges
3. `PlanningSystem` - 85 edges
4. `WorkingMemorySystem` - 76 edges
5. `MaslowNeedsSystem` - 75 edges
6. `UserDatabase` - 71 edges
7. `JenbinaHost` - 66 edges
8. `InnerMonologueSystem` - 64 edges
9. `handle_chat_interaction()` - 62 edges
10. `MetaCognitiveSystem` - 59 edges

## Surprising Connections (you probably didn't know these)
- `run_single_iteration_headless()` --semantically_similar_to--> `app.py Simulation Data Flow (6-step button-click pipeline + chat flow)`  [INFERRED] [semantically similar]
  core/simulation_runner.py → CURRENT_ARCHITECTURE_DIAGRAMS.md
- `create_maslow_goal_setter()` --semantically_similar_to--> `Goal System Design`  [INFERRED] [semantically similar]
  core/needs/maslow_decision_chain.py → docs/plans/2026-02-07-goal-system-design.md
- `search_web()` --semantically_similar_to--> `query_llm_knowledge() (planned function)`  [INFERRED] [semantically similar]
  core/research/user_research.py → docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md
- `Anti-goals (what would make this a failure even if it works)` --references--> `icon_html()`  [INFERRED]
  docs/plans/2026-10-28-timeline-ui-redesign.md → core/ui/pixel_theme.py
- `Task 9: Theme on every page, Streamlit config, remove old portraits` --references--> `inject_pixel_css()`  [INFERRED]
  docs/plans/2026-10-27-pixel-art-ui-implementation.md → core/ui/pixel_theme.py

## Import Cycles
- None detected.

## Communities (223 total, 89 thin omitted)

### Community 0 - "InnerMonologueSystem"
Cohesion: 0.06
Nodes (19): InnerMonologueSystem, InnerThought, ThoughtMode, Task 3: Recording helpers shared by both runners, make_emotions(), make_high_needs(), make_mock_llm(), make_needs() (+11 more)

### Community 1 - "_make_mock_llm"
Cohesion: 0.06
Nodes (5): _make_mock_llm(), _make_mock_llm_failing(), _make_mock_person(), TestCheckReturnGreetingIntegration, TestGenerateReturnGreeting

### Community 2 - "WorldLauncher"
Cohesion: 0.08
Nodes (7): is_local(), repo_root(), server_port(), WorldLauncher, watch(), Task 9: The inhabitants start and stop with her, TestHelpers

### Community 3 - "CLAUDE.md Project Instructions"
Cohesion: 0.17
Nodes (29): CLAUDE.md Project Instructions, Code Conventions (PascalCase classes, snake_case funcs, dataclasses, LangChain chains, factory functions, type hints), Layered Architecture (UI -> Interaction -> Cognition -> Core -> DB -> LLM), Current Architecture Diagrams, Database Schemas (Chroma collection, Neo4j graph, SQLite tables), Pure CSS/HTML Injection on Streamlit, Installation Guide, Environment API Keys (Eventbrite, Ticketmaster, Yelp, Google Places) (+21 more)

### Community 4 - "inject_pixel_css"
Cohesion: 0.08
Nodes (20): _chat_avatar(), delta_badge_html(), dialog_html(), inject_pixel_css(), avatar_path(), scroll_timeline_to_bottom(), Task 7: Simulation page renderers, 2. Device shell and visual language (+12 more)

### Community 5 - "MetaCognitiveSystem"
Cohesion: 0.07
Nodes (12): CognitiveProcess, MetaCognitiveInsight, MetaCognitiveSystem, _shorten(), _make_mock_llm(), _process(), TestBoundedHistory, TestCognitiveProcess (+4 more)

### Community 6 - ".launcher"
Cohesion: 0.12
Nodes (4): LauncherCase, TestEnsureReady, TestStart, TestStop

### Community 7 - "Message"
Cohesion: 0.06
Nodes (7): _import_partner(), Conversation, Message, TestConversation, TestMessage, TestConversation, TestMessage

### Community 8 - "test_autobiography.py"
Cohesion: 0.08
Nodes (25): _clamp(), consolidation_prompt(), DaySummary, Episode, episode_from_event(), episodes_from_events(), look_back(), _lower_first() (+17 more)

### Community 9 - "SocialCognitionSystem"
Cohesion: 0.12
Nodes (4): PersonModel, RelationshipState, SocialCognitionSystem, TestSocialCognitionSystem

### Community 10 - "streamlit"
Cohesion: 0.09
Nodes (19): _latest_world(), draw(), _top_goal(), portrait_caption_html(), _about_you_lines(), _card_title(), _goal_lines(), _lesson_lines() (+11 more)

### Community 11 - "MaslowNeed"
Cohesion: 0.05
Nodes (8): MaslowNeed, NeedCategory, NeedLevel, Task 3: Make her state fit one being, TestGrowthStageLadder, TestMaslowNeed, TestNeedsClock, TestAWellFedDay

### Community 12 - "Design"
Cohesion: 0.12
Nodes (16): Actions, Code changes, Death, Design, Leaving the world safely, Needs the world owns, Observation, Pieces (+8 more)

### Community 13 - "InsightSystem"
Cohesion: 0.11
Nodes (5): InsightSystem, _make_mock_llm(), TestInsightSystem, TestPerPersonInsights, TestInsightAndResearchPrints

### Community 14 - "UserDatabase"
Cohesion: 0.05
Nodes (20): email_allowed(), get_limits(), _int(), load_limits(), message_refusal(), UsageLimits, get_cookie_key(), _get_credentials_path() (+12 more)

### Community 17 - "LearningSystem"
Cohesion: 0.13
Nodes (4): LearningSystem, make_mock_llm(), TestLearningSystemExtraction, TestLearningSystemIntegration

### Community 18 - "CuriositySystem"
Cohesion: 0.13
Nodes (4): CuriositySystem, NoveltyEvent, TestCuriositySystem, TestCuriosityFromSurprise

### Community 19 - "TestTalk"
Cohesion: 0.14
Nodes (4): chatty_voice(), scripted_voice(), TalkCase, TestTalk

### Community 20 - ".record_experience"
Cohesion: 0.08
Nodes (5): decision_ids(), decision_plan_step(), make_experience(), TestLearningSystem, TestLearningSystemReinforcement

### Community 21 - "SelfNarrativeSystem"
Cohesion: 0.14
Nodes (3): NarrativeEvent, SelfNarrativeSystem, TestSelfNarrativeSystem

### Community 22 - "generate_return_greeting"
Cohesion: 0.25
Nodes (3): generate_return_greeting(), _make_mock_person(), TestGenerateReturnGreeting

### Community 23 - "dataclasses"
Cohesion: 0.13
Nodes (10): CreditingScore, current_resolvers(), decision_resolvers(), format_score(), _label(), Miss, score(), score_current() (+2 more)

### Community 24 - "make_mock_llm"
Cohesion: 0.28
Nodes (4): make_experience(), make_mock_llm(), TestGoalIds, TestGoalSystemProgress

### Community 25 - "say.test.js"
Cohesion: 0.18
Nodes (10): Task 2: Bridge hearing, Task 4: Bridge says a line and waits for the answer, createHearing(), drain(), cleanLine(), sayAndListen(), assert, setup() (+2 more)

### Community 27 - "StreamCapture"
Cohesion: 0.11
Nodes (6): install_capture(), snapshot(), StreamCapture, TestBoundedBuffer, TestInstallCapture, TestStreamCapture

### Community 28 - "BeingStore"
Cohesion: 0.06
Nodes (10): account_key(), BeingStore, Lease, Task 1: Storage for the being, Task 4b: Fixes from the review of Tasks 1 to 3, TestStore, StoreTestCase, TestLease (+2 more)

### Community 29 - "get_llm"
Cohesion: 0.16
Nodes (5): get_llm(), get_recommended_llm(), _run_research(), TestGetLlm, TestGetRecommendedLlm

### Community 30 - "simulation_runner.py"
Cohesion: 0.06
Nodes (21): _canonical(), check_before_acting(), _check_proactive_triggers(), credit_completed_plan(), _display_name(), get_person_dict(), held_back_outcome(), _keyword_pattern() (+13 more)

### Community 31 - "create_metadata_from_person_state"
Cohesion: 0.16
Nodes (4): basic_needs_to_json(), create_metadata_from_person_state(), TestBasicNeedsToJson, TestCreateMetadataFromPersonState

### Community 32 - "GoalSystem"
Cohesion: 0.14
Nodes (3): GoalSystem, TestGoalSystem, TestGoalSystemGeneration

### Community 33 - "PlanningSystem"
Cohesion: 0.09
Nodes (8): PlanningSystem, Planning System Design, Multi-step Chain-of-Thought Planning, Plan Step Completion Detection & Replan Trigger, TestWhatSheIsTold, TestPlanningSystem, TestPlanningSystemIntegration, TestPlanningSystemReplan

### Community 34 - "host.py"
Cohesion: 0.15
Nodes (11): beats_today(), effective_interval(), _elapsed(), is_night(), lost_time(), next_beat_at(), RhythmConfig, should_fall_asleep() (+3 more)

### Community 36 - "TestMemoryIntegration"
Cohesion: 0.10
Nodes (3): MemoryIntegration, Memory Integration Layer (semantic / relationship / temporal queries), TestMemoryIntegration

### Community 37 - "test_prediction.py"
Cohesion: 0.09
Nodes (13): _chance(), compare(), Comparison, full_needs(), improved_needs(), _need_name(), Outcome, parse_prediction() (+5 more)

### Community 38 - "test_action_decision_chain.py"
Cohesion: 0.09
Nodes (6): create_action_decision_chain(), _invoke_and_parse(), _make_mock_llm(), TestCreateActionDecisionChain, TestInvokeAndParse, TestMalformedWorldDescription

### Community 39 - "TestExperience"
Cohesion: 0.13
Nodes (3): Experience, TestDecisionFields, TestExperience

### Community 40 - "WorkingMemorySystem"
Cohesion: 0.06
Nodes (19): WorkingMemoryItem, WorkingMemorySystem, Critical Missing Flow Components (gap analysis), Working Memory Design, Focus Tied to Sleep Need, Salience-Based Working Memory Buffer (3-7 items), make_needs(), TestBufferCapacity (+11 more)

### Community 41 - "actions.js"
Cohesion: 0.17
Nodes (31): approachPlayer(), carried(), count(), craft(), craftOnce(), done(), drink(), eat() (+23 more)

### Community 42 - "EventLog"
Cohesion: 0.10
Nodes (10): EventLog, record_surprise(), Global Constraints, Task 10: The headless runner records the same events, Timeline UI Implementation Plan, build_env(), TestBodyStateReachesHerDecision, TestHeadlessRunnerEvents (+2 more)

### Community 44 - "TestSocialInteractionTracker"
Cohesion: 0.06
Nodes (7): infer_emotional_tone(), SocialInteraction, SocialInteractionTracker, TestInferEmotionalTone, TestPromptWithoutNames, TestSocialInteraction, TestSocialInteractionTracker

### Community 47 - "Goal"
Cohesion: 0.11
Nodes (7): Goal, new_goal_id(), Goal System Design, Goal Generation Prompt (needs, traits, emotions, lessons -> up to 3 goals), Goal Horizons (short / mid / long-term), Hybrid Goal Progress Tracking, Milestone Check Prompt (achieved + explanation)

### Community 48 - "ChromaMemoryManager"
Cohesion: 0.11
Nodes (5): ChromaMemoryManager, test_current_memory(), test_memory(), test_conversation_retrieval(), test_sender_receiver_functionality()

### Community 49 - "ScriptedLLM"
Cohesion: 0.06
Nodes (13): _bullets(), classify(), _number(), _plan_line(), prompt_text(), ScriptedLLM, ScriptedReply, _section() (+5 more)

### Community 50 - "handle_chat_interaction"
Cohesion: 0.19
Nodes (7): handle_chat_interaction(), Task 4: Return the insight text, not the prompt injection, TestTheChatRemembers, _make_mock_llm(), _make_mock_st(), TestChatRecall, TestHandleChatInteraction

### Community 52 - "Plan"
Cohesion: 0.09
Nodes (7): format_places(), Plan, PlanStep, TestStructuredDecision, make_step(), TestPlanStep, _plan_fixture()

### Community 55 - ".advance"
Cohesion: 0.08
Nodes (4): TestLostTime, TestRealStakes, TestSleep, TestTurnsAndStepOnce

### Community 56 - "StepEvidence"
Cohesion: 0.15
Nodes (9): StepEvidence, experience(), llm_answering(), structured_plan(), system_with(), TestFollowingIsCheckedByStructure, TestHonestDeferral, TestStructuredSteps (+1 more)

### Community 57 - "MemoryEvent"
Cohesion: 0.07
Nodes (3): MemoryEvent, TestHybridMemorySystem, TestMemoryEvent

### Community 58 - "MinecraftWorld"
Cohesion: 0.10
Nodes (3): MinecraftWorld, _set_need(), Scene

### Community 59 - "UserDatabase"
Cohesion: 0.05
Nodes (10): UserDatabase, Task 1: Events table in UserDatabase, Task 5: Building her, and moving the existing Jenbina, TestCountRecentMessages, TestAdminMessageCounts, TestEvents, TestListPersonStates, TestMessageOrdering (+2 more)

### Community 60 - "metrics.py"
Cohesion: 0.16
Nodes (14): _acted(), action_metrics(), _agreement(), compute_metrics(), _events(), goal_and_plan_metrics(), memory_metrics(), movement_metrics() (+6 more)

### Community 61 - "JenbinaHost"
Cohesion: 0.07
Nodes (8): JenbinaHost, Decisions this plan makes inside the spec's "left to the builder", File Structure, Heartbeat Implementation Plan, Review Focus, Task 10: End-to-end tests, docs, final check, Task 6: The host, Task 7: Standalone runner

### Community 62 - "chat.py"
Cohesion: 0.14
Nodes (7): _hostname(), is_admin(), is_local_request(), chat_refusal(), _streamlit(), TestAdmin, TestLocalRequest

### Community 63 - "System Design Schema"
Cohesion: 0.13
Nodes (3): DynamicEventsSystem, Event, Venue

### Community 64 - "get_jenbina_image_for_emotion"
Cohesion: 0.20
Nodes (8): get_jenbina_image_for_action(), get_jenbina_image_for_emotion(), 1. Sprite system, Goal, Out of scope, Pixel Art UI Redesign, Problem, Revision 2 — portrait + sprite, candy arcade palette

### Community 65 - "build.py"
Cohesion: 0.17
Nodes (9): check(), _file_matches(), main(), _pixels(), png_bytes(), render_all(), write_all(), Task 5: Build CLI, committed assets and path helpers (+1 more)

### Community 66 - "pytest"
Cohesion: 0.15
Nodes (4): Task 12: E2E tests, docs and the knowledge graph, _run_one_iteration(), sim_page(), TestFeedbackLoop

### Community 67 - "run_heartbeat.py"
Cohesion: 0.09
Nodes (9): LLM JSON Parsing via fix_llm_json, get_json_llm(), timeout_from_env(), live_llm(), main(), build_host(), TestGetJsonLlm, TestLlmTimeoutConfiguration (+1 more)

### Community 68 - "package.json"
Cohesion: 0.10
Nodes (24): dependencies, mineflayer@4.39.0, mineflayer-collectblock@1.6.0, mineflayer-pathfinder@2.4.5, vec3@0.1.10, description, engines, node (+16 more)

### Community 70 - "test_real_stakes.py"
Cohesion: 0.10
Nodes (10): _drain_between(), fresh(), live(), steady(), TestANeglectedDay, TestBodyChangesAndLine, TestDeprivationClock, TestHealthCost (+2 more)

### Community 71 - "Deep Emotional Mirror Implementation Plan"
Cohesion: 0.12
Nodes (17): Plan Document Format (Goal/Architecture/Tech Stack/Tasks with files, steps, tests, commit), Superpowers executing-plans Workflow, build_search_query(), generate_user_dossier(), parse_research_results(), research_user(), search_web(), Background User Research -> Psychological Dossier (+9 more)

### Community 72 - "event_html"
Cohesion: 0.10
Nodes (18): event_html(), marker_html(), 10. Code changes, 1. Pages, 2. Shell, 6. The runner, 7. Bug fixes in scope, 8. Error handling (+10 more)

### Community 73 - "with"
Cohesion: 0.05
Nodes (38): jobs, test, python-version, name, on, pull_request, permissions, contents (+30 more)

### Community 74 - "WeatherData"
Cohesion: 0.21
Nodes (5): TimeData, WeatherData, TestEnvironmentSimulator, TestTimeData, TestWeatherData

### Community 75 - "world_from_env"
Cohesion: 0.08
Nodes (17): clean_line(), inhabitant_key(), _known_lines(), _read_answer(), Voice, _talks_per_day(), world_from_env(), File Structure (+9 more)

### Community 77 - "File Structure"
Cohesion: 0.20
Nodes (9): File Structure, Global Constraints, Pixel Art UI Implementation Plan, Review Focus, Task 10: Visual verification and e2e, Task 1: Palette and compositor, Task 3: Props, effects and the action states, Task 8: Chat avatars (+1 more)

### Community 79 - "steps"
Cohesion: 0.07
Nodes (28): JENBINA_SKIP_AUTH, OPENAI_API_KEY, environment, runs-on, steps, timeout-minutes, iterations_per_test, default (+20 more)

### Community 80 - "pixel_theme.py"
Cohesion: 0.09
Nodes (13): _data_uri(), icon_html(), nav_icon_css(), sprite_html(), icon_path(), sprite_path(), Task 6: Pixel theme CSS and HTML helpers, 4. Error handling (+5 more)

### Community 81 - "Person"
Cohesion: 0.07
Nodes (12): update_all_needs(), build_person(), Person, How it works today, TestPersonCuriositySerialization, TestBuildPerson, TestBeingState, TestPersonSerializeConversations (+4 more)

### Community 82 - "scene.py"
Cohesion: 0.07
Nodes (27): Outcome, _article(), available_actions(), best_food(), build_world_state(), celsius(), _craft_label(), describe() (+19 more)

### Community 83 - ".run_iteration"
Cohesion: 0.08
Nodes (9): HeadlessFixture, TestAfterTheAction, TestHeadlessParity, TestHeadlessProactive, TestSafetyGate, check(), TestSleepGate, TestStructuredDecisionInTheBeat (+1 more)

### Community 84 - "Jenbina's Minecraft world"
Cohesion: 0.13
Nodes (12): Checking it by hand, Company, Jenbina's Minecraft world, Requirements, Run, Set up, once, Settings, The world's rules (+4 more)

### Community 85 - "HostCase"
Cohesion: 0.06
Nodes (10): BeingStateError, process_host(), BeatAbandoned, BeatFailed, HostCase, TestBeats, undecided(), reflecting() (+2 more)

### Community 86 - "observation"
Cohesion: 0.22
Nodes (4): labels(), observation(), TestAvailableActions, TestPlaceAndScene

### Community 87 - "EventLog"
Cohesion: 0.07
Nodes (29): format_duration(), lessons_text(), make_action(), make_body(), make_gap(), make_goal(), make_mood(), make_move() (+21 more)

### Community 89 - "generate_proactive_message"
Cohesion: 0.20
Nodes (3): generate_proactive_message(), TestGenerateProactiveMessage, chat()

### Community 90 - ".manager"
Cohesion: 0.24
Nodes (4): ManagerTestCase, TestDegradedStore, TestRecallIsPrivate, TestSemanticRecall

### Community 92 - "Inhabitants: someone to talk to in her Minecraft world"
Cohesion: 0.10
Nodes (21): Anti-goals, Approaches, Code changes, Cost, Goals, Hearing, How it works today, Inhabitants: someone to talk to in her Minecraft world (+13 more)

### Community 93 - "json"
Cohesion: 0.06
Nodes (17): _bounded_reflection(), process_action_decision(), format_destinations(), _parse_json_object(), EnvironmentState, known_location_names(), Location, Neighborhood (+9 more)

### Community 94 - "MaslowNeedsSystem"
Cohesion: 0.03
Nodes (12): analyze_maslow_progress(), create_maslow_action_executor(), create_maslow_decision_chain(), create_maslow_goal_setter(), nap_sleep_credit(), _hours_text(), MaslowNeedsSystem, TestActionCases (+4 more)

### Community 95 - "voice_prompt"
Cohesion: 0.16
Nodes (4): _state_lines(), voice_prompt(), StrictPerson, TestVoicePrompt

### Community 96 - "test_type"
Cohesion: 0.08
Nodes (25): test_type, jobs, test, name, on, push, workflow_dispatch, branches (+17 more)

### Community 97 - "replay.py"
Cohesion: 0.09
Nodes (18): _beat(), bind_decay_to(), _call_counts(), _counts(), _event_summary(), _fall_asleep(), _look_back(), new_being() (+10 more)

### Community 98 - "bridge.js"
Cohesion: 0.17
Nodes (20): act(), BRIDGE_PORT, BridgeError, hearing, http, leave(), log(), login() (+12 more)

### Community 99 - "generate_first_greeting"
Cohesion: 0.11
Nodes (3): generate_first_greeting(), TestGenerateFirstGreeting, TestGenerateFirstGreeting

### Community 100 - "saved_state"
Cohesion: 0.16
Nodes (6): AdoptionReport, choose_user_to_adopt(), _experience_count(), _read_state(), saved_state(), TestChooseUser

### Community 102 - "test_rail.py"
Cohesion: 0.20
Nodes (7): HeartStatus, heartbeat_lines(), render_heartbeat_card(), status(), TestAboutYouIsReadOnly, TestHeartbeatAndMind, TestRequestedStep

### Community 104 - "test_pixel_ui.py"
Cohesion: 0.07
Nodes (26): Streamlit session_state Persistence, update_system_stage(), stage_pill_html(), _css_token(), display_jenbina_image(), _portrait_path(), render_emotion_chips(), render_needs_bars() (+18 more)

### Community 105 - "StatusRail"
Cohesion: 0.10
Nodes (8): env_line_html(), NullRail, render_status_rail(), StatusRail, _weather_icon(), Task 9: The Streamlit runner updates the rail and records events instead of rendering, TestTimelineAndRail, TestStatusRail

### Community 106 - "Step"
Cohesion: 0.22
Nodes (7): decide(), Step, tick_and_stop(), asleep(), awake(), TestAsleep, TestAwake

### Community 108 - "steps"
Cohesion: 0.08
Nodes (23): environment, runs-on, steps, timeout-minutes, JENBINA_SKIP_AUTH, OPENAI_API_KEY, jobs, e2e (+15 more)

### Community 109 - "words.js"
Cohesion: 0.19
Nodes (16): GONE, OVERRUN, runRoutine(), settle(), assert, test, DIRECTIONS, hasSameOrBetterTool() (+8 more)

### Community 110 - "Autobiography"
Cohesion: 0.08
Nodes (5): ago(), Autobiography, format_memories(), LifeEventLog, TestHerMemoryHoldsOnlyHerOwnLife

### Community 111 - "Design"
Cohesion: 0.11
Nodes (18): 1. One owner, 2. One record, 3. The rhythm, 4. Sleep, 5. Lost time, 6. Chat, 7. Many people, one Jenbina, 8. The home screen (+10 more)

### Community 114 - "ChatTurn"
Cohesion: 0.09
Nodes (15): analyze_emotion_impact(), ChatTurn, check_return_greeting(), _feel_and_credit(), _get_user_db_and_id(), _get_user_display_name(), handle_user_input(), Task 8: Chat flow — inline input, outreach message types, chat mood events (+7 more)

### Community 115 - "Jenbina Blob Character"
Cohesion: 0.50
Nodes (4): Jenbina Favicon (assets/favicon.png), Content/Happy Expression (soft smile, round eyes), Jenbina Blob Character, Streamlit Page Icon / Browser Tab Favicon

### Community 116 - "requirements.txt Dependency Manifest"
Cohesion: 0.18
Nodes (20): .coveragerc coverage config, .env.example template, GitHub Actions Workflows README, Playwright E2E Tests Workflow, JENBINA_SKIP_AUTH E2E Auth Bypass Flag, Feedback Loop E2E Test Workflow, Run Unit Tests Workflow (PR gate), Codecov Coverage Upload (+12 more)

### Community 118 - "observe.js"
Cohesion: 0.21
Nodes (15): Task 3: Bridge sees players, ANIMALS, biomeAt(), blockIds(), CRAFT_WHITELIST, craftable(), FOODS, HOSTILES (+7 more)

### Community 120 - "Blade Runner 2049 Theme Redesign"
Cohesion: 0.12
Nodes (15): 1. Palette, 2. Type, 3. Shell, 4. Timeline, 5. Status rail, 7. Sidebar and tab icon, Anti-goals (what would make this a failure even if it works), Blade Runner 2049 Theme Redesign (+7 more)

### Community 121 - "fix_llm_json"
Cohesion: 0.12
Nodes (6): _as_bool(), check_asimov_compliance(), fix_llm_json(), TestFixLlmJson, build(), TestAsimovVerdictAsBool

### Community 122 - "make_plan"
Cohesion: 0.20
Nodes (3): make_plan(), TestPlan, TestPlanningSystemSerialization

### Community 123 - "shared_init.py"
Cohesion: 0.07
Nodes (20): main(), live_rail(), live_timeline(), draw(), NotHostingError, render_user_header(), ensure_greeting(), draw_guarded() (+12 more)

### Community 126 - "make_mock_llm"
Cohesion: 0.29
Nodes (4): make_experience(), make_mock_llm(), TestPlanningSystemEvaluation, TestPlanStepAnswer

### Community 133 - "_manager"
Cohesion: 0.39
Nodes (4): _collection_with(), _manager(), TestClearMemory, TestMemoryPrintsNoContent

### Community 136 - "WorldState"
Cohesion: 0.02
Nodes (18): create_asimov_check_system(), create_meta_cognitive_action_chain(), decision_confidence(), create_state_analysis_system(), get_world_state_summary(), WorldState, BasicNeeds, create_basic_needs_chain() (+10 more)

### Community 137 - "TestAdoption"
Cohesion: 0.13
Nodes (4): adopt_existing(), TestAdoption, TestAdoptionSafety, TestPersonState

### Community 140 - "two_people"
Cohesion: 0.18
Nodes (4): CapturingLLM, TestAChatLeavesNothingInSharedState, TestNothingCrossesBetweenPeople, two_people()

### Community 141 - "store.py"
Cohesion: 0.09
Nodes (9): port_open(), make_owner_id(), owner_is_dead(), _pid_namespace(), main(), _free_port(), streamlit_server(), _wait_for_server() (+1 more)

### Community 143 - "timeline.py"
Cohesion: 0.10
Nodes (13): action_icon(), action_details_text(), build_timeline(), _event_row_html(), first_sentence(), _hhmm(), _marker_text(), _number() (+5 more)

### Community 144 - "session.test.js"
Cohesion: 0.18
Nodes (8): createSession(), join(), start(), sessionEnded(), assert, fakeWorld(), world, test

### Community 145 - "hunt.test.js"
Cohesion: 0.07
Nodes (19): ACTIONS, assert, test, assert, { EventEmitter }, test, { Vec3 }, assert (+11 more)

### Community 146 - "TestBridgeClient"
Cohesion: 0.23
Nodes (3): FakeResponse, TestBridgeClient, opener()

### Community 148 - "TestCheckInjectionBlock"
Cohesion: 0.06
Nodes (9): build_system_message(), check_injection(), make_refusal_response(), Her voice, TestBuildSystemMessage, TestCheckInjectionBlock, TestCheckInjectionClean, TestCheckInjectionWarn (+1 more)

### Community 149 - "record"
Cohesion: 0.22
Nodes (3): longest_run(), record(), TestMetricFunctions

### Community 151 - "build_scene"
Cohesion: 0.16
Nodes (5): build_scene(), TalkBridge, talks(), TestPlayersInTheScene, with_players()

### Community 155 - "render_sheet"
Cohesion: 0.24
Nodes (3): render_sheet(), TestActionSheets, TestEmotionSheets

### Community 158 - "world.py"
Cohesion: 0.26
Nodes (6): _mood_factors(), season(), simulated_world_state(), time_of_day(), _weather(), make()

### Community 159 - "TestHomeScreen"
Cohesion: 0.26
Nodes (3): TestHomeScreen, fragment(), decorate()

### Community 167 - "MinecraftBridge"
Cohesion: 0.10
Nodes (3): MinecraftBridge, WorldUnavailable, TestSay

### Community 168 - "get_world_description"
Cohesion: 0.13
Nodes (8): get_world_description(), _format_current_events(), _format_location_details(), _format_mood_factors(), _format_nearby_locations(), _format_open_locations(), _format_time_details(), _format_weather_details()

### Community 169 - "test_sprites.py"
Cohesion: 0.10
Nodes (7): _frame(), all_layers(), TestArtLayers, TestPalette, TestPaths, TestPortraits, TestTimelineIcons

### Community 173 - "LabelledAction"
Cohesion: 0.22
Nodes (3): LabelledAction, invalid_decision(), labelled_decision()

### Community 175 - "compose"
Cohesion: 0.22
Nodes (5): compose(), frame_layers(), render_frame(), Task 2: Body, hair, faces and the emotion states, TestCompose

### Community 176 - "os"
Cohesion: 0.04
Nodes (16): Test Suite Workflow (push/manual), Testing Guidelines (unittest.TestCase, mock external services, tests mirror modules), check_chromadb_status(), clear_chromadb(), ConversationMemory, Test Suite README, Chain Tests README, Mock LLM invoke Pattern (+8 more)

### Community 177 - "history_context"
Cohesion: 0.27
Nodes (3): history_context(), _summary_field(), TestHistoryContext

### Community 178 - "TestTalkingDuringAMoment"
Cohesion: 0.17
Nodes (8): TestTalkingDuringAMoment, chat(), during_the_beat(), during_the_beat(), _generate(), during_the_beat(), llm_fails(), during_the_beat()

### Community 179 - "HybridMemorySystem"
Cohesion: 0.14
Nodes (6): HybridMemorySystem, LocationNode, PersonNode, create_memory_integration(), example_usage(), Entity-Relationship Model (Person / Needs / Memory / Environment / Cognition)

### Community 183 - "test_chat_handler.py"
Cohesion: 0.14
Nodes (6): _build_subsystem_context(), format_recalled_memories(), recalled_memories(), _when_said(), TestBuildSubsystemContext, TestRecalledMemories

### Community 187 - "defer_reason"
Cohesion: 0.31
Nodes (4): _canonical(), defer_reason(), valid_category(), valid_place()

### Community 191 - "test_minecraft_world.py"
Cohesion: 0.06
Nodes (7): ProviderCase, TestHostStartsAndStopsTheWorld, TestObserve, TestRealStakesInMinecraft, TestSavedWorldMemory, TestWorldFromEnv, TestWorldWithALauncher

### Community 192 - "resolve_consequences"
Cohesion: 0.16
Nodes (6): Consequences, _detect_location_from_action(), resolve_action_key(), resolve_consequences(), How it works today, TestResolveConsequences

### Community 193 - "Minecraft world: Jenbina lives in a real place"
Cohesion: 0.25
Nodes (8): Anti-goals, Approaches, Goals, Intent, Left to the builder, Minecraft world: Jenbina lives in a real place, Non-goals, Risks

### Community 194 - "render_icon"
Cohesion: 0.33
Nodes (3): render_icon(), Task 4: Icons, TestIcons

### Community 195 - "Inner Life Surfacing via Prompt Engineering"
Cohesion: 0.27
Nodes (9): Safety Constraints (Asimov check chain + guardrails), JENBINA_SYSTEM_PROMPT, Deep Emotional Mirror Design Doc, Deep Emotional Mirror (Wow Effect), LLM-Generated Greetings (first-time & returning), Inner Life Surfacing via Prompt Engineering, Insight Generation (one deep observation), Model Split: GPT-5.2 user-facing, GPT-5-nano JSON internals (+1 more)

## Ambiguous Edges - Review These
- `research_user()` → `query_llm_knowledge() (planned function)`  [AMBIGUOUS]
  docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md · relation: calls

## Knowledge Gaps
- **7 isolated node(s):** `Single-Column Tamagotchi Screen Layout`, `Three-Tier Information Hierarchy`, `Streamlit Page Icon / Browser Tab Favicon`, `.coveragerc coverage config`, `Pytest Coverage PR Comment (MishaKav action)` (+2 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1763 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **89 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Person` connect `Person` to `InnerMonologueSystem`, `_make_mock_llm`, `CLAUDE.md Project Instructions`, `MetaCognitiveSystem`, `Message`, `test_autobiography.py`, `SocialCognitionSystem`, `InsightSystem`, `TestLegacyPerson`, `TestPerson`, `GoalSystem`, `PlanningSystem`, `host.py`, `TestMemoryIntegration`, `test_action_decision_chain.py`, `WorkingMemorySystem`, `EventLog`, `.store_need_change_memory`, `TestSocialInteractionTracker`, `Goal`, `handle_chat_interaction`, `Plan`, `EmotionSystem`, `.advance`, `UserDatabase`, `JenbinaHost`, `test_real_stakes.py`, `Deep Emotional Mirror Implementation Plan`, `world_from_env`, `HostCase`, `observation`, `json`, `MaslowNeedsSystem`, `voice_prompt`, `replay.py`, `saved_state`, `test_rail.py`, `test_pixel_ui.py`, `StatusRail`, `Design`, `ChatTurn`, `choose_outreach_target`, `WorldState`, `TestAdoption`, `two_people`, `build_scene`, `os`, `HybridMemorySystem`, `test_minecraft_world.py`, `TestSelfReflectionInTheAssessment`, `.person_key`?**
  _High betweenness centrality (0.201) - this node is a cross-community bridge._
- **Are the 48 inferred relationships involving `Person` (e.g. with `adopt_existing()` and `_import_partner()`) actually correct?**
  _`Person` has 48 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Single-Column Tamagotchi Screen Layout`, `Three-Tier Information Hierarchy`, `Streamlit Page Icon / Browser Tab Favicon` to the rest of the system?**
  _7 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `InnerMonologueSystem` be split into smaller, more focused modules?**
  _Cohesion score 0.05948295584534431 - nodes in this community are weakly interconnected._
- **Why does `handle_chat_interaction()` connect `handle_chat_interaction` to `CLAUDE.md Project Instructions`, `inject_pixel_css`, `test_autobiography.py`, `SocialCognitionSystem`, `MaslowNeed`, `InsightSystem`, `SelfNarrativeSystem`, `create_metadata_from_person_state`, `TestSocialInteractionTracker`, `ChromaMemoryManager`, `EmotionSystem`, `chat.py`, `Deep Emotional Mirror Implementation Plan`, `event_html`, `pixel_theme.py`, `generate_proactive_message`, `json`, `test_pixel_ui.py`, `Autobiography`, `ChatTurn`, `WorldState`, `TestCheckInjectionBlock`, `os`, `.test_near_identical_message_from_another_person_is_not_recalled`, `test_chat_handler.py`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `GoalSystem` (e.g. with `MaslowNeedsSystem` and `Jenbina README`) actually correct?**
  _`GoalSystem` has 14 INFERRED edges - model-reasoned connections that need verification._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `research_user()` and `query_llm_knowledge() (planned function)`?**
  _Edge tagged AMBIGUOUS (relation: calls) - confidence is low._