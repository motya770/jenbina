# Graph Report - jenbina  (2026-12-19)

## Corpus Check
- 229 files · ~234,037 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 5, .ipynb 5, .example 1)

## Summary
- 5344 nodes · 13396 edges · 204 communities (128 shown, 76 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 1890 edges (avg confidence: 0.89)
- Token cost: 919,872 input · 0 output

## Graph Freshness
- Built from commit: `7ea22fb9`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- InnerMonologueSystem
- _make_mock_llm
- WorldLauncher
- CLAUDE.md Project Instructions
- inject_pixel_css
- MetaCognitiveSystem
- .ready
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
- ._advance_body
- test_action_decision_chain.py
- TestExperience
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
- Plan
- TestLesson
- EmotionSystem
- .advance
- core/__init__.py
- MemoryEvent
- MinecraftWorld
- UserDatabase
- metrics.py
- JenbinaHost
- TestMaslowNeedsSystem
- System Design Schema
- pixel_theme.py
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
- re
- test_simulation.py
- File Structure
- EnvironmentSimulator
- steps
- sprite_html
- Person
- scene.py
- .run_iteration
- Jenbina's Minecraft world
- HostCase
- test_minecraft_world.py
- EventLog
- generate_proactive_message
- .manager
- TestLearningSystemFormatting
- json
- MaslowNeedsSystem
- look_back
- test_type
- replay.py
- bridge.js
- generate_first_greeting
- saved_state
- TestRunnerInMinecraft
- TestUserDatabase
- TestBeatWithCompany
- test_pixel_ui.py
- StatusRail
- Step
- steps
- words.js
- Autobiography
- Design
- recent_conversation_window
- TestWorldWithALauncher
- ChatTurn
- Jenbina Blob Character
- Run Unit Tests Workflow (PR gate)
- main
- observe.js
- TestPlanningSystem
- Blade Runner 2049 Theme Redesign
- fix_llm_json
- make_plan
- shared_init.py
- learning_system.py
- make_mock_llm
- TestHostLooksBack
- choose_outreach_target
- .test_full_learning_cycle
- test_no_private_output.py
- create_basic_needs_chain
- TestAdoption
- TestPeople
- .check_milestone
- two_people
- os
- TestUiExports
- timeline.py
- adopt_existing
- hunt.test.js
- TestEvents
- TestPerform
- TestCheckInjectionBlock
- test_planning_system.py
- TestLearningSystemStats
- build_scene
- TestProfiles
- at
- clear_chromadb.py
- render_sheet
- TestHostLeavesTheWorld
- world.py
- TestHomeScreen
- clear_memory
- _MindLockRelease
- TestResolveAction
- TestPerPersonInsights
- build_person
- .from_dict
- MinecraftBridge
- get_world_description
- test_sprites.py
- SimpleEmbeddings
- run_server.sh
- setup_server.sh
- test_person_legacy.py
- .fresh
- compose
- unittest
- history_context
- TestTalkingDuringAMoment
- HybridMemorySystem
- setup_inhabitants.sh
- .test_near_identical_message_from_another_person_is_not_recalled
- _build_subsystem_context
- test_goal_system.py
- .store_message
- TestStateAndEvents
- TestResearchUser
- provider.py
- crediting.py
- render_icon
- Inner Life Surfacing via Prompt Engineering
- TestChainEdgeCases
- .format_goals_for_prompt
- .get_goal_stats
- .get_planning_stats
- TestSelfReflectionInTheAssessment
- TestGrowthStageLadder
- host.py

## God Nodes (most connected - your core abstractions)
1. `Person` - 201 edges
2. `GoalSystem` - 99 edges
3. `WorkingMemorySystem` - 76 edges
4. `UserDatabase` - 73 edges
5. `PlanningSystem` - 73 edges
6. `MaslowNeedsSystem` - 72 edges
7. `JenbinaHost` - 68 edges
8. `InnerMonologueSystem` - 64 edges
9. `handle_chat_interaction()` - 62 edges
10. `BeingStore` - 60 edges

## Surprising Connections (you probably didn't know these)
- `run_single_iteration_headless()` --semantically_similar_to--> `app.py Simulation Data Flow (6-step button-click pipeline + chat flow)`  [INFERRED] [semantically similar]
  core/simulation_runner.py → CURRENT_ARCHITECTURE_DIAGRAMS.md
- `create_maslow_goal_setter()` --semantically_similar_to--> `Goal System Design`  [INFERRED] [semantically similar]
  core/needs/maslow_decision_chain.py → docs/plans/2026-02-07-goal-system-design.md
- `search_web()` --semantically_similar_to--> `query_llm_knowledge() (planned function)`  [INFERRED] [semantically similar]
  core/research/user_research.py → docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md
- `7. Bug fixes in scope` --references--> `handle_chat_interaction()`  [INFERRED]
  docs/plans/2026-10-28-timeline-ui-redesign.md → core/interaction/chat_handler.py
- `Problem` --references--> `handle_chat_interaction()`  [INFERRED]
  docs/plans/2026-10-28-timeline-ui-redesign.md → core/interaction/chat_handler.py

## Import Cycles
- None detected.

## Communities (204 total, 76 thin omitted)

### Community 0 - "InnerMonologueSystem"
Cohesion: 0.06
Nodes (19): InnerMonologueSystem, InnerThought, ThoughtMode, Task 3: Recording helpers shared by both runners, make_emotions(), make_high_needs(), make_mock_llm(), make_needs() (+11 more)

### Community 1 - "_make_mock_llm"
Cohesion: 0.06
Nodes (5): _make_mock_llm(), _make_mock_llm_failing(), _make_mock_person(), TestCheckReturnGreetingIntegration, TestGenerateReturnGreeting

### Community 2 - "WorldLauncher"
Cohesion: 0.07
Nodes (9): inhabitant_settings(), is_local(), server_port(), WorldLauncher, watch(), Task 1: Try Mindcraft on this machine, Task 9: The inhabitants start and stop with her, Trial results (+1 more)

### Community 3 - "CLAUDE.md Project Instructions"
Cohesion: 0.14
Nodes (35): Playwright E2E Tests Workflow, JENBINA_SKIP_AUTH E2E Auth Bypass Flag, Feedback Loop E2E Test Workflow, CLAUDE.md Project Instructions, Code Conventions (PascalCase classes, snake_case funcs, dataclasses, LangChain chains, factory functions, type hints), Layered Architecture (UI -> Interaction -> Cognition -> Core -> DB -> LLM), Streamlit session_state Persistence, Current Architecture Diagrams (+27 more)

### Community 4 - "inject_pixel_css"
Cohesion: 0.09
Nodes (17): delta_badge_html(), dialog_html(), inject_pixel_css(), nav_icon_css(), avatar_path(), Task 7: Simulation page renderers, Review Focus, Task 11: The home screen, and removal of the Chat page and dead renderers (+9 more)

### Community 5 - "MetaCognitiveSystem"
Cohesion: 0.07
Nodes (14): decision_confidence(), CognitiveProcess, MetaCognitiveInsight, MetaCognitiveSystem, _parse_json_object(), _shorten(), _make_mock_llm(), _process() (+6 more)

### Community 6 - ".ready"
Cohesion: 0.05
Nodes (11): FakeBridge, FakeProcess, InhabitantsCase, LauncherCase, TestEnsureReady, TestInhabitants, broken(), TestInhabitantsWatch (+3 more)

### Community 7 - "Message"
Cohesion: 0.06
Nodes (6): _import_partner(), Conversation, Message, TestConversation, TestConversation, TestMessage

### Community 8 - "test_autobiography.py"
Cohesion: 0.08
Nodes (18): ago(), _clamp(), DaySummary, Episode, episode_from_event(), episodes_from_events(), format_memories(), _lower_first() (+10 more)

### Community 9 - "SocialCognitionSystem"
Cohesion: 0.06
Nodes (25): PersonModel, RelationshipState, SocialCognitionSystem, Anti-goals, Approaches, Code changes, Cost, Goals (+17 more)

### Community 10 - "streamlit"
Cohesion: 0.09
Nodes (20): HeartStatus, _about_you_lines(), _card_title(), _goal_lines(), heartbeat_lines(), _lesson_lines(), _plan_lines(), render_heartbeat_card() (+12 more)

### Community 11 - "MaslowNeed"
Cohesion: 0.05
Nodes (6): MaslowNeed, NeedCategory, NeedLevel, Task 3: Make her state fit one being, TestMaslowNeed, TestNeedsClock

### Community 12 - "Design"
Cohesion: 0.08
Nodes (24): Actions, Anti-goals, Approaches, Code changes, Death, Design, Goals, Intent (+16 more)

### Community 13 - "InsightSystem"
Cohesion: 0.18
Nodes (4): InsightSystem, _make_mock_llm(), TestInsightSystem, TestInsightAndResearchPrints

### Community 14 - "UserDatabase"
Cohesion: 0.05
Nodes (20): email_allowed(), get_limits(), _int(), load_limits(), message_refusal(), UsageLimits, get_cookie_key(), _get_credentials_path() (+12 more)

### Community 17 - "LearningSystem"
Cohesion: 0.10
Nodes (6): Experience, LearningSystem, make_mock_llm(), TestDecisionFields, TestLearningSystemExtraction, TestLearningSystemIntegration

### Community 18 - "CuriositySystem"
Cohesion: 0.15
Nodes (3): CuriositySystem, NoveltyEvent, TestCuriositySystem

### Community 19 - "TestTalk"
Cohesion: 0.08
Nodes (6): chatty_voice(), scripted_voice(), TalkCase, TestHearingAcrossBeats, TestTalk, TestVoice

### Community 20 - ".record_experience"
Cohesion: 0.09
Nodes (4): decision_ids(), make_experience(), TestLearningSystem, TestLearningSystemReinforcement

### Community 21 - "SelfNarrativeSystem"
Cohesion: 0.13
Nodes (4): NarrativeEvent, SelfNarrativeSystem, TestPersonSelfNarrativeSerialization, TestSelfNarrativeSystem

### Community 22 - "generate_return_greeting"
Cohesion: 0.25
Nodes (3): generate_return_greeting(), _make_mock_person(), TestGenerateReturnGreeting

### Community 23 - "dataclasses"
Cohesion: 0.10
Nodes (10): CreditingScore, format_score(), _label(), Miss, score(), score_current(), score_decisions(), live_llm() (+2 more)

### Community 24 - "make_mock_llm"
Cohesion: 0.28
Nodes (4): make_experience(), make_mock_llm(), TestGoalIds, TestGoalSystemProgress

### Community 25 - "say.test.js"
Cohesion: 0.15
Nodes (12): Task 2: Bridge hearing, Task 4: Bridge says a line and waits for the answer, createHearing(), drain(), cleanLine(), sayAndListen(), assert, test (+4 more)

### Community 27 - "StreamCapture"
Cohesion: 0.11
Nodes (6): install_capture(), snapshot(), StreamCapture, TestBoundedBuffer, TestInstallCapture, TestStreamCapture

### Community 28 - "BeingStore"
Cohesion: 0.10
Nodes (5): account_key(), BeingStore, Task 1: Storage for the being, TestStore, TestTwoAccountsWithOneName

### Community 29 - "get_llm"
Cohesion: 0.09
Nodes (9): get_json_llm(), get_llm(), get_recommended_llm(), timeout_from_env(), _run_research(), TestGetJsonLlm, TestGetLlm, TestGetRecommendedLlm (+1 more)

### Community 30 - "simulation_runner.py"
Cohesion: 0.06
Nodes (22): known_location_names(), address_name(), BeatAbandoned, BeatFailed, _canonical(), check_before_acting(), _check_proactive_triggers(), credit_completed_plan() (+14 more)

### Community 31 - "create_metadata_from_person_state"
Cohesion: 0.10
Nodes (9): basic_needs_to_json(), _chat_avatar(), create_metadata_from_person_state(), format_recalled_memories(), recalled_memories(), _when_said(), TestBasicNeedsToJson, TestCreateMetadataFromPersonState (+1 more)

### Community 32 - "GoalSystem"
Cohesion: 0.14
Nodes (3): GoalSystem, TestGoalSystem, TestGoalSystemGeneration

### Community 33 - "PlanningSystem"
Cohesion: 0.15
Nodes (6): PlanningSystem, Planning System Design, Multi-step Chain-of-Thought Planning, Plan Step Completion Detection & Replan Trigger, TestPlanningSystemCreation, TestPlanningSystemIntegration

### Community 34 - "host.py"
Cohesion: 0.12
Nodes (16): beats_today(), effective_interval(), _elapsed(), is_night(), lost_time(), next_beat_at(), RhythmConfig, should_fall_asleep() (+8 more)

### Community 38 - "test_action_decision_chain.py"
Cohesion: 0.10
Nodes (6): _invoke_and_parse(), _make_mock_llm(), TestCreateActionDecisionChain, TestInvokeAndParse, TestMalformedWorldDescription, TestPromptTemplates

### Community 40 - "WorkingMemorySystem"
Cohesion: 0.06
Nodes (19): WorkingMemoryItem, WorkingMemorySystem, Critical Missing Flow Components (gap analysis), Working Memory Design, Focus Tied to Sleep Need, Salience-Based Working Memory Buffer (3-7 items), make_needs(), TestBufferCapacity (+11 more)

### Community 41 - "actions.js"
Cohesion: 0.19
Nodes (29): approachPlayer(), carried(), count(), craft(), craftOnce(), done(), drink(), eat() (+21 more)

### Community 42 - "EventLog"
Cohesion: 0.11
Nodes (11): SimEventLog, EventLog, make_move(), make_plan(), record_move(), record_plan_finished(), record_plan_step(), record_replan() (+3 more)

### Community 44 - "TestSocialInteractionTracker"
Cohesion: 0.05
Nodes (7): infer_emotional_tone(), SocialInteraction, SocialInteractionTracker, TestInferEmotionalTone, TestPromptWithoutNames, TestSocialInteraction, TestSocialInteractionTracker

### Community 47 - "Goal"
Cohesion: 0.11
Nodes (7): Goal, new_goal_id(), Goal System Design, Goal Generation Prompt (needs, traits, emotions, lessons -> up to 3 goals), Goal Horizons (short / mid / long-term), Hybrid Goal Progress Tracking, Milestone Check Prompt (achieved + explanation)

### Community 48 - "ChromaMemoryManager"
Cohesion: 0.06
Nodes (6): ChromaMemoryManager, parse_basic_needs_from_json(), test_current_memory(), test_memory(), test_conversation_retrieval(), test_sender_receiver_functionality()

### Community 49 - "ScriptedLLM"
Cohesion: 0.07
Nodes (11): _bullets(), classify(), _number(), prompt_text(), ScriptedLLM, ScriptedReply, _section(), suits_time() (+3 more)

### Community 50 - "handle_chat_interaction"
Cohesion: 0.21
Nodes (6): handle_chat_interaction(), Task 4: Return the insight text, not the prompt injection, _make_mock_llm(), _make_mock_st(), TestChatRecall, TestHandleChatInteraction

### Community 52 - "Plan"
Cohesion: 0.15
Nodes (3): Plan, TestStructuredDecision, _plan_fixture()

### Community 53 - "TestLesson"
Cohesion: 0.07
Nodes (3): Lesson, TestLearningSystemSerialization, TestLesson

### Community 55 - ".advance"
Cohesion: 0.08
Nodes (4): TestLostTime, TestRealStakes, TestSleep, TestTurnsAndStepOnce

### Community 56 - "core/__init__.py"
Cohesion: 0.05
Nodes (18): GitHub Actions Workflows README, Test Suite Workflow (push/manual), create_action_decision_chain(), _as_bool(), create_asimov_check_system(), check_asimov_compliance(), create_meta_cognitive_action_chain(), create_state_analysis_system() (+10 more)

### Community 57 - "MemoryEvent"
Cohesion: 0.07
Nodes (3): MemoryEvent, TestHybridMemorySystem, TestMemoryEvent

### Community 58 - "MinecraftWorld"
Cohesion: 0.09
Nodes (5): MinecraftWorld, Outcome, _set_need(), Scene, WorldAction

### Community 59 - "UserDatabase"
Cohesion: 0.07
Nodes (5): UserDatabase, TestAdminMessageCounts, TestListPersonStates, TestMessageOrdering, TestUserCRUD

### Community 60 - "metrics.py"
Cohesion: 0.08
Nodes (19): _acted(), action_metrics(), _agreement(), average(), compute_metrics(), _events(), format_table(), walk() (+11 more)

### Community 61 - "JenbinaHost"
Cohesion: 0.09
Nodes (3): JenbinaHost, Task 6: The host, Task 7: Standalone runner

### Community 63 - "System Design Schema"
Cohesion: 0.10
Nodes (6): DynamicEventsSystem, Venue, Environment API Keys (Eventbrite, Ticketmaster, Yelp, Google Places), System Design Schema, Decision-Making Flow (state -> needs analysis -> decision chain -> action execution -> needs update), External Integrations (Ollama LLM, OpenWeatherMap, Events API)

### Community 64 - "pixel_theme.py"
Cohesion: 0.08
Nodes (20): update_system_stage(), _data_uri(), portrait_caption_html(), stage_pill_html(), display_jenbina_image(), _get_image_path(), get_jenbina_image_for_action(), get_jenbina_image_for_emotion() (+12 more)

### Community 65 - "build.py"
Cohesion: 0.16
Nodes (9): check(), _file_matches(), main(), _pixels(), png_bytes(), render_all(), write_all(), Task 5: Build CLI, committed assets and path helpers (+1 more)

### Community 66 - "pytest"
Cohesion: 0.17
Nodes (4): Task 12: E2E tests, docs and the knowledge graph, _run_one_iteration(), sim_page(), TestFeedbackLoop

### Community 67 - "run_heartbeat.py"
Cohesion: 0.11
Nodes (6): build_host(), main(), _free_port(), streamlit_server(), _wait_for_server(), TestBuildHost

### Community 68 - "package.json"
Cohesion: 0.11
Nodes (22): dependencies, mineflayer@4.39.0, mineflayer-collectblock@1.6.0, mineflayer-pathfinder@2.4.5, vec3@0.1.10, description, engines, node (+14 more)

### Community 70 - "test_real_stakes.py"
Cohesion: 0.10
Nodes (11): _drain_between(), fresh(), live(), steady(), TestANeglectedDay, TestAWellFedDay, TestBodyChangesAndLine, TestDeprivationClock (+3 more)

### Community 71 - "Deep Emotional Mirror Implementation Plan"
Cohesion: 0.14
Nodes (16): Plan Document Format (Goal/Architecture/Tech Stack/Tasks with files, steps, tests, commit), Superpowers executing-plans Workflow, build_search_query(), generate_user_dossier(), parse_research_results(), research_user(), search_web(), Background User Research -> Psychological Dossier (+8 more)

### Community 72 - "event_html"
Cohesion: 0.07
Nodes (24): event_html(), icon_html(), marker_html(), icon_path(), Task 6: Pixel theme CSS and HTML helpers, 10. Code changes, 1. Pages, 2. Shell (+16 more)

### Community 73 - "with"
Cohesion: 0.05
Nodes (38): jobs, test, python-version, name, on, pull_request, permissions, contents (+30 more)

### Community 74 - "WeatherData"
Cohesion: 0.21
Nodes (5): TimeData, WeatherData, TestEnvironmentSimulator, TestTimeData, TestWeatherData

### Community 75 - "re"
Cohesion: 0.06
Nodes (21): clean_line(), inhabitant_key(), _known_lines(), _read_answer(), _state_lines(), Voice, voice_prompt(), safe_speech() (+13 more)

### Community 77 - "File Structure"
Cohesion: 0.20
Nodes (9): File Structure, Global Constraints, Pixel Art UI Implementation Plan, Review Focus, Task 10: Visual verification and e2e, Task 1: Palette and compositor, Task 3: Props, effects and the action states, Task 8: Chat avatars (+1 more)

### Community 79 - "steps"
Cohesion: 0.07
Nodes (28): JENBINA_SKIP_AUTH, OPENAI_API_KEY, environment, runs-on, steps, timeout-minutes, iterations_per_test, default (+20 more)

### Community 80 - "sprite_html"
Cohesion: 0.15
Nodes (11): sprite_html(), 2. Device shell and visual language, 3. Code changes, 4. Error handling, 5. Testing, Design, Goal, Out of scope (+3 more)

### Community 81 - "Person"
Cohesion: 0.08
Nodes (10): update_all_needs(), Person, Task 5: Building her, and moving the existing Jenbina, TestTheChatRemembers, TestPersonCuriositySerialization, TestBeingState, TestPersonSerializeConversations, TestPersonDict (+2 more)

### Community 82 - "scene.py"
Cohesion: 0.08
Nodes (21): _article(), available_actions(), best_food(), build_world_state(), celsius(), _craft_label(), describe(), distance_from_home() (+13 more)

### Community 83 - ".run_iteration"
Cohesion: 0.05
Nodes (14): Task 10: The headless runner records the same events, build_env(), HeadlessFixture, TestAfterTheAction, TestBodyStateReachesHerDecision, TestHeadlessParity, TestHeadlessProactive, TestHeadlessRunnerEvents (+6 more)

### Community 84 - "Jenbina's Minecraft world"
Cohesion: 0.13
Nodes (12): Checking it by hand, Company, Jenbina's Minecraft world, Requirements, Run, Set up, once, Settings, The world's rules (+4 more)

### Community 85 - "HostCase"
Cohesion: 0.09
Nodes (5): HostCase, TestBeats, reflecting(), TestOwnership, TestUnreadableState

### Community 86 - "test_minecraft_world.py"
Cohesion: 0.07
Nodes (11): place_label(), get_world_state_summary(), One beat in Minecraft, FakeBridge, labels(), observation(), ProviderCase, TestAvailableActions (+3 more)

### Community 87 - "EventLog"
Cohesion: 0.08
Nodes (22): format_duration(), lessons_text(), make_action(), make_body(), make_gap(), make_goal(), make_mood(), make_sleep() (+14 more)

### Community 89 - "generate_proactive_message"
Cohesion: 0.20
Nodes (3): generate_proactive_message(), TestGenerateProactiveMessage, chat()

### Community 90 - ".manager"
Cohesion: 0.18
Nodes (5): ManagerTestCase, TestDegradedStore, TestRecallIsPrivate, TestSemanticRecall, WordEmbeddings

### Community 93 - "json"
Cohesion: 0.10
Nodes (5): _bounded_reflection(), process_action_decision(), format_destinations(), _read_state(), format_action_categories()

### Community 94 - "MaslowNeedsSystem"
Cohesion: 0.07
Nodes (11): action_effects(), analyze_maslow_progress(), create_maslow_action_executor(), create_maslow_decision_chain(), create_maslow_goal_setter(), MaslowNeedsSystem, Maslow's Hierarchy of Needs, Reptile Brain (motivational core) (+3 more)

### Community 95 - "look_back"
Cohesion: 0.26
Nodes (5): consolidation_prompt(), look_back(), parse_consolidation(), PendingDay, TestDay

### Community 96 - "test_type"
Cohesion: 0.08
Nodes (25): test_type, jobs, test, name, on, push, workflow_dispatch, branches (+17 more)

### Community 97 - "replay.py"
Cohesion: 0.10
Nodes (17): _beat(), bind_decay_to(), _call_counts(), _counts(), _event_summary(), _fall_asleep(), _look_back(), new_being() (+9 more)

### Community 98 - "bridge.js"
Cohesion: 0.15
Nodes (22): act(), BRIDGE_PORT, BridgeError, hearing, http, leave(), log(), login() (+14 more)

### Community 99 - "generate_first_greeting"
Cohesion: 0.11
Nodes (3): generate_first_greeting(), TestGenerateFirstGreeting, TestGenerateFirstGreeting

### Community 100 - "saved_state"
Cohesion: 0.26
Nodes (3): choose_user_to_adopt(), saved_state(), TestChooseUser

### Community 104 - "test_pixel_ui.py"
Cohesion: 0.11
Nodes (15): _css_token(), render_emotion_chips(), render_needs_bars(), Tamagotchi UI Implementation Plan, Tamagotchi UI Redesign Design Doc, Playful Tamagotchi Aesthetic (cream #FFF8F0, coral #FF8FAB, red->yellow->green bars, pulse on critical), Single-Column Tamagotchi Screen Layout, Three-Tier Information Hierarchy (+7 more)

### Community 105 - "StatusRail"
Cohesion: 0.10
Nodes (6): env_line_html(), NullRail, render_status_rail(), StatusRail, TestTimelineAndRail, TestStatusRail

### Community 106 - "Step"
Cohesion: 0.23
Nodes (7): decide(), Step, tick_and_stop(), asleep(), awake(), TestAsleep, TestAwake

### Community 108 - "steps"
Cohesion: 0.08
Nodes (23): environment, runs-on, steps, timeout-minutes, JENBINA_SKIP_AUTH, OPENAI_API_KEY, jobs, e2e (+15 more)

### Community 109 - "words.js"
Cohesion: 0.18
Nodes (17): GONE, OVERRUN, runRoutine(), settle(), assert, test, bestTool(), DIRECTIONS (+9 more)

### Community 110 - "Autobiography"
Cohesion: 0.10
Nodes (3): Autobiography, LifeEventLog, TestHerMemoryHoldsOnlyHerOwnLife

### Community 111 - "Design"
Cohesion: 0.08
Nodes (19): 1. One owner, 2. One record, 3. The rhythm, 4. Sleep, 5. Lost time, 6. Chat, 7. Many people, one Jenbina, 8. The home screen (+11 more)

### Community 114 - "ChatTurn"
Cohesion: 0.10
Nodes (16): analyze_emotion_impact(), ChatTurn, check_return_greeting(), ensure_greeting(), _feel_and_credit(), _get_user_db_and_id(), _get_user_display_name(), handle_user_input() (+8 more)

### Community 115 - "Jenbina Blob Character"
Cohesion: 0.50
Nodes (4): Jenbina Favicon (assets/favicon.png), Content/Happy Expression (soft smile, round eyes), Jenbina Blob Character, Streamlit Page Icon / Browser Tab Favicon

### Community 116 - "Run Unit Tests Workflow (PR gate)"
Cohesion: 0.32
Nodes (8): .coveragerc coverage config, Run Unit Tests Workflow (PR gate), Codecov Coverage Upload, Pytest Coverage PR Comment (MishaKav action), Testing Guidelines (unittest.TestCase, mock external services, tests mirror modules), pytest / pytest-cov / pytest-playwright / pytest-timeout, Mock LLM invoke Pattern, Isolated Test Environment (temp dirs, mocked Neo4j)

### Community 118 - "observe.js"
Cohesion: 0.14
Nodes (20): ANIMALS, biomeAt(), CRAFT_WHITELIST, craftable(), FOODS, HOSTILES, inventoryCounts(), isSheltered() (+12 more)

### Community 120 - "Blade Runner 2049 Theme Redesign"
Cohesion: 0.12
Nodes (15): 1. Palette, 2. Type, 3. Shell, 4. Timeline, 5. Status rail, 7. Sidebar and tab icon, Anti-goals (what would make this a failure even if it works), Blade Runner 2049 Theme Redesign (+7 more)

### Community 121 - "fix_llm_json"
Cohesion: 0.17
Nodes (4): LLM JSON Parsing via fix_llm_json, fix_llm_json(), TestFixLlmJson, build()

### Community 122 - "make_plan"
Cohesion: 0.17
Nodes (3): make_plan(), TestPlan, TestPlanningSystemReplan

### Community 123 - "shared_init.py"
Cohesion: 0.05
Nodes (28): _latest_world(), main(), live_rail(), draw(), live_timeline(), draw(), _top_goal(), _hostname() (+20 more)

### Community 126 - "make_mock_llm"
Cohesion: 0.29
Nodes (4): make_experience(), make_mock_llm(), TestPlanningSystemEvaluation, TestPlanStepAnswer

### Community 133 - "test_no_private_output.py"
Cohesion: 0.19
Nodes (5): _collection_with(), _manager(), TestAdminOnlyPages, TestClearMemory, TestMemoryPrintsNoContent

### Community 136 - "create_basic_needs_chain"
Cohesion: 0.05
Nodes (3): BasicNeeds, create_basic_needs_chain(), TestBasicNeedsBackwardCompatibility

### Community 140 - "two_people"
Cohesion: 0.24
Nodes (4): CapturingLLM, TestAChatLeavesNothingInSharedState, TestNothingCrossesBetweenPeople, two_people()

### Community 141 - "os"
Cohesion: 0.10
Nodes (6): Lease, make_owner_id(), owner_is_dead(), _pid_namespace(), _Rerun, TestOwnerIdentity

### Community 143 - "timeline.py"
Cohesion: 0.10
Nodes (13): action_icon(), action_details_text(), build_timeline(), _event_row_html(), first_sentence(), _hhmm(), _marker_text(), _number() (+5 more)

### Community 144 - "adopt_existing"
Cohesion: 0.22
Nodes (4): adopt_existing(), AdoptionReport, _experience_count(), TestAdoptionSafety

### Community 145 - "hunt.test.js"
Cohesion: 0.06
Nodes (20): ACTIONS, createSession(), join(), start(), sessionEnded(), assert, { EventEmitter }, test (+12 more)

### Community 148 - "TestCheckInjectionBlock"
Cohesion: 0.05
Nodes (12): Safety Constraints (Asimov check chain + guardrails), build_system_message(), check_injection(), JENBINA_SYSTEM_PROMPT, make_refusal_response(), Her voice, Ethical AI Framework (Asimov's laws compliance, safety-first decisions, transparent reasoning), TestBuildSystemMessage (+4 more)

### Community 149 - "test_planning_system.py"
Cohesion: 0.16
Nodes (4): PlanStep, make_step(), TestPlanningSystemSerialization, TestPlanStep

### Community 151 - "build_scene"
Cohesion: 0.16
Nodes (5): build_scene(), TalkBridge, talks(), TestPlayersInTheScene, with_players()

### Community 153 - "at"
Cohesion: 0.40
Nodes (3): action(), at(), TestEpisodes

### Community 155 - "render_sheet"
Cohesion: 0.24
Nodes (3): render_sheet(), TestActionSheets, TestEmotionSheets

### Community 158 - "world.py"
Cohesion: 0.26
Nodes (6): _mood_factors(), season(), simulated_world_state(), time_of_day(), _weather(), make()

### Community 159 - "TestHomeScreen"
Cohesion: 0.26
Nodes (3): TestHomeScreen, fragment(), decorate()

### Community 165 - "build_person"
Cohesion: 0.22
Nodes (3): BeingStateError, build_person(), TestBuildPerson

### Community 167 - "MinecraftBridge"
Cohesion: 0.11
Nodes (5): MinecraftBridge, TestSay, FakeResponse, TestBridgeClient, opener()

### Community 168 - "get_world_description"
Cohesion: 0.13
Nodes (13): Event, EnvironmentState, Location, Neighborhood, get_world_description(), _format_current_events(), _format_location_details(), _format_mood_factors() (+5 more)

### Community 169 - "test_sprites.py"
Cohesion: 0.10
Nodes (7): _frame(), sprite_path(), all_layers(), TestArtLayers, TestPalette, TestPaths, TestTimelineIcons

### Community 174 - ".fresh"
Cohesion: 0.26
Nodes (3): Situation, TestSituation, TestSavedWorldMemory

### Community 175 - "compose"
Cohesion: 0.22
Nodes (5): compose(), frame_layers(), render_frame(), Task 2: Body, hair, faces and the emotion states, TestCompose

### Community 176 - "unittest"
Cohesion: 0.09
Nodes (6): Test Suite README, main(), run_chain_tests(), run_all_tests(), run_specific_test(), run_comprehensive_tests()

### Community 177 - "history_context"
Cohesion: 0.27
Nodes (3): history_context(), _summary_field(), TestHistoryContext

### Community 178 - "TestTalkingDuringAMoment"
Cohesion: 0.17
Nodes (8): TestTalkingDuringAMoment, chat(), during_the_beat(), during_the_beat(), _generate(), during_the_beat(), llm_fails(), during_the_beat()

### Community 179 - "HybridMemorySystem"
Cohesion: 0.11
Nodes (10): ConversationMemory, HybridMemorySystem, LocationNode, PersonNode, create_memory_integration(), example_usage(), MemoryIntegration, Entity-Relationship Model (Person / Needs / Memory / Environment / Cognition) (+2 more)

### Community 187 - "TestStateAndEvents"
Cohesion: 0.11
Nodes (3): StoreTestCase, TestLease, TestStateAndEvents

### Community 191 - "provider.py"
Cohesion: 0.07
Nodes (7): WorldUnavailable, port_open(), repo_root(), _talks_per_day(), world_from_env(), TestHostStartsAndStopsTheWorld, TestWorldFromEnv

### Community 192 - "crediting.py"
Cohesion: 0.07
Nodes (14): LabelledAction, current_resolvers(), decision_resolvers(), invalid_decision(), labelled_decision(), Consequences, _detect_location_from_action(), match_action_key() (+6 more)

### Community 194 - "render_icon"
Cohesion: 0.33
Nodes (3): render_icon(), Task 4: Icons, TestIcons

### Community 195 - "Inner Life Surfacing via Prompt Engineering"
Cohesion: 0.29
Nodes (10): .env.example template, Environment Variables (.env / .env.example), Deep Emotional Mirror Design Doc, Deep Emotional Mirror (Wow Effect), LLM-Generated Greetings (first-time & returning), Inner Life Surfacing via Prompt Engineering, Insight Generation (one deep observation), Model Split: GPT-5.2 user-facing, GPT-5-nano JSON internals (+2 more)

### Community 211 - "host.py"
Cohesion: 0.09
Nodes (8): holds_key(), NotHostingError, process_host(), _StatusSink, Changes made after the tasks, from review, Decisions this plan makes inside the spec's "left to the builder", Heartbeat Implementation Plan, Review Focus

## Ambiguous Edges - Review These
- `research_user()` → `query_llm_knowledge() (planned function)`  [AMBIGUOUS]
  docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md · relation: calls

## Knowledge Gaps
- **7 isolated node(s):** `Streamlit Page Icon / Browser Tab Favicon`, `.coveragerc coverage config`, `Pytest Coverage PR Comment (MishaKav action)`, `APScheduler (background scheduling)`, `Single-Column Tamagotchi Screen Layout` (+2 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1694 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **76 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Person` connect `Person` to `InnerMonologueSystem`, `_make_mock_llm`, `CLAUDE.md Project Instructions`, `MetaCognitiveSystem`, `Message`, `test_autobiography.py`, `SocialCognitionSystem`, `streamlit`, `InsightSystem`, `TestLegacyPerson`, `TestPerson`, `CuriositySystem`, `SelfNarrativeSystem`, `GoalSystem`, `PlanningSystem`, `host.py`, `TestMemoryIntegration`, `test_action_decision_chain.py`, `WorkingMemorySystem`, `TestMemoryIntegration`, `TestSocialInteractionTracker`, `Goal`, `Plan`, `EmotionSystem`, `.advance`, `core/__init__.py`, `JenbinaHost`, `System Design Schema`, `pixel_theme.py`, `test_real_stakes.py`, `Deep Emotional Mirror Implementation Plan`, `re`, `.run_iteration`, `HostCase`, `test_minecraft_world.py`, `json`, `MaslowNeedsSystem`, `replay.py`, `saved_state`, `test_pixel_ui.py`, `Design`, `ChatTurn`, `choose_outreach_target`, `TestAdoption`, `two_people`, `os`, `adopt_existing`, `build_scene`, `TestPerPersonInsights`, `build_person`, `get_world_description`, `unittest`, `HybridMemorySystem`, `TestChainEdgeCases`, `TestSelfReflectionInTheAssessment`, `host.py`?**
  _High betweenness centrality (0.212) - this node is a cross-community bridge._
- **Are the 61 inferred relationships involving `Person` (e.g. with `create_action_decision_chain()` and `create_world_description_system()`) actually correct?**
  _`Person` has 61 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Streamlit Page Icon / Browser Tab Favicon`, `.coveragerc coverage config`, `Pytest Coverage PR Comment (MishaKav action)` to the rest of the system?**
  _7 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `InnerMonologueSystem` be split into smaller, more focused modules?**
  _Cohesion score 0.05948295584534431 - nodes in this community are weakly interconnected._
- **Why does `File Structure` connect `re` to `WorldLauncher`, `say.test.js`?**
  _High betweenness centrality (0.040) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `GoalSystem` (e.g. with `MaslowNeedsSystem` and `Jenbina README`) actually correct?**
  _`GoalSystem` has 15 INFERRED edges - model-reasoned connections that need verification._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `research_user()` and `query_llm_knowledge() (planned function)`?**
  _Edge tagged AMBIGUOUS (relation: calls) - confidence is low._