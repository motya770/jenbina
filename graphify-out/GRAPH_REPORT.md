# Graph Report - jenbina  (2026-12-19)

## Corpus Check
- 229 files · ~232,051 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 5, .ipynb 5, .example 1)

## Summary
- 5305 nodes · 13452 edges · 213 communities (129 shown, 84 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 1943 edges (avg confidence: 0.89)
- Token cost: 919,872 input · 0 output

## Graph Freshness
- Built from commit: `fca1bdde`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- InnerMonologueSystem
- _make_mock_llm
- WorldLauncher
- CLAUDE.md Project Instructions
- event_html
- MetaCognitiveSystem
- .ready
- Message
- test_autobiography.py
- SocialCognitionSystem
- test_rail.py
- MaslowNeed
- Design
- InsightSystem
- UserDatabase
- Person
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
- world_state.py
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
- MaslowNeedsSystem
- test_action_decision_chain.py
- Experience
- WorkingMemorySystem
- actions.js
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
- .create_or_update_user
- metrics.py
- JenbinaHost
- File Structure
- .launcher
- simulation.py
- build.py
- pytest
- Inhabitants: someone to talk to in her Minecraft world
- package.json
- FirebaseAuth
- test_real_stakes.py
- Deep Emotional Mirror Implementation Plan
- Design
- with
- .init_social_interaction_tracker
- re
- test_simulation.py
- File Structure
- EnvironmentSimulator
- steps
- sprite_html
- .update_all_needs
- scene.py
- .run_iteration
- Jenbina's Minecraft world
- TestOwnership
- observation
- EventLog
- The design
- .manager
- Minecraft world: Jenbina lives in a real place
- HybridMemorySystem
- typing
- env_line_html
- test_type
- replay.py
- bridge.js
- generate_first_greeting
- adopt_existing
- TestRunnerInMinecraft
- TestUserDatabase
- TestBeatWithCompany
- test_pixel_ui.py
- StatusRail
- Step
- steps
- words.js
- LifeEventLog
- Design
- test_chat_handler.py
- ProviderCase
- ChatTurn
- Jenbina Blob Character
- requirements.txt Dependency Manifest
- main
- observe.js
- display_jenbina_image
- Blade Runner 2049 Theme Redesign
- fix_llm_json
- make_plan
- shared_init.py
- .extract_lessons
- build_env
- make_mock_llm
- TestHostLooksBack
- choose_outreach_target
- .test_full_learning_cycle
- test_no_private_output.py
- create_basic_needs_chain
- TestAdoption
- LauncherCase
- sprites/__init__.py
- two_people
- make_owner_id
- TestUiExports
- timeline.py
- icon_html
- hunt.test.js
- TestEvents
- TestPerform
- TestCheckInjectionBlock
- test_planning_system.py
- HostCase
- build_scene
- TestProfiles
- .make_host
- render_sheet
- TestHostLeavesTheWorld
- world.py
- TestHomeScreen
- Tamagotchi UI Implementation Plan
- _MindLockRelease
- TestResolveAction
- TalkBridge
- .deserialize
- WorldState
- TestBridgeClient
- get_world_description
- test_sprites.py
- SimpleEmbeddings
- run_server.sh
- setup_server.sh
- .generate_goals
- .fresh
- compose
- os
- history_context
- TestTalkingDuringAMoment
- create_memory_integration
- setup_inhabitants.sh
- TestInhabitantsWatcher
- _build_subsystem_context
- test_goal_system.py
- .store_message
- TestStateAndEvents
- FakeProcess
- TestCookieKey
- TestHostStartsAndStopsTheWorld
- TestResolveConsequences
- render_icon
- Inner Life Surfacing via Prompt Engineering
- TestIsolation
- TestChainEdgeCases
- .format_goals_for_prompt
- .list_person_states
- timeout_from_env
- .get_goal_stats
- ._decide
- .get_planning_stats
- TestSelfReflectionInTheAssessment
- TestGrowthStageLadder
- patch
- TestMessageOrdering
- TestActionCases
- TestAdminOnlyPages
- _StatusSink

## God Nodes (most connected - your core abstractions)
1. `Person` - 221 edges
2. `GoalSystem` - 99 edges
3. `WorkingMemorySystem` - 76 edges
4. `UserDatabase` - 73 edges
5. `JenbinaHost` - 73 edges
6. `PlanningSystem` - 73 edges
7. `MaslowNeedsSystem` - 72 edges
8. `InnerMonologueSystem` - 65 edges
9. `MetaCognitiveSystem` - 62 edges
10. `handle_chat_interaction()` - 62 edges

## Surprising Connections (you probably didn't know these)
- `create_maslow_goal_setter()` --semantically_similar_to--> `Goal System Design`  [INFERRED] [semantically similar]
  core/needs/maslow_decision_chain.py → docs/plans/2026-02-07-goal-system-design.md
- `run_single_iteration_headless()` --semantically_similar_to--> `app.py Simulation Data Flow (6-step button-click pipeline + chat flow)`  [INFERRED] [semantically similar]
  core/simulation_runner.py → CURRENT_ARCHITECTURE_DIAGRAMS.md
- `search_web()` --semantically_similar_to--> `query_llm_knowledge() (planned function)`  [INFERRED] [semantically similar]
  core/research/user_research.py → docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md
- `Non-goals` --references--> `MetaCognitiveSystem`  [INFERRED]
  docs/plans/2026-11-15-heartbeat-design.md → core/cognition/meta_cognition.py
- `get_json_llm()` --conceptually_related_to--> `LLM JSON Parsing via fix_llm_json`  [INFERRED]
  core/connect.py → CLAUDE.md

## Import Cycles
- None detected.

## Communities (213 total, 84 thin omitted)

### Community 0 - "InnerMonologueSystem"
Cohesion: 0.06
Nodes (18): InnerMonologueSystem, InnerThought, ThoughtMode, make_emotions(), make_high_needs(), make_mock_llm(), make_needs(), TestFormatting (+10 more)

### Community 1 - "_make_mock_llm"
Cohesion: 0.05
Nodes (6): _make_mock_llm(), _make_mock_llm_failing(), _make_mock_person(), TestCheckReturnGreetingIntegration, TestGenerateFirstGreeting, TestGenerateReturnGreeting

### Community 2 - "WorldLauncher"
Cohesion: 0.11
Nodes (3): server_port(), WorldLauncher, watch()

### Community 3 - "CLAUDE.md Project Instructions"
Cohesion: 0.17
Nodes (27): CLAUDE.md Project Instructions, Layered Architecture (UI -> Interaction -> Cognition -> Core -> DB -> LLM), Current Architecture Diagrams, Database Schemas (Chroma collection, Neo4j graph, SQLite tables), Multi-step Chain-of-Thought Planning, Installation Guide, Environment API Keys (Eventbrite, Ticketmaster, Yelp, Google Places), LangSmith Tracing (optional env vars) (+19 more)

### Community 4 - "event_html"
Cohesion: 0.10
Nodes (16): action_icon(), delta_badge_html(), event_html(), marker_html(), stage_pill_html(), Task 5: Pixel theme additions — wide shell, event rows, markers, badges, icons, Task 6: Timeline builder and renderer, Task 9: The Streamlit runner updates the rail and records events instead of rendering (+8 more)

### Community 5 - "MetaCognitiveSystem"
Cohesion: 0.08
Nodes (12): CognitiveProcess, MetaCognitiveInsight, MetaCognitiveSystem, _parse_json_object(), _shorten(), _make_mock_llm(), _process(), TestBoundedHistory (+4 more)

### Community 7 - "Message"
Cohesion: 0.07
Nodes (6): Conversation, Message, TestConversation, TestMessage, TestConversation, TestMessage

### Community 8 - "test_autobiography.py"
Cohesion: 0.05
Nodes (28): ago(), Autobiography, _clamp(), consolidation_prompt(), day_start(), DaySummary, Episode, episode_from_event() (+20 more)

### Community 9 - "SocialCognitionSystem"
Cohesion: 0.12
Nodes (4): PersonModel, RelationshipState, SocialCognitionSystem, TestSocialCognitionSystem

### Community 10 - "test_rail.py"
Cohesion: 0.23
Nodes (7): HeartStatus, heartbeat_lines(), render_heartbeat_card(), Task 9: The home screen, status(), TestHeartbeatAndMind, TestRequestedStep

### Community 11 - "MaslowNeed"
Cohesion: 0.07
Nodes (3): MaslowNeed, Task 3: Make her state fit one being, TestMaslowNeed

### Community 12 - "Design"
Cohesion: 0.12
Nodes (16): Actions, Code changes, Death, Design, Leaving the world safely, Needs the world owns, Observation, Pieces (+8 more)

### Community 13 - "InsightSystem"
Cohesion: 0.12
Nodes (5): InsightSystem, _make_mock_llm(), TestInsightSystem, TestPerPersonInsights, TestInsightAndResearchPrints

### Community 14 - "UserDatabase"
Cohesion: 0.05
Nodes (23): UserDatabase, email_allowed(), get_limits(), _int(), load_limits(), message_refusal(), UsageLimits, _get_credentials_path() (+15 more)

### Community 15 - "Person"
Cohesion: 0.07
Nodes (6): Person, TestMalformedWorldDescription, TestTheChatRemembers, TestLegacyPerson, TestAboutYouIsReadOnly, TestPersonDict

### Community 17 - "LearningSystem"
Cohesion: 0.08
Nodes (9): LearningSystem, Lesson, make_mock_llm(), TestDecisionFields, TestLearningSystemDecay, TestLearningSystemFormatting, TestLearningSystemReinforcement, TestLearningSystemSerialization (+1 more)

### Community 18 - "CuriositySystem"
Cohesion: 0.14
Nodes (3): CuriositySystem, NoveltyEvent, TestCuriositySystem

### Community 19 - "TestTalk"
Cohesion: 0.05
Nodes (10): _state_lines(), voice_prompt(), chatty_voice(), scripted_voice(), StrictPerson, TalkCase, TestHearingAcrossBeats, TestTalk (+2 more)

### Community 20 - ".record_experience"
Cohesion: 0.08
Nodes (3): decision_ids(), make_experience(), TestLearningSystem

### Community 21 - "SelfNarrativeSystem"
Cohesion: 0.13
Nodes (3): NarrativeEvent, SelfNarrativeSystem, TestSelfNarrativeSystem

### Community 22 - "generate_return_greeting"
Cohesion: 0.15
Nodes (5): generate_proactive_message(), generate_return_greeting(), _make_mock_person(), TestGenerateProactiveMessage, TestGenerateReturnGreeting

### Community 23 - "dataclasses"
Cohesion: 0.06
Nodes (17): LabelledAction, CreditingScore, current_resolvers(), decision_resolvers(), format_score(), invalid_decision(), _label(), labelled_decision() (+9 more)

### Community 24 - "make_mock_llm"
Cohesion: 0.28
Nodes (4): make_experience(), make_mock_llm(), TestGoalIds, TestGoalSystemProgress

### Community 25 - "say.test.js"
Cohesion: 0.15
Nodes (12): Task 2: Bridge hearing, Task 4: Bridge says a line and waits for the answer, createHearing(), drain(), cleanLine(), sayAndListen(), assert, test (+4 more)

### Community 26 - "world_state.py"
Cohesion: 0.05
Nodes (8): DynamicEventsSystem, Event, Venue, EnvironmentState, Location, Neighborhood, PaloAltoLocationSystem, create_comprehensive_world_state()

### Community 27 - "StreamCapture"
Cohesion: 0.11
Nodes (6): install_capture(), snapshot(), StreamCapture, TestBoundedBuffer, TestInstallCapture, TestStreamCapture

### Community 28 - "BeingStore"
Cohesion: 0.10
Nodes (7): BeingStore, Lease, File Structure, Task 10: End-to-end tests, docs, final check, Task 1: Storage for the being, Task 4b: Fixes from the review of Tasks 1 to 3, TestStore

### Community 29 - "get_llm"
Cohesion: 0.10
Nodes (8): get_llm(), get_recommended_llm(), init_session_state(), _run_research(), save_person_state(), TestGetJsonLlm, TestGetLlm, TestGetRecommendedLlm

### Community 30 - "simulation_runner.py"
Cohesion: 0.05
Nodes (23): _canonical(), check_before_acting(), _check_proactive_triggers(), Consequences, credit_completed_plan(), _detect_location_from_action(), get_person_dict(), held_back_outcome() (+15 more)

### Community 31 - "create_metadata_from_person_state"
Cohesion: 0.16
Nodes (4): basic_needs_to_json(), create_metadata_from_person_state(), TestBasicNeedsToJson, TestCreateMetadataFromPersonState

### Community 32 - "GoalSystem"
Cohesion: 0.14
Nodes (7): GoalSystem, Goal System Design, Goal Generation Prompt (needs, traits, emotions, lessons -> up to 3 goals), Hybrid Goal Progress Tracking, Milestone Check Prompt (achieved + explanation), TestGoalSystem, TestGoalSystemSerialization

### Community 33 - "PlanningSystem"
Cohesion: 0.14
Nodes (3): PlanningSystem, TestPlanningSystem, TestPlanningSystemCreation

### Community 34 - "host.py"
Cohesion: 0.08
Nodes (17): process_host(), beats_today(), effective_interval(), _elapsed(), is_night(), lost_time(), next_beat_at(), RhythmConfig (+9 more)

### Community 37 - "MaslowNeedsSystem"
Cohesion: 0.06
Nodes (5): create_maslow_goal_setter(), MaslowNeedsSystem, demonstrate_growth_progression(), TestMaslowNeedsSystem, TestNeedsClock

### Community 38 - "test_action_decision_chain.py"
Cohesion: 0.09
Nodes (9): _bounded_reflection(), process_action_decision(), format_destinations(), _invoke_and_parse(), known_location_names(), _make_mock_llm(), TestCreateActionDecisionChain, TestInvokeAndParse (+1 more)

### Community 39 - "Experience"
Cohesion: 0.10
Nodes (4): decision_plan_step(), Experience, TestExperience, TestPersonSelfNarrativeSerialization

### Community 40 - "WorkingMemorySystem"
Cohesion: 0.05
Nodes (19): WorkingMemoryItem, WorkingMemorySystem, Critical Missing Flow Components (gap analysis), Working Memory Design, Focus Tied to Sleep Need, Salience-Based Working Memory Buffer (3-7 items), make_needs(), TestBufferCapacity (+11 more)

### Community 41 - "actions.js"
Cohesion: 0.19
Nodes (29): approachPlayer(), carried(), count(), craft(), craftOnce(), done(), drink(), eat() (+21 more)

### Community 44 - "TestSocialInteractionTracker"
Cohesion: 0.06
Nodes (7): infer_emotional_tone(), SocialInteraction, SocialInteractionTracker, TestInferEmotionalTone, TestPromptWithoutNames, TestSocialInteraction, TestSocialInteractionTracker

### Community 47 - "Goal"
Cohesion: 0.11
Nodes (4): Goal, Goal Horizons (short / mid / long-term), TestGoalCompletion, TestGoalSystemMilestone

### Community 48 - "ChromaMemoryManager"
Cohesion: 0.04
Nodes (12): check_chromadb_status(), clear_chromadb(), clear_memory(), ChromaMemoryManager, parse_basic_needs_from_json(), PersonNode, TestClearMemory, test_current_memory() (+4 more)

### Community 49 - "ScriptedLLM"
Cohesion: 0.09
Nodes (7): _bullets(), _number(), prompt_text(), ScriptedLLM, ScriptedReply, _section(), TestScriptedLLM

### Community 50 - "handle_chat_interaction"
Cohesion: 0.21
Nodes (6): handle_chat_interaction(), Task 4: Return the insight text, not the prompt injection, _make_mock_llm(), _make_mock_st(), TestChatRecall, TestHandleChatInteraction

### Community 52 - "Plan"
Cohesion: 0.12
Nodes (6): Plan, PlanStep, Planning System Design, Plan Step Completion Detection & Replan Trigger, TestStructuredDecision, _plan_fixture()

### Community 56 - "core/__init__.py"
Cohesion: 0.05
Nodes (11): Code Conventions (PascalCase classes, snake_case funcs, dataclasses, LangChain chains, factory functions, type hints), create_action_decision_chain(), create_asimov_check_system(), create_meta_cognitive_action_chain(), decision_confidence(), create_state_analysis_system(), create_world_description_system(), app.py Simulation Data Flow (6-step button-click pipeline + chat flow) (+3 more)

### Community 57 - "MemoryEvent"
Cohesion: 0.08
Nodes (3): MemoryEvent, TestHybridMemorySystem, TestMemoryEvent

### Community 58 - "MinecraftWorld"
Cohesion: 0.04
Nodes (22): MinecraftBridge, WorldUnavailable, is_local(), port_open(), repo_root(), MinecraftWorld, Outcome, _set_need() (+14 more)

### Community 60 - "metrics.py"
Cohesion: 0.08
Nodes (18): _acted(), action_metrics(), _agreement(), compute_metrics(), _events(), format_table(), walk(), goal_and_plan_metrics() (+10 more)

### Community 61 - "JenbinaHost"
Cohesion: 0.10
Nodes (3): JenbinaHost, Task 6: The host, Task 7: Standalone runner

### Community 62 - "File Structure"
Cohesion: 0.13
Nodes (10): inhabitant_settings(), File Structure, Global Constraints, Minecraft Inhabitants Implementation Plan, Review Focus, Task 1: Try Mindcraft on this machine, Task 3: Bridge sees players, Task 5: Players, heard lines and talk actions in her scene (+2 more)

### Community 63 - ".launcher"
Cohesion: 0.13
Nodes (3): TestEnsureReady, TestStart, TestStop

### Community 64 - "simulation.py"
Cohesion: 0.15
Nodes (12): update_system_stage(), dialog_html(), portrait_caption_html(), _css_token(), render_emotion_chips(), render_mood_indicator(), _weather_icon(), Playful Tamagotchi Aesthetic (cream #FFF8F0, coral #FF8FAB, red->yellow->green bars, pulse on critical) (+4 more)

### Community 65 - "build.py"
Cohesion: 0.18
Nodes (9): check(), _file_matches(), main(), _pixels(), png_bytes(), render_all(), write_all(), Task 5: Build CLI, committed assets and path helpers (+1 more)

### Community 66 - "pytest"
Cohesion: 0.15
Nodes (4): Task 12: E2E tests, docs and the knowledge graph, _run_one_iteration(), sim_page(), TestFeedbackLoop

### Community 67 - "Inhabitants: someone to talk to in her Minecraft world"
Cohesion: 0.18
Nodes (11): Anti-goals, Approaches, Code changes, Goals, Inhabitants: someone to talk to in her Minecraft world, Intent, Left to the builder, Non-goals (+3 more)

### Community 68 - "package.json"
Cohesion: 0.11
Nodes (22): dependencies, mineflayer@4.39.0, mineflayer-collectblock@1.6.0, mineflayer-pathfinder@2.4.5, vec3@0.1.10, description, engines, node (+14 more)

### Community 70 - "test_real_stakes.py"
Cohesion: 0.11
Nodes (10): _drain_between(), fresh(), live(), steady(), TestANeglectedDay, TestAWellFedDay, TestBodyChangesAndLine, TestDeprivationClock (+2 more)

### Community 71 - "Deep Emotional Mirror Implementation Plan"
Cohesion: 0.12
Nodes (15): build_search_query(), generate_user_dossier(), parse_research_results(), research_user(), search_web(), Background User Research -> Psychological Dossier, Deep Emotional Mirror Implementation Plan, LLM Knowledge-Enriched Dossier Plan (+7 more)

### Community 72 - "Design"
Cohesion: 0.14
Nodes (13): 1. Pages, 2. Shell, 6. The runner, 7. Bug fixes in scope, 8. Error handling, Anti-goals (what would make this a failure even if it works), Decisions made while writing this (my calls, open to change), Design (+5 more)

### Community 73 - "with"
Cohesion: 0.05
Nodes (38): jobs, test, python-version, name, on, pull_request, permissions, contents (+30 more)

### Community 75 - "re"
Cohesion: 0.08
Nodes (14): clean_line(), inhabitant_key(), _known_lines(), _read_answer(), Voice, plain_name(), safe_speech(), speech_line() (+6 more)

### Community 77 - "File Structure"
Cohesion: 0.22
Nodes (8): File Structure, Global Constraints, Pixel Art UI Implementation Plan, Review Focus, Task 10: Visual verification and e2e, Task 1: Palette and compositor, Task 3: Props, effects and the action states, Task 9: Theme on every page, Streamlit config, remove old portraits

### Community 78 - "EnvironmentSimulator"
Cohesion: 0.09
Nodes (6): EnvironmentSimulator, TimeData, WeatherData, TestEnvironmentSimulator, TestTimeData, TestWeatherData

### Community 79 - "steps"
Cohesion: 0.07
Nodes (28): JENBINA_SKIP_AUTH, OPENAI_API_KEY, environment, runs-on, steps, timeout-minutes, iterations_per_test, default (+20 more)

### Community 80 - "sprite_html"
Cohesion: 0.11
Nodes (14): sprite_html(), get_jenbina_image_for_action(), 1. Sprite system, 2. Device shell and visual language, 4. Error handling, 5. Testing, Design, Goal (+6 more)

### Community 81 - ".update_all_needs"
Cohesion: 0.16
Nodes (3): update_all_needs(), How it works today, TestBeingState

### Community 82 - "scene.py"
Cohesion: 0.13
Nodes (15): _article(), available_actions(), best_food(), build_world_state(), celsius(), _craft_label(), describe(), distance_from_home() (+7 more)

### Community 83 - ".run_iteration"
Cohesion: 0.08
Nodes (9): HeadlessFixture, TestAfterTheAction, TestHeadlessParity, TestHeadlessProactive, TestSafetyGate, check(), TestSleepGate, TestStructuredDecisionInTheBeat (+1 more)

### Community 84 - "Jenbina's Minecraft world"
Cohesion: 0.17
Nodes (12): Checking it by hand, Company, Jenbina's Minecraft world, Requirements, Run, Set up, once, Settings, The world's rules (+4 more)

### Community 86 - "observation"
Cohesion: 0.19
Nodes (5): place_label(), labels(), observation(), TestAvailableActions, TestPlaceAndScene

### Community 87 - "EventLog"
Cohesion: 0.06
Nodes (39): analyze_emotion_impact(), _sentence(), EventLog, format_duration(), lessons_text(), make_action(), make_body(), make_gap() (+31 more)

### Community 89 - "The design"
Cohesion: 0.20
Nodes (10): Cost, Hearing, Her voice, Remembering, Seeing, Settings, Starting and stopping them, Talking (+2 more)

### Community 90 - ".manager"
Cohesion: 0.18
Nodes (5): ManagerTestCase, TestDegradedStore, TestRecallIsPrivate, TestSemanticRecall, WordEmbeddings

### Community 91 - "Minecraft world: Jenbina lives in a real place"
Cohesion: 0.18
Nodes (8): Anti-goals, Approaches, Goals, Intent, Left to the builder, Minecraft world: Jenbina lives in a real place, Non-goals, Risks

### Community 92 - "HybridMemorySystem"
Cohesion: 0.16
Nodes (3): HybridMemorySystem, MemoryIntegration, Memory Integration Layer (semantic / relationship / temporal queries)

### Community 93 - "typing"
Cohesion: 0.14
Nodes (4): _as_bool(), check_asimov_compliance(), new_goal_id(), TestAsimovVerdictAsBool

### Community 96 - "test_type"
Cohesion: 0.08
Nodes (25): test_type, jobs, test, name, on, push, workflow_dispatch, branches (+17 more)

### Community 97 - "replay.py"
Cohesion: 0.07
Nodes (23): _beat(), bind_decay_to(), _call_counts(), _counts(), _event_summary(), _fall_asleep(), _look_back(), new_being() (+15 more)

### Community 98 - "bridge.js"
Cohesion: 0.15
Nodes (22): act(), BRIDGE_PORT, BridgeError, hearing, http, leave(), log(), login() (+14 more)

### Community 100 - "adopt_existing"
Cohesion: 0.14
Nodes (9): adopt_existing(), AdoptionReport, choose_user_to_adopt(), _experience_count(), _import_partner(), _read_state(), saved_state(), TestAdoptionSafety (+1 more)

### Community 104 - "test_pixel_ui.py"
Cohesion: 0.13
Nodes (10): render_needs_bars(), Global Constraints, FakeEmotions, FakeNeeds, FakePerson, rendered(), _row(), TestChipsMoodRibbon (+2 more)

### Community 105 - "StatusRail"
Cohesion: 0.16
Nodes (3): NullRail, StatusRail, TestStatusRail

### Community 106 - "Step"
Cohesion: 0.24
Nodes (6): decide(), Step, asleep(), awake(), TestAsleep, TestAwake

### Community 108 - "steps"
Cohesion: 0.08
Nodes (23): environment, runs-on, steps, timeout-minutes, JENBINA_SKIP_AUTH, OPENAI_API_KEY, jobs, e2e (+15 more)

### Community 109 - "words.js"
Cohesion: 0.18
Nodes (17): GONE, OVERRUN, runRoutine(), settle(), assert, test, bestTool(), DIRECTIONS (+9 more)

### Community 111 - "Design"
Cohesion: 0.11
Nodes (18): 1. One owner, 2. One record, 3. The rhythm, 4. Sleep, 5. Lost time, 6. Chat, 7. Many people, one Jenbina, 8. The home screen (+10 more)

### Community 112 - "test_chat_handler.py"
Cohesion: 0.16
Nodes (6): format_recalled_memories(), recalled_memories(), recent_conversation_window(), _when_said(), TestRecalledMemories, TestRecentConversationWindow

### Community 113 - "ProviderCase"
Cohesion: 0.10
Nodes (4): ProviderCase, TestObserve, TestRealStakesInMinecraft, TestWorldWithALauncher

### Community 114 - "ChatTurn"
Cohesion: 0.11
Nodes (12): ChatTurn, check_return_greeting(), ensure_greeting(), _feel_and_credit(), _get_user_display_name(), handle_user_input(), Task 8: Chat on the shared being, and the privacy rule, TestBlockedMessage (+4 more)

### Community 115 - "Jenbina Blob Character"
Cohesion: 0.50
Nodes (4): Jenbina Favicon (assets/favicon.png), Content/Happy Expression (soft smile, round eyes), Jenbina Blob Character, Streamlit Page Icon / Browser Tab Favicon

### Community 116 - "requirements.txt Dependency Manifest"
Cohesion: 0.17
Nodes (21): .coveragerc coverage config, .env.example template, GitHub Actions Workflows README, Playwright E2E Tests Workflow, JENBINA_SKIP_AUTH E2E Auth Bypass Flag, Feedback Loop E2E Test Workflow, Run Unit Tests Workflow (PR gate), Codecov Coverage Upload (+13 more)

### Community 118 - "observe.js"
Cohesion: 0.14
Nodes (20): ANIMALS, biomeAt(), CRAFT_WHITELIST, craftable(), FOODS, HOSTILES, inventoryCounts(), isSheltered() (+12 more)

### Community 119 - "display_jenbina_image"
Cohesion: 0.23
Nodes (4): display_jenbina_image(), _portrait_path(), portrait(), TestPortrait

### Community 120 - "Blade Runner 2049 Theme Redesign"
Cohesion: 0.12
Nodes (15): 1. Palette, 2. Type, 3. Shell, 4. Timeline, 5. Status rail, 7. Sidebar and tab icon, Anti-goals (what would make this a failure even if it works), Blade Runner 2049 Theme Redesign (+7 more)

### Community 121 - "fix_llm_json"
Cohesion: 0.17
Nodes (4): LLM JSON Parsing via fix_llm_json, fix_llm_json(), TestFixLlmJson, build()

### Community 122 - "make_plan"
Cohesion: 0.18
Nodes (3): make_plan(), TestPlan, TestPlanningSystemReplan

### Community 123 - "shared_init.py"
Cohesion: 0.04
Nodes (45): _latest_world(), main(), live_rail(), draw(), live_timeline(), draw(), _top_goal(), NotHostingError (+37 more)

### Community 125 - "build_env"
Cohesion: 0.16
Nodes (4): Task 4: One iteration, the headless one, build_env(), TestBodyStateReachesHerDecision, TestPlanCompletionEvents

### Community 126 - "make_mock_llm"
Cohesion: 0.29
Nodes (4): make_experience(), make_mock_llm(), TestPlanningSystemEvaluation, TestPlanStepAnswer

### Community 133 - "test_no_private_output.py"
Cohesion: 0.20
Nodes (5): _collection_with(), _manager(), TestClearMemory, TestDebugControls, TestMemoryPrintsNoContent

### Community 136 - "create_basic_needs_chain"
Cohesion: 0.05
Nodes (8): create_maslow_decision_chain(), BasicNeeds, create_basic_needs_chain(), _hours_text(), NeedCategory, NeedLevel, TestChains, TestBasicNeedsBackwardCompatibility

### Community 138 - "LauncherCase"
Cohesion: 0.24
Nodes (3): Task 9: The inhabitants start and stop with her, InhabitantsCase, LauncherCase

### Community 139 - "sprites/__init__.py"
Cohesion: 0.15
Nodes (4): _chat_avatar(), _frame(), avatar_path(), Task 8: Chat avatars

### Community 140 - "two_people"
Cohesion: 0.26
Nodes (4): CapturingLLM, TestNothingCrossesBetweenPeople, chat(), two_people()

### Community 141 - "make_owner_id"
Cohesion: 0.18
Nodes (4): make_owner_id(), owner_is_dead(), _pid_namespace(), TestOwnerIdentity

### Community 143 - "timeline.py"
Cohesion: 0.11
Nodes (13): action_details_text(), build_timeline(), _event_row_html(), first_sentence(), _hhmm(), _marker_text(), _number(), _passes() (+5 more)

### Community 144 - "icon_html"
Cohesion: 0.18
Nodes (6): _data_uri(), icon_html(), icon_path(), Task 6: Pixel theme CSS and HTML helpers, 3. Left column: the timeline, TestIconAndDialog

### Community 145 - "hunt.test.js"
Cohesion: 0.06
Nodes (20): ACTIONS, createSession(), join(), start(), sessionEnded(), assert, { EventEmitter }, test (+12 more)

### Community 148 - "TestCheckInjectionBlock"
Cohesion: 0.06
Nodes (7): build_system_message(), make_refusal_response(), TestBuildSystemMessage, TestCheckInjectionBlock, TestCheckInjectionClean, TestCheckInjectionWarn, TestMakeRefusalResponse

### Community 149 - "test_planning_system.py"
Cohesion: 0.15
Nodes (4): make_step(), TestPlanningSystemIntegration, TestPlanningSystemSerialization, TestPlanStep

### Community 150 - "HostCase"
Cohesion: 0.23
Nodes (3): HostCase, TestRealStakes, TestSleep

### Community 151 - "build_scene"
Cohesion: 0.27
Nodes (4): build_scene(), talks(), TestPlayersInTheScene, with_players()

### Community 155 - "render_sheet"
Cohesion: 0.24
Nodes (3): render_sheet(), TestActionSheets, TestEmotionSheets

### Community 158 - "world.py"
Cohesion: 0.26
Nodes (6): _mood_factors(), season(), simulated_world_state(), time_of_day(), _weather(), make()

### Community 159 - "TestHomeScreen"
Cohesion: 0.26
Nodes (3): TestHomeScreen, fragment(), decorate()

### Community 160 - "Tamagotchi UI Implementation Plan"
Cohesion: 0.21
Nodes (9): Plan Document Format (Goal/Architecture/Tech Stack/Tasks with files, steps, tests, commit), Streamlit session_state Persistence, Superpowers executing-plans Workflow, Tamagotchi UI Implementation Plan, Tamagotchi UI Redesign Design Doc, Pure CSS/HTML Injection on Streamlit, Single-Column Tamagotchi Screen Layout, Three-Tier Information Hierarchy (+1 more)

### Community 161 - "_MindLockRelease"
Cohesion: 0.12
Nodes (6): _MindLockRelease, Changes made after the tasks, from review, Decisions this plan makes inside the spec's "left to the builder", Heartbeat Implementation Plan, Review Focus, How it works today

### Community 165 - ".deserialize"
Cohesion: 0.08
Nodes (9): BeingStateError, build_person(), Task 5: Building her, and moving the existing Jenbina, TestPersonCuriositySerialization, TestBuildPerson, TestUnreadableState, TestPersonSerializeConversations, TestSerialisation (+1 more)

### Community 166 - "WorldState"
Cohesion: 0.09
Nodes (7): get_world_state_summary(), WorldState, ConversationMemory, LocationNode, Entity-Relationship Model (Person / Needs / Memory / Environment / Cognition), One beat in Minecraft, TestChainRealWorldScenarios

### Community 168 - "get_world_description"
Cohesion: 0.13
Nodes (8): get_world_description(), _format_current_events(), _format_location_details(), _format_mood_factors(), _format_nearby_locations(), _format_open_locations(), _format_time_details(), _format_weather_details()

### Community 169 - "test_sprites.py"
Cohesion: 0.13
Nodes (6): sprite_path(), all_layers(), TestArtLayers, TestPalette, TestPaths, TestTimelineIcons

### Community 175 - "compose"
Cohesion: 0.22
Nodes (5): compose(), frame_layers(), render_frame(), Task 2: Body, hair, faces and the emotion states, TestCompose

### Community 176 - "os"
Cohesion: 0.04
Nodes (20): Test Suite Workflow (push/manual), Testing Guidelines (unittest.TestCase, mock external services, tests mirror modules), get_json_llm(), analyze_maslow_progress(), build_host(), _free_port(), streamlit_server(), _wait_for_server() (+12 more)

### Community 177 - "history_context"
Cohesion: 0.27
Nodes (3): history_context(), _summary_field(), TestHistoryContext

### Community 178 - "TestTalkingDuringAMoment"
Cohesion: 0.17
Nodes (8): TestTalkingDuringAMoment, chat(), during_the_beat(), during_the_beat(), _generate(), during_the_beat(), llm_fails(), during_the_beat()

### Community 179 - "create_memory_integration"
Cohesion: 0.22
Nodes (3): create_memory_integration(), example_usage(), TestMemoryIntegrationFactory

### Community 187 - "TestStateAndEvents"
Cohesion: 0.09
Nodes (4): StoreTestCase, TestLease, TestPeople, TestStateAndEvents

### Community 194 - "render_icon"
Cohesion: 0.33
Nodes (3): render_icon(), Task 4: Icons, TestIcons

### Community 195 - "Inner Life Surfacing via Prompt Engineering"
Cohesion: 0.33
Nodes (9): Safety Constraints (Asimov check chain + guardrails), JENBINA_SYSTEM_PROMPT, Deep Emotional Mirror Design Doc, Deep Emotional Mirror (Wow Effect), LLM-Generated Greetings (first-time & returning), Inner Life Surfacing via Prompt Engineering, Insight Generation (one deep observation), Model Split: GPT-5.2 user-facing, GPT-5-nano JSON internals (+1 more)

## Ambiguous Edges - Review These
- `research_user()` → `query_llm_knowledge() (planned function)`  [AMBIGUOUS]
  docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md · relation: calls

## Knowledge Gaps
- **7 isolated node(s):** `Single-Column Tamagotchi Screen Layout`, `Three-Tier Information Hierarchy`, `Streamlit Page Icon / Browser Tab Favicon`, `.coveragerc coverage config`, `Pytest Coverage PR Comment (MishaKav action)` (+2 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1655 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **84 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Person` connect `Person` to `InnerMonologueSystem`, `_make_mock_llm`, `CLAUDE.md Project Instructions`, `event_html`, `MetaCognitiveSystem`, `Message`, `test_autobiography.py`, `SocialCognitionSystem`, `test_rail.py`, `InsightSystem`, `TestPerson`, `LearningSystem`, `CuriositySystem`, `TestTalk`, `SelfNarrativeSystem`, `world_state.py`, `BeingStore`, `GoalSystem`, `PlanningSystem`, `host.py`, `TestMemoryIntegration`, `MaslowNeedsSystem`, `test_action_decision_chain.py`, `Experience`, `WorkingMemorySystem`, `.store_need_change_memory`, `TestSocialInteractionTracker`, `Plan`, `EmotionSystem`, `.advance`, `core/__init__.py`, `JenbinaHost`, `test_real_stakes.py`, `Deep Emotional Mirror Implementation Plan`, `.init_social_interaction_tracker`, `re`, `.update_all_needs`, `.run_iteration`, `TestOwnership`, `observation`, `HybridMemorySystem`, `typing`, `replay.py`, `adopt_existing`, `test_pixel_ui.py`, `Design`, `ProviderCase`, `ChatTurn`, `build_env`, `choose_outreach_target`, `create_basic_needs_chain`, `two_people`, `_MindLockRelease`, `.deserialize`, `WorldState`, `os`, `create_memory_integration`, `TestChainEdgeCases`, `._decide`, `TestSelfReflectionInTheAssessment`?**
  _High betweenness centrality (0.233) - this node is a cross-community bridge._
- **Are the 66 inferred relationships involving `Person` (e.g. with `create_action_decision_chain()` and `create_world_description_system()`) actually correct?**
  _`Person` has 66 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Single-Column Tamagotchi Screen Layout`, `Three-Tier Information Hierarchy`, `Streamlit Page Icon / Browser Tab Favicon` to the rest of the system?**
  _7 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `InnerMonologueSystem` be split into smaller, more focused modules?**
  _Cohesion score 0.0593505039193729 - nodes in this community are weakly interconnected._
- **Why does `File Structure` connect `File Structure` to `say.test.js`, `re`, `LauncherCase`?**
  _High betweenness centrality (0.065) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `GoalSystem` (e.g. with `MaslowNeedsSystem` and `Jenbina README`) actually correct?**
  _`GoalSystem` has 15 INFERRED edges - model-reasoned connections that need verification._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `research_user()` and `query_llm_knowledge() (planned function)`?**
  _Edge tagged AMBIGUOUS (relation: calls) - confidence is low._