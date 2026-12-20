# Graph Report - jenbina  (2026-12-20)

## Corpus Check
- 235 files · ~252,334 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 5, .ipynb 5, .example 1)

## Summary
- 5714 nodes · 14151 edges · 229 communities (138 shown, 91 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 1887 edges (avg confidence: 0.89)
- Token cost: 919,872 input · 0 output

## Graph Freshness
- Built from commit: `0f6658ef`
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
- Conversation
- PaloAltoLocationSystem
- SocialCognitionSystem
- app.py
- call_counter.py
- Design
- InsightSystem
- test_usage_limits.py
- TestLegacyPerson
- TestPerson
- Message
- CuriositySystem
- TestTalk
- .record_experience
- SelfNarrativeSystem
- generate_return_greeting
- test_evaluation.py
- make_mock_llm
- ._talk
- DynamicEventsSystem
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
- checked
- create_asimov_check_system
- LearningSystem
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
- generate_first_greeting
- test_timeline.py
- test_needs_prompt.py
- build.py
- pytest
- WeatherData
- package.json
- FirebaseAuth
- test_real_stakes.py
- Deep Emotional Mirror Implementation Plan
- make_plan
- with
- host.py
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
- timeline/__init__.py
- unavailable_notes
- .manager
- Lesson
- Inhabitants: someone to talk to in her Minecraft world
- typing
- MaslowNeedsSystem
- voice_prompt
- test_type
- replay.py
- bridge.js
- MaslowNeed
- saved_state
- TestRunnerInMinecraft
- test_rail.py
- TestBeatWithCompany
- test_pixel_ui.py
- StatusRail
- Step
- steps
- words.js
- test_autobiography.py
- .get_current_state
- recent_conversation_window
- .ready
- ChatTurn
- Jenbina Blob Character
- test_evaluation.py
- main
- observe.js
- .voice
- Blade Runner 2049 Theme Redesign
- fix_llm_json
- .from_dict
- shared_init.py
- TestTitles
- Calibration
- make_mock_llm
- TestHostLooksBack
- .update_all_needs
- .test_full_learning_cycle
- _manager
- create_basic_needs_chain
- build_env
- TestPeople
- .check_milestone
- two_people
- conftest.py
- TestUiExports
- timeline.py
- TestMaslowNeed
- hunt.test.js
- TestBridgeClient
- TestPerform
- TestCheckInjectionBlock
- Experience
- conversation_memory.py
- build_scene
- plain_name
- Design
- world.py
- render_sheet
- TestHostLeavesTheWorld
- auth_page.py
- TestHomeScreen
- clear_memory
- _MindLockRelease
- TestResolveAction
- TestScriptedLLM
- TestBeats
- session.test.js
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
- .create_plan
- TestTalkingDuringAMoment
- HybridMemorySystem
- setup_inhabitants.sh
- TestReplay
- provider.py
- history_context
- test_goal_system.py
- TestObserve
- defer_reason
- TestInhabitantsWatch
- prediction.py
- test_planning_system.py
- TestWorldWithALauncher
- match_action_key
- message_refusal
- render_icon
- Inner Life Surfacing via Prompt Engineering
- display_jenbina_image
- TestHearingAcrossBeats
- .format_goals_for_prompt
- TestStructuredDecision
- FakeProcess
- .get_goal_stats
- TestWorldFromEnv
- render_auth_page
- ._run
- _build_subsystem_context
- FakeBridge
- TestPredictionInMinecraft
- TestAdoption
- TestHeartLoop
- TestCookieKey
- TestMemoryIntegrationFactory
- TestPromptTemplates
- TestScorer
- InhabitantsCase
- TestInhabitantsWatcher
- TestSafetyGate
- .from_dict
- _drain_between
- .from_dict
- ._run
- TestTheBeat
- .test_near_identical_message_from_another_person_is_not_recalled
- inhabitant_settings

## God Nodes (most connected - your core abstractions)
1. `Person` - 191 edges
2. `GoalSystem` - 103 edges
3. `PlanningSystem` - 86 edges
4. `MaslowNeedsSystem` - 82 edges
5. `WorkingMemorySystem` - 76 edges
6. `UserDatabase` - 73 edges
7. `JenbinaHost` - 67 edges
8. `BeingStore` - 65 edges
9. `InnerMonologueSystem` - 64 edges
10. `handle_chat_interaction()` - 61 edges

## Surprising Connections (you probably didn't know these)
- `create_maslow_goal_setter()` --semantically_similar_to--> `Goal System Design`  [INFERRED] [semantically similar]
  core/needs/maslow_decision_chain.py → docs/plans/2026-02-07-goal-system-design.md
- `run_single_iteration_headless()` --semantically_similar_to--> `app.py Simulation Data Flow (6-step button-click pipeline + chat flow)`  [INFERRED] [semantically similar]
  core/simulation_runner.py → CURRENT_ARCHITECTURE_DIAGRAMS.md
- `search_web()` --semantically_similar_to--> `query_llm_knowledge() (planned function)`  [INFERRED] [semantically similar]
  core/research/user_research.py → docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md
- `Left to the builder` --references--> `StatusRail`  [INFERRED]
  docs/plans/2026-10-28-timeline-ui-redesign.md → core/ui/rail.py
- `Non-goals` --references--> `MetaCognitiveSystem`  [INFERRED]
  docs/plans/2026-11-15-heartbeat-design.md → core/cognition/meta_cognition.py

## Import Cycles
- None detected.

## Communities (229 total, 91 thin omitted)

### Community 0 - "InnerMonologueSystem"
Cohesion: 0.06
Nodes (18): InnerMonologueSystem, InnerThought, ThoughtMode, make_emotions(), make_high_needs(), make_mock_llm(), make_needs(), TestFormatting (+10 more)

### Community 1 - "_make_mock_llm"
Cohesion: 0.06
Nodes (5): _make_mock_llm(), _make_mock_llm_failing(), _make_mock_person(), TestCheckReturnGreetingIntegration, TestGenerateReturnGreeting

### Community 2 - "WorldLauncher"
Cohesion: 0.08
Nodes (6): is_local(), server_port(), WorldLauncher, watch(), Task 9: The inhabitants start and stop with her, TestHelpers

### Community 3 - "CLAUDE.md Project Instructions"
Cohesion: 0.10
Nodes (49): .coveragerc coverage config, .env.example template, GitHub Actions Workflows README, Playwright E2E Tests Workflow, JENBINA_SKIP_AUTH E2E Auth Bypass Flag, Feedback Loop E2E Test Workflow, Run Unit Tests Workflow (PR gate), Codecov Coverage Upload (+41 more)

### Community 4 - "inject_pixel_css"
Cohesion: 0.07
Nodes (19): inject_pixel_css(), nav_icon_css(), sprite_html(), get_jenbina_image_for_action(), 1. Sprite system, 2. Device shell and visual language, 3. Code changes, 5. Testing (+11 more)

### Community 5 - "MetaCognitiveSystem"
Cohesion: 0.07
Nodes (13): CognitiveProcess, MetaCognitiveInsight, MetaCognitiveSystem, _parse_json_object(), _shorten(), _make_mock_llm(), _process(), TestBoundedHistory (+5 more)

### Community 6 - ".launcher"
Cohesion: 0.12
Nodes (4): LauncherCase, TestEnsureReady, TestStart, TestStop

### Community 7 - "Conversation"
Cohesion: 0.07
Nodes (4): _import_partner(), Conversation, TestConversation, TestConversation

### Community 8 - "PaloAltoLocationSystem"
Cohesion: 0.07
Nodes (4): Location, PaloAltoLocationSystem, create_comprehensive_world_state(), TestActionCases

### Community 9 - "SocialCognitionSystem"
Cohesion: 0.12
Nodes (4): PersonModel, RelationshipState, SocialCognitionSystem, TestSocialCognitionSystem

### Community 10 - "app.py"
Cohesion: 0.06
Nodes (32): _latest_world(), main(), live_rail(), draw(), live_timeline(), draw(), _top_goal(), _hostname() (+24 more)

### Community 11 - "call_counter.py"
Cohesion: 0.13
Nodes (4): attach(), Attached, CallCounter, kind_of()

### Community 12 - "Design"
Cohesion: 0.12
Nodes (16): Actions, Code changes, Death, Design, Leaving the world safely, Needs the world owns, Observation, Pieces (+8 more)

### Community 13 - "InsightSystem"
Cohesion: 0.09
Nodes (7): build_person(), InsightSystem, TestBuildPerson, _make_mock_llm(), TestInsightSystem, TestPerPersonInsights, TestInsightAndResearchPrints

### Community 14 - "test_usage_limits.py"
Cohesion: 0.18
Nodes (7): email_allowed(), get_limits(), _int(), load_limits(), UsageLimits, TestEmailAllowed, TestLoadLimits

### Community 17 - "Message"
Cohesion: 0.09
Nodes (5): choose_outreach_target(), Message, TestOutreachTarget, TestMessage, TestMessage

### Community 18 - "CuriositySystem"
Cohesion: 0.13
Nodes (4): CuriositySystem, NoveltyEvent, TestCuriositySystem, TestCuriosityFromSurprise

### Community 19 - "TestTalk"
Cohesion: 0.16
Nodes (3): chatty_voice(), scripted_voice(), TestTalk

### Community 21 - "SelfNarrativeSystem"
Cohesion: 0.14
Nodes (3): NarrativeEvent, SelfNarrativeSystem, TestSelfNarrativeSystem

### Community 22 - "generate_return_greeting"
Cohesion: 0.15
Nodes (5): generate_proactive_message(), generate_return_greeting(), _make_mock_person(), TestGenerateProactiveMessage, TestGenerateReturnGreeting

### Community 23 - "test_evaluation.py"
Cohesion: 0.07
Nodes (19): LabelledAction, CreditingScore, current_resolvers(), decision_resolvers(), format_score(), invalid_decision(), _label(), labelled_decision() (+11 more)

### Community 24 - "make_mock_llm"
Cohesion: 0.28
Nodes (4): make_experience(), make_mock_llm(), TestGoalIds, TestGoalSystemProgress

### Community 26 - "DynamicEventsSystem"
Cohesion: 0.11
Nodes (5): DynamicEventsSystem, Event, Venue, EnvironmentState, Neighborhood

### Community 27 - "StreamCapture"
Cohesion: 0.11
Nodes (6): install_capture(), snapshot(), StreamCapture, TestBoundedBuffer, TestInstallCapture, TestStreamCapture

### Community 28 - "BeingStore"
Cohesion: 0.06
Nodes (7): BeingStore, Task 1: Storage for the being, TestStore, StoreTestCase, TestLease, TestStateAndEvents, TestTwoAccountsWithOneName

### Community 29 - "get_llm"
Cohesion: 0.07
Nodes (13): LLM JSON Parsing via fix_llm_json, get_json_llm(), get_llm(), get_recommended_llm(), model_for(), timeout_from_env(), _run_research(), Task 3: Make her state fit one being (+5 more)

### Community 30 - "simulation_runner.py"
Cohesion: 0.03
Nodes (36): create_meta_cognitive_action_chain(), decision_confidence(), create_world_description_system(), get_world_state_summary(), WorldState, BeatAbandoned, _canonical(), check_before_acting() (+28 more)

### Community 31 - "create_metadata_from_person_state"
Cohesion: 0.11
Nodes (8): basic_needs_to_json(), create_metadata_from_person_state(), format_recalled_memories(), recalled_memories(), _when_said(), TestBasicNeedsToJson, TestCreateMetadataFromPersonState, TestRecalledMemories

### Community 32 - "GoalSystem"
Cohesion: 0.16
Nodes (3): GoalSystem, TestGoalSystem, TestGoalSystemGeneration

### Community 33 - "PlanningSystem"
Cohesion: 0.11
Nodes (7): PlanningSystem, Planning System Design, Multi-step Chain-of-Thought Planning, Plan Step Completion Detection & Replan Trigger, TestWhatSheIsTold, TestPlanningSystem, TestPlanningSystemStats

### Community 34 - "host.py"
Cohesion: 0.17
Nodes (13): beats_today(), effective_interval(), _elapsed(), is_night(), lost_time(), next_beat_at(), RhythmConfig, should_fall_asleep() (+5 more)

### Community 37 - "checked"
Cohesion: 0.13
Nodes (5): improved_needs(), checked(), TestLearningFromSurprise, TestOutcomeAndSurprise, TestSurpriseOnTheTimeline

### Community 38 - "create_asimov_check_system"
Cohesion: 0.10
Nodes (7): _as_bool(), create_asimov_check_system(), check_asimov_compliance(), create_state_analysis_system(), TestAsimovCheckParseFailure, TestAsimovVerdictAsBool, TestStateAnalysisWithoutVerdict

### Community 39 - "LearningSystem"
Cohesion: 0.09
Nodes (6): LearningSystem, make_experience(), make_mock_llm(), TestDecisionFields, TestLearningSystemExtraction, TestLearningSystemIntegration

### Community 40 - "WorkingMemorySystem"
Cohesion: 0.06
Nodes (19): WorkingMemoryItem, WorkingMemorySystem, Critical Missing Flow Components (gap analysis), Working Memory Design, Focus Tied to Sleep Need, Salience-Based Working Memory Buffer (3-7 items), make_needs(), TestBufferCapacity (+11 more)

### Community 41 - "actions.js"
Cohesion: 0.17
Nodes (31): approachPlayer(), carried(), count(), craft(), craftOnce(), done(), drink(), eat() (+23 more)

### Community 42 - "EventLog"
Cohesion: 0.15
Nodes (5): EventLog, LifeEventLog, Global Constraints, Timeline UI Implementation Plan, TestHeadlessRunnerEvents

### Community 44 - "TestSocialInteractionTracker"
Cohesion: 0.05
Nodes (7): infer_emotional_tone(), SocialInteraction, SocialInteractionTracker, TestInferEmotionalTone, TestPromptWithoutNames, TestSocialInteraction, TestSocialInteractionTracker

### Community 47 - "Goal"
Cohesion: 0.12
Nodes (7): Goal, new_goal_id(), Goal System Design, Goal Generation Prompt (needs, traits, emotions, lessons -> up to 3 goals), Goal Horizons (short / mid / long-term), Hybrid Goal Progress Tracking, Milestone Check Prompt (achieved + explanation)

### Community 48 - "ChromaMemoryManager"
Cohesion: 0.08
Nodes (6): ChromaMemoryManager, parse_basic_needs_from_json(), test_current_memory(), test_memory(), test_conversation_retrieval(), test_sender_receiver_functionality()

### Community 49 - "ScriptedLLM"
Cohesion: 0.10
Nodes (7): _bullets(), _intention(), _number(), _plan_line(), ScriptedLLM, _section(), _urgent()

### Community 50 - "handle_chat_interaction"
Cohesion: 0.17
Nodes (8): _chat_avatar(), handle_chat_interaction(), Task 4: Return the insight text, not the prompt injection, TestTheChatRemembers, _make_mock_llm(), _make_mock_st(), TestChatRecall, TestHandleChatInteraction

### Community 52 - "Plan"
Cohesion: 0.08
Nodes (8): Plan, PlanStep, step_text(), plan_evidence(), TestEvidenceAndFinishing, one_step_plan(), TestMalformedStepTexts, _plan_fixture()

### Community 55 - ".advance"
Cohesion: 0.07
Nodes (5): HostCase, TestLostTime, TestRealStakes, TestSleep, TestTurnsAndStepOnce

### Community 56 - "StepEvidence"
Cohesion: 0.17
Nodes (8): StepEvidence, experience(), llm_answering(), structured_plan(), system_with(), TestFollowingIsCheckedByStructure, TestHonestDeferral, TestStructuredSteps

### Community 57 - "MemoryEvent"
Cohesion: 0.07
Nodes (3): MemoryEvent, TestHybridMemorySystem, TestMemoryEvent

### Community 58 - "MinecraftWorld"
Cohesion: 0.11
Nodes (4): MinecraftWorld, _set_need(), Scene, How it works today

### Community 59 - "UserDatabase"
Cohesion: 0.04
Nodes (12): UserDatabase, Task 1: Events table in UserDatabase, TestEventLog, TestCountRecentMessages, TestAdminMessageCounts, TestEvents, TestIsolation, TestListPersonStates (+4 more)

### Community 60 - "metrics.py"
Cohesion: 0.15
Nodes (14): _acted(), action_metrics(), _agreement(), compute_metrics(), _events(), goal_and_plan_metrics(), memory_metrics(), movement_metrics() (+6 more)

### Community 61 - "JenbinaHost"
Cohesion: 0.07
Nodes (6): JenbinaHost, life_day(), Changes made after the tasks, from review, Task 6: The host, Task 7: Standalone runner, TestSavedWorldMemory

### Community 62 - "generate_first_greeting"
Cohesion: 0.11
Nodes (3): generate_first_greeting(), TestGenerateFirstGreeting, TestGenerateFirstGreeting

### Community 63 - "test_timeline.py"
Cohesion: 0.11
Nodes (12): make_plan(), next_step_description(), record_action(), record_goal_changes(), record_move(), record_plan_finished(), record_plan_step(), record_replan() (+4 more)

### Community 64 - "test_needs_prompt.py"
Cohesion: 0.17
Nodes (9): full_needs(), format_needs_for_prompt(), format_pressing_needs(), need_ceilings(), pressing_needs(), _satisfactions(), needs(), TestFormatNeedsForPrompt (+1 more)

### Community 65 - "build.py"
Cohesion: 0.17
Nodes (9): check(), _file_matches(), main(), _pixels(), png_bytes(), render_all(), write_all(), Task 5: Build CLI, committed assets and path helpers (+1 more)

### Community 66 - "pytest"
Cohesion: 0.17
Nodes (4): Task 12: E2E tests, docs and the knowledge graph, _run_one_iteration(), sim_page(), TestFeedbackLoop

### Community 67 - "WeatherData"
Cohesion: 0.21
Nodes (5): TimeData, WeatherData, TestEnvironmentSimulator, TestTimeData, TestWeatherData

### Community 68 - "package.json"
Cohesion: 0.10
Nodes (24): dependencies, mineflayer@4.39.0, mineflayer-collectblock@1.6.0, mineflayer-pathfinder@2.4.5, vec3@0.1.10, description, engines, node (+16 more)

### Community 70 - "test_real_stakes.py"
Cohesion: 0.15
Nodes (8): fresh(), live(), steady(), TestANeglectedDay, TestBodyChangesAndLine, TestDeprivationClock, TestHealthCost, TestWeakness

### Community 71 - "Deep Emotional Mirror Implementation Plan"
Cohesion: 0.12
Nodes (17): Plan Document Format (Goal/Architecture/Tech Stack/Tasks with files, steps, tests, commit), Superpowers executing-plans Workflow, build_search_query(), generate_user_dossier(), parse_research_results(), research_user(), search_web(), Background User Research -> Psychological Dossier (+9 more)

### Community 72 - "make_plan"
Cohesion: 0.15
Nodes (4): format_places(), make_plan(), TestPlan, TestPlanningSystemReplan

### Community 73 - "with"
Cohesion: 0.05
Nodes (38): jobs, test, python-version, name, on, pull_request, permissions, contents (+30 more)

### Community 74 - "host.py"
Cohesion: 0.07
Nodes (11): BeingStateError, process_host(), _StatusSink, account_key(), address_name(), Lease, make_owner_id(), owner_is_dead() (+3 more)

### Community 75 - "world_from_env"
Cohesion: 0.08
Nodes (17): clean_line(), inhabitant_key(), _known_lines(), _read_answer(), _state_lines(), Voice, File Structure, Global Constraints (+9 more)

### Community 77 - "File Structure"
Cohesion: 0.20
Nodes (9): File Structure, Global Constraints, Pixel Art UI Implementation Plan, Review Focus, Task 10: Visual verification and e2e, Task 1: Palette and compositor, Task 3: Props, effects and the action states, Task 8: Chat avatars (+1 more)

### Community 79 - "steps"
Cohesion: 0.07
Nodes (28): JENBINA_SKIP_AUTH, OPENAI_API_KEY, environment, runs-on, steps, timeout-minutes, iterations_per_test, default (+20 more)

### Community 80 - "pixel_theme.py"
Cohesion: 0.07
Nodes (22): _keyword_pattern(), update_system_stage(), _data_uri(), dialog_html(), icon_html(), marker_html(), portrait_caption_html(), stage_pill_html() (+14 more)

### Community 81 - "Person"
Cohesion: 0.07
Nodes (20): Person, 1. One owner, 2. One record, 3. The rhythm, 4. Sleep, 5. Lost time, 6. Chat, 7. Many people, one Jenbina (+12 more)

### Community 82 - "scene.py"
Cohesion: 0.10
Nodes (21): _article(), available_actions(), best_food(), build_scene(), build_world_state(), celsius(), _craft_label(), describe() (+13 more)

### Community 83 - ".run_iteration"
Cohesion: 0.09
Nodes (8): HeadlessFixture, TestAfterTheAction, TestHeadlessParity, TestHeadlessProactive, check(), TestSleepGate, TestStructuredDecisionInTheBeat, TestUnusableDecisions

### Community 84 - "Jenbina's Minecraft world"
Cohesion: 0.09
Nodes (20): Anti-goals, Approaches, Goals, Intent, Left to the builder, Minecraft world: Jenbina lives in a real place, Non-goals, Risks (+12 more)

### Community 86 - "observation"
Cohesion: 0.21
Nodes (4): labels(), observation(), TestAvailableActions, TestPlaceAndScene

### Community 87 - "timeline/__init__.py"
Cohesion: 0.13
Nodes (19): format_duration(), lessons_text(), make_action(), make_body(), make_gap(), make_goal(), make_mood(), make_move() (+11 more)

### Community 90 - ".manager"
Cohesion: 0.18
Nodes (5): ManagerTestCase, TestDegradedStore, TestRecallIsPrivate, TestSemanticRecall, WordEmbeddings

### Community 91 - "Lesson"
Cohesion: 0.07
Nodes (5): Lesson, TestLearningSystemFormatting, TestLearningSystemReinforcement, TestLearningSystemSerialization, TestLearningSystemStats

### Community 92 - "Inhabitants: someone to talk to in her Minecraft world"
Cohesion: 0.10
Nodes (20): Anti-goals, Approaches, Code changes, Cost, Goals, Hearing, Inhabitants: someone to talk to in her Minecraft world, Intent (+12 more)

### Community 93 - "typing"
Cohesion: 0.04
Nodes (24): _bounded_reflection(), create_action_decision_chain(), process_action_decision(), format_destinations(), _invoke_and_parse(), strip_control_characters(), known_location_names(), get_world_description() (+16 more)

### Community 94 - "MaslowNeedsSystem"
Cohesion: 0.03
Nodes (16): action_effects(), analyze_maslow_progress(), create_maslow_action_executor(), create_maslow_decision_chain(), create_maslow_goal_setter(), nap_sleep_credit(), _hours_text(), MaslowNeedsSystem (+8 more)

### Community 95 - "voice_prompt"
Cohesion: 0.15
Nodes (3): voice_prompt(), StrictPerson, TestVoicePrompt

### Community 96 - "test_type"
Cohesion: 0.08
Nodes (25): test_type, jobs, test, name, on, push, workflow_dispatch, branches (+17 more)

### Community 97 - "replay.py"
Cohesion: 0.11
Nodes (14): _beat(), bind_decay_to(), _counts(), _difference(), _event_summary(), _fall_asleep(), _look_back(), new_being() (+6 more)

### Community 98 - "bridge.js"
Cohesion: 0.15
Nodes (23): Task 4: Bridge says a line and waits for the answer, act(), BRIDGE_PORT, BridgeError, hearing, http, leave(), log() (+15 more)

### Community 100 - "saved_state"
Cohesion: 0.15
Nodes (9): adopt_existing(), AdoptionReport, choose_user_to_adopt(), _experience_count(), _read_state(), Task 5: Building her, and moving the existing Jenbina, saved_state(), TestAdoptionSafety (+1 more)

### Community 102 - "test_rail.py"
Cohesion: 0.28
Nodes (5): HeartStatus, heartbeat_lines(), status(), TestHeartbeatAndMind, TestRequestedStep

### Community 104 - "test_pixel_ui.py"
Cohesion: 0.11
Nodes (16): Streamlit session_state Persistence, render_emotion_chips(), render_needs_bars(), Tamagotchi UI Implementation Plan, Tamagotchi UI Redesign Design Doc, Playful Tamagotchi Aesthetic (cream #FFF8F0, coral #FF8FAB, red->yellow->green bars, pulse on critical), Single-Column Tamagotchi Screen Layout, Three-Tier Information Hierarchy (+8 more)

### Community 105 - "StatusRail"
Cohesion: 0.09
Nodes (9): env_line_html(), NullRail, StatusRail, Task 9: The Streamlit runner updates the rail and records events instead of rendering, TestTimelineAndRail, TestActionAndSprite, portrait(), TestAboutYouIsReadOnly (+1 more)

### Community 106 - "Step"
Cohesion: 0.22
Nodes (7): decide(), Step, tick_and_stop(), asleep(), awake(), TestAsleep, TestAwake

### Community 108 - "steps"
Cohesion: 0.08
Nodes (23): environment, runs-on, steps, timeout-minutes, JENBINA_SKIP_AUTH, OPENAI_API_KEY, jobs, e2e (+15 more)

### Community 109 - "words.js"
Cohesion: 0.19
Nodes (16): GONE, OVERRUN, runRoutine(), settle(), assert, test, DIRECTIONS, hasSameOrBetterTool() (+8 more)

### Community 110 - "test_autobiography.py"
Cohesion: 0.04
Nodes (32): ago(), Autobiography, _clamp(), consolidation_prompt(), day_start(), DaySummary, Episode, episode_from_event() (+24 more)

### Community 111 - ".get_current_state"
Cohesion: 0.13
Nodes (9): Anti-goals, Approaches, Calls made without asking, Goals, Heartbeat: one Jenbina, living continuously, How it works today, Intent, Left to the builder (+1 more)

### Community 114 - "ChatTurn"
Cohesion: 0.10
Nodes (16): analyze_emotion_impact(), ChatTurn, check_return_greeting(), ensure_greeting(), _feel_and_credit(), _get_user_db_and_id(), _get_user_display_name(), handle_user_input() (+8 more)

### Community 115 - "Jenbina Blob Character"
Cohesion: 0.50
Nodes (4): Jenbina Favicon (assets/favicon.png), Content/Happy Expression (soft smile, round eyes), Jenbina Blob Character, Streamlit Page Icon / Browser Tab Favicon

### Community 116 - "test_evaluation.py"
Cohesion: 0.12
Nodes (5): longest_run(), suits_time(), record(), TestMetricFunctions, TestWorld

### Community 117 - "main"
Cohesion: 0.11
Nodes (4): build_host(), main(), TestBuildHost, TestHeartbeatMain

### Community 118 - "observe.js"
Cohesion: 0.14
Nodes (20): Task 3: Bridge sees players, ANIMALS, biomeAt(), blockIds(), CRAFT_WHITELIST, craftable(), FOODS, HOSTILES (+12 more)

### Community 120 - "Blade Runner 2049 Theme Redesign"
Cohesion: 0.12
Nodes (15): 1. Palette, 2. Type, 3. Shell, 4. Timeline, 5. Status rail, 7. Sidebar and tab icon, Anti-goals (what would make this a failure even if it works), Blade Runner 2049 Theme Redesign (+7 more)

### Community 121 - "fix_llm_json"
Cohesion: 0.16
Nodes (3): fix_llm_json(), TestFixLlmJson, build()

### Community 123 - "shared_init.py"
Cohesion: 0.10
Nodes (11): render_user_header(), _adopt_user_id(), _build_host(), get_host(), init_llm(), init_session_state(), require_auth(), save_person_state() (+3 more)

### Community 126 - "make_mock_llm"
Cohesion: 0.29
Nodes (4): make_experience(), make_mock_llm(), TestPlanningSystemEvaluation, TestPlanStepAnswer

### Community 128 - ".update_all_needs"
Cohesion: 0.14
Nodes (4): update_all_needs(), _sleep_tick(), example_usage(), TestBeingState

### Community 133 - "_manager"
Cohesion: 0.18
Nodes (5): _collection_with(), _manager(), TestAdminOnlyPages, TestClearMemory, TestMemoryPrintsNoContent

### Community 136 - "create_basic_needs_chain"
Cohesion: 0.03
Nodes (5): BasicNeeds, create_basic_needs_chain(), TestChainEdgeCases, TestChains, TestBasicNeedsBackwardCompatibility

### Community 137 - "build_env"
Cohesion: 0.19
Nodes (4): Task 10: The headless runner records the same events, build_env(), TestBodyStateReachesHerDecision, TestPlanCompletionEvents

### Community 140 - "two_people"
Cohesion: 0.20
Nodes (5): CapturingLLM, chat(), TestAChatLeavesNothingInSharedState, TestNothingCrossesBetweenPeople, two_people()

### Community 141 - "conftest.py"
Cohesion: 0.21
Nodes (4): port_open(), _free_port(), streamlit_server(), _wait_for_server()

### Community 143 - "timeline.py"
Cohesion: 0.06
Nodes (24): action_icon(), delta_badge_html(), event_html(), action_details_text(), build_timeline(), _event_row_html(), first_sentence(), _hhmm() (+16 more)

### Community 145 - "hunt.test.js"
Cohesion: 0.07
Nodes (21): Task 2: Bridge hearing, ACTIONS, createHearing(), drain(), assert, test, assert, { EventEmitter } (+13 more)

### Community 146 - "TestBridgeClient"
Cohesion: 0.23
Nodes (3): FakeResponse, TestBridgeClient, opener()

### Community 148 - "TestCheckInjectionBlock"
Cohesion: 0.06
Nodes (9): build_system_message(), check_injection(), make_refusal_response(), Her voice, TestBuildSystemMessage, TestCheckInjectionBlock, TestCheckInjectionClean, TestCheckInjectionWarn (+1 more)

### Community 149 - "Experience"
Cohesion: 0.08
Nodes (6): decision_ids(), decision_plan_step(), Experience, new_lesson_id(), TestExperience, TestPersonSelfNarrativeSerialization

### Community 151 - "build_scene"
Cohesion: 0.19
Nodes (3): talks(), TestPlayersInTheScene, with_players()

### Community 152 - "plain_name"
Cohesion: 0.16
Nodes (6): plain_name(), safe_speech(), speech_line(), Task 5: Players, heard lines and talk actions in her scene, TestProfiles, TestSpeech

### Community 153 - "Design"
Cohesion: 0.12
Nodes (15): 10. Code changes, 1. Pages, 2. Shell, 6. The runner, 7. Bug fixes in scope, 8. Error handling, 9. Testing, Anti-goals (what would make this a failure even if it works) (+7 more)

### Community 154 - "world.py"
Cohesion: 0.21
Nodes (6): _mood_factors(), season(), simulated_world_state(), time_of_day(), _weather(), make()

### Community 155 - "render_sheet"
Cohesion: 0.24
Nodes (3): render_sheet(), TestActionSheets, TestEmotionSheets

### Community 158 - "auth_page.py"
Cohesion: 0.13
Nodes (5): _get_credentials_path(), _get_redirect_uri(), _get_user_db(), log_out(), TestLogOut

### Community 159 - "TestHomeScreen"
Cohesion: 0.15
Nodes (5): ChatRefused, NotHostingError, TestHomeScreen, fragment(), decorate()

### Community 160 - "clear_memory"
Cohesion: 0.21
Nodes (5): clear_memory(), main(), MemoryStoreUnavailable, TestClearMemory, TestTheScriptOpensThePersistentStore

### Community 164 - "TestScriptedLLM"
Cohesion: 0.14
Nodes (7): classify(), prompt_text(), ScriptedReply, format_categories(), TestTheBeatRemembers, invoke(), TestScriptedLLM

### Community 165 - "TestBeats"
Cohesion: 0.16
Nodes (4): BeatFailed, TestBeats, undecided(), reflecting()

### Community 166 - "session.test.js"
Cohesion: 0.18
Nodes (8): createSession(), join(), start(), sessionEnded(), assert, fakeWorld(), world, test

### Community 169 - "test_sprites.py"
Cohesion: 0.10
Nodes (7): _frame(), all_layers(), TestArtLayers, TestPalette, TestPaths, TestPortraits, TestTimelineIcons

### Community 175 - "compose"
Cohesion: 0.22
Nodes (5): compose(), frame_layers(), render_frame(), Task 2: Body, hair, faces and the emotion states, TestCompose

### Community 176 - "os"
Cohesion: 0.06
Nodes (14): Test Suite Workflow (push/manual), Testing Guidelines (unittest.TestCase, mock external services, tests mirror modules), main(), Test Suite README, Chain Tests README, Mock LLM invoke Pattern, Isolated Test Environment (temp dirs, mocked Neo4j), main() (+6 more)

### Community 178 - "TestTalkingDuringAMoment"
Cohesion: 0.19
Nodes (8): TestTalkingDuringAMoment, chat(), during_the_beat(), during_the_beat(), _generate(), during_the_beat(), llm_fails(), during_the_beat()

### Community 179 - "HybridMemorySystem"
Cohesion: 0.12
Nodes (8): ConversationMemory, HybridMemorySystem, LocationNode, PersonNode, create_memory_integration(), MemoryIntegration, Entity-Relationship Model (Person / Needs / Memory / Environment / Cognition), Memory Integration Layer (semantic / relationship / temporal queries)

### Community 182 - "provider.py"
Cohesion: 0.20
Nodes (4): repo_root(), Outcome, _talks_per_day(), world_from_env()

### Community 183 - "history_context"
Cohesion: 0.27
Nodes (3): history_context(), _summary_field(), TestHistoryContext

### Community 187 - "defer_reason"
Cohesion: 0.27
Nodes (4): _canonical(), defer_reason(), valid_category(), valid_place()

### Community 189 - "prediction.py"
Cohesion: 0.10
Nodes (9): _chance(), compare(), Comparison, _need_name(), Outcome, parse_prediction(), Prediction, TestParsePrediction (+1 more)

### Community 190 - "test_planning_system.py"
Cohesion: 0.24
Nodes (3): make_step(), TestPlanningSystemIntegration, TestPlanStep

### Community 191 - "TestWorldWithALauncher"
Cohesion: 0.17
Nodes (3): ProviderCase, TestRealStakesInMinecraft, TestWorldWithALauncher

### Community 193 - "message_refusal"
Cohesion: 0.27
Nodes (3): message_refusal(), chat_refusal(), TestMessageRefusal

### Community 194 - "render_icon"
Cohesion: 0.33
Nodes (3): render_icon(), Task 4: Icons, TestIcons

### Community 195 - "Inner Life Surfacing via Prompt Engineering"
Cohesion: 0.27
Nodes (9): Safety Constraints (Asimov check chain + guardrails), JENBINA_SYSTEM_PROMPT, Deep Emotional Mirror Design Doc, Deep Emotional Mirror (Wow Effect), LLM-Generated Greetings (first-time & returning), Inner Life Surfacing via Prompt Engineering, Insight Generation (one deep observation), Model Split: GPT-5.2 user-facing, GPT-5-nano JSON internals (+1 more)

### Community 196 - "display_jenbina_image"
Cohesion: 0.27
Nodes (3): display_jenbina_image(), _portrait_path(), TestPortrait

### Community 203 - "render_auth_page"
Cohesion: 0.39
Nodes (3): render_auth_page(), _streamlit(), TestRenderAuthPage

### Community 209 - "TestAdoption"
Cohesion: 0.13
Nodes (3): holds_key(), TestAdoption, TestPersonState

## Ambiguous Edges - Review These
- `research_user()` → `query_llm_knowledge() (planned function)`  [AMBIGUOUS]
  docs/plans/2026-02-18-llm-knowledge-enriched-dossier.md · relation: calls

## Knowledge Gaps
- **7 isolated node(s):** `Single-Column Tamagotchi Screen Layout`, `Three-Tier Information Hierarchy`, `Streamlit Page Icon / Browser Tab Favicon`, `.coveragerc coverage config`, `Pytest Coverage PR Comment (MishaKav action)` (+2 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1839 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **91 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Person` connect `Person` to `InnerMonologueSystem`, `_make_mock_llm`, `CLAUDE.md Project Instructions`, `MetaCognitiveSystem`, `Conversation`, `SocialCognitionSystem`, `InsightSystem`, `TestLegacyPerson`, `TestPerson`, `Message`, `SelfNarrativeSystem`, `simulation_runner.py`, `GoalSystem`, `PlanningSystem`, `TestMemoryIntegration`, `LearningSystem`, `WorkingMemorySystem`, `.store_need_change_memory`, `TestSocialInteractionTracker`, `Goal`, `handle_chat_interaction`, `Plan`, `EmotionSystem`, `test_needs_prompt.py`, `test_real_stakes.py`, `Deep Emotional Mirror Implementation Plan`, `host.py`, `world_from_env`, `HostCase`, `observation`, `typing`, `MaslowNeedsSystem`, `voice_prompt`, `replay.py`, `saved_state`, `test_pixel_ui.py`, `StatusRail`, `test_autobiography.py`, `.get_current_state`, `ChatTurn`, `.update_all_needs`, `create_basic_needs_chain`, `build_env`, `two_people`, `Experience`, `os`, `HybridMemorySystem`, `TestWorldWithALauncher`, `TestStructuredDecision`, `TestAdoption`, `._run`, `person/__init__.py`?**
  _High betweenness centrality (0.191) - this node is a cross-community bridge._
- **Are the 42 inferred relationships involving `Person` (e.g. with `adopt_existing()` and `_import_partner()`) actually correct?**
  _`Person` has 42 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Single-Column Tamagotchi Screen Layout`, `Three-Tier Information Hierarchy`, `Streamlit Page Icon / Browser Tab Favicon` to the rest of the system?**
  _7 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `InnerMonologueSystem` be split into smaller, more focused modules?**
  _Cohesion score 0.060542309490416085 - nodes in this community are weakly interconnected._
- **Why does `MaslowNeedsSystem` connect `MaslowNeedsSystem` to `CLAUDE.md Project Instructions`, `PaloAltoLocationSystem`, `GoalSystem`, `WorkingMemorySystem`, `Goal`, `ScriptedLLM`, `EmotionSystem`, `StepEvidence`, `test_needs_prompt.py`, `test_real_stakes.py`, `Person`, `test_pixel_ui.py`, `test_evaluation.py`, `create_basic_needs_chain`, `TestScriptedLLM`, `os`, `HybridMemorySystem`, `.from_dict`, `._initialize_all_needs`?**
  _High betweenness centrality (0.048) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `GoalSystem` (e.g. with `MaslowNeedsSystem` and `Jenbina README`) actually correct?**
  _`GoalSystem` has 15 INFERRED edges - model-reasoned connections that need verification._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `research_user()` and `query_llm_knowledge() (planned function)`?**
  _Edge tagged AMBIGUOUS (relation: calls) - confidence is low._