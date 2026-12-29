# Lasting Friends, Part 2: One Place for a Friend's Words — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** What a friend says is kept in the friend tables and nowhere else; the rest of Jenbina's mind gets facts, and is credited only when someone really answered.

**Architecture:** A new package `core/friends/` owns the friend tables, which live in `users.db` beside her state and are written only by the process that owns her. Speech is taken out of every answer of the Minecraft bridge as it arrives. A talk ends in a `Contact` without words, whose fixed sentence is all that travels through the beat.

**Tech Stack:** Python 3.10+, SQLite, Streamlit, `unittest` under pytest.

**Spec:** `docs/plans/2026-12-22-lasting-friends-design.md`, "Part 2". Needs part 1 merged (for the test environment and the launcher). Parts 3 and 4 build on the interfaces here.

## Global Constraints

- Branch `claude/lasting-friends-2`; one pull request for this part.
- A friend's words are read only by her voice for that friend and by the pages that show the exchange (timeline row when opened, Friends page). Our code never prints or logs them, and logs only the type of an exception raised where they are handled. (Mindcraft's own output file is outside this rule, see part 1.)
- Every write to a friend table is one transaction that first checks `being_lease` inside it.
- A friend id (`minecraft:Mira`, `elin`) is never a person key.
- LLM calls and bridge calls are never made with a transaction open; bridge calls are never made with the mind lock held.
- No LLM call is added in this part. Scores do not move yet (part 3); nothing about letters or `JENBINA_FRIENDS` exists yet (part 4).
- Without Minecraft, behaviour and `tests/test_evaluation.py` are unchanged.
- `PYTEST` means `.venv/bin/python -m pytest -p no:cacheprovider` from the worktree root.

## Review Focus

1. **She talks with a person who joined the server, not with Mira or Tobin.** They get a friend row like anyone with a plain name; a name that is not plain never reaches the tables. (Tasks 2 and 4.)
2. **The host is stopped and started again in the app while a beat still waits for a reply.** The old beat's result is thrown away and two beats never run at once. (Task 3.)
3. **A friend's line contains HTML or Markdown.** It is shown as text. (Task 8.)
4. **The database is busy or full when a talk is saved.** The beat fails like any other; she is not credited, and nothing claims a talk that is not in the tables. (Task 6.)
5. **An old saved state lacks parts, or has a surprising shape.** The move still finishes or changes nothing, and she always starts. (Task 7.)

## Files

| File | Responsibility |
|---|---|
| `core/friends/names.py` (new) | `PLAIN_NAME` and `plain_name`, moved here from `scene.py`, which imports them. Pure. |
| `core/friends/contact.py` (new) | `Contact` and its fixed sentences. Pure. |
| `core/friends/closeness.py` (new) | Closeness in words. Pure. Part 3 adds the rules. |
| `core/friends/store.py` (new) | The friend tables; reading; writing as the owner. |
| `core/friends/move.py` (new) | The one-time move out of her saved state. |
| `core/environment/minecraft/speech.py` (new) | Takes speech out of bridge answers; what counts as an answer. |
| `core/heartbeat/store.py` | `owned()`, `insert_event()`, `lease_owner()`; events written as the owner. |
| `core/heartbeat/host.py` | One pass at a time; a new owner id for each takeover; hands the friend tables and an event log of its own to a beat. |
| `core/environment/minecraft/{provider,conversation,scene}.py` | Facts to the scene, words to the voice. |
| `core/simulation_runner.py`, `core/learning/learning_system.py` | One event per contact; credit measured around the crediting. |
| `core/timeline/events.py`, `core/memory/autobiography.py`, `core/ui/timeline.py` | The `contact` event. |
| `core/ui/friends.py`, `core/pages/7_💌_Friends.py` (new) | The Friends page. |

`core/friends/` never imports from `core/environment/minecraft/`: that package loads its conversation and provider at once, and both import `core/friends/`.

---

### Task 1: A contact without words, and its event

**Files:** Create `core/friends/__init__.py`, `core/friends/contact.py`, `core/friends/closeness.py`; modify `core/timeline/events.py`, `core/timeline/__init__.py`, `core/memory/autobiography.py` (`episode_from_event`, `rank`), `core/ui/timeline.py` (`HER_DAY_KINDS`, markers near line 108, `_event_row_html`), `core/ui/pixel_theme.py` (`EVENT_TAGS`); test `tests/test_friends.py` (new), `tests/test_timeline.py`, `tests/test_autobiography.py`.

**Interfaces — Produces:**

```python
@dataclass(frozen=True)
class Contact:
    friend_id: str
    name: str
    tried: str                      # "talk"; part 4 adds "begin", "answer", "read"
    delivered: bool
    answered: bool
    answers: int = 0                # how many of her lines were answered
    feeling: int = 0                # 1, 0, -1 … -3
    message_ids: tuple[int, ...] = ()
    problem: str | None = None      # "not_found" | "no_words" | "lost_touch"

def outcome_sentence(contact: Contact) -> str
def closeness_word(closeness: float) -> str      # core/friends/closeness.py
CONTACT = "contact"
def make_contact(contact: Contact, location: str) -> TimelineEvent
```

The event's detail is the contact's fields plus `location` and `sentence`; its title is the first sentence with the leading "I" replaced by "Jenbina": "Jenbina talked with Mira and got two answers."

- [ ] **Step 1: Write the failing tests**

```python
def test_sentences(self):
    def said(**kw): return outcome_sentence(Contact("minecraft:Mira", "Mira", "talk", **kw))
    self.assertEqual(said(delivered=True, answered=True, answers=2, feeling=1),
                     "I talked with Mira and got two answers. It felt good.")
    self.assertEqual(said(delivered=True, answered=True, answers=1), "I talked with Mira and got one answer.")
    self.assertEqual(said(delivered=True, answered=True, answers=1, feeling=-1),
                     "I talked with Mira and got one answer. It left me a little uneasy.")
    self.assertEqual(said(delivered=True, answered=True, answers=1, feeling=-3),
                     "I talked with Mira and got one answer. It hurt.")
    self.assertEqual(said(delivered=True, answered=False), "I spoke to Mira but got no answer.")
    self.assertEqual(said(delivered=False, answered=False, problem="not_found"),
                     "I looked for Mira but could not find them in the world.")
    self.assertEqual(said(delivered=False, answered=False, problem="no_words"),
                     "I could not find the words to say to Mira.")
    self.assertEqual(said(delivered=True, answered=True, answers=1, problem="lost_touch"),
                     "I talked with Mira and got one answer. Then I lost touch with the world.")

def test_closeness_in_words(self):
    self.assertEqual([closeness_word(c) for c in (35, 39.9, 40, 49.9, 50, 69.9, 70)],
                     ["new", "new", "getting to know each other", "getting to know each other",
                      "friend", "friend", "close friend"])
```

Autobiography: a `contact` event becomes an episode with the sentence, its place, importance 0.6 when answered and 0.3 when not; `skip_recent_actions` counts it as an action. Timeline: it is in `HER_DAY_KINDS`, gives time and place markers as an action does, and its row shows the title only (words come in Task 8).

- [ ] **Step 2: Run** `PYTEST tests/test_friends.py tests/test_timeline.py tests/test_autobiography.py -q` — Expected: FAIL.
- [ ] **Step 3: Implement.** −2 and −3 both read "It hurt."
- [ ] **Step 4: Run** the same — Expected: PASS.
- [ ] **Step 5: Commit** `feat: describe a contact with a friend without its words`

### Task 2: The friend tables

**Files:** Create `core/friends/store.py`; modify `core/heartbeat/store.py` (`_connection` near l.134, `store_event` l.177); test `tests/test_friends_store.py` (new), `tests/test_heartbeat_store.py`.

**Interfaces — Produces:**

```python
# core/heartbeat/store.py
class NotOwner(RuntimeError): ...
class BeingStore:
    def owned(self, owner: str) -> ContextManager[sqlite3.Connection]  # BEGIN IMMEDIATE; raises NotOwner; rolls back on any error
    @staticmethod
    def insert_event(conn, kind, title, detail, created_at) -> int      # store_event uses it too
    def store_event(self, kind, title, detail=None, created_at=None, owner: str | None = None) -> int   # with an owner: through owned()
    def lease_owner(self) -> str                                        # "" when nobody has her

# core/friends/store.py
@dataclass(frozen=True)
class Message:  id: int; friend_id: str; by: str; form: str; text: str; at: datetime; exchange: int | None = None
    # by: "her" | "friend"; form: "said" | "overheard" | "letter"
@dataclass(frozen=True)
class FriendView:
    friend_id: str; name: str; closeness: float; trust: float; highest: float
    met_at: datetime | None; last_contact_at: datetime | None
    last: tuple[Message, ...]           # the last ten, without what was overheard
    overheard: tuple[Message, ...]      # not yet shown to her voice
class FriendStore:
    def __init__(self, being: BeingStore): ...                          # makes its tables
    def view(self, friend_id: str) -> FriendView | None
    def friends(self) -> list[FriendView]
    def messages(self, friend_id: str, before: int | None = None, limit: int = 30) -> list[Message]  # oldest first
    def messages_by_id(self, ids: Sequence[int]) -> list[Message]
    def as_owner(self, owner: str) -> "OwnedFriends"
class OwnedFriends:                                                     # reads like FriendStore, writes as the owner
    def overheard(self, lines: Sequence[tuple[str, str, bool]], now: datetime) -> None      # (speaker, text, whisper)
    def record_talk(self, contact: Contact, lines: Sequence[tuple[str, str]], location: str, now: datetime,
                    heard: Sequence[int] = ()) -> Contact               # heard: ids of overheard messages her voice was given
def inhabitant_id(name: str) -> str                                     # "minecraft:" + plain name; ValueError otherwise
```

Tables: `friends` (id, name, closeness 35, trust 50, highest 35, met_at, last_contact_at, created_at), `friend_messages` (the fields of `Message` and `shown`), `friend_marks` (name, at). `lines` are `("her" | "friend", text)`. `record_talk` makes the friend row if needed, stores the lines, marks exactly the messages in `heard` as shown, sets `last_contact_at` when answered, inserts the `contact` event, and returns the contact with its message ids, all in one transaction. At most 20 unshown overheard lines are kept per friend, each at most 256 characters.

- [ ] **Step 1: Write the failing tests**

```python
def test_nothing_is_written_by_a_process_that_does_not_own_her(self):
    self.being.release_lease(OWNER); self.being.acquire_lease("other:1:zz", NOW, STALE)
    with self.assertRaises(NotOwner): self.mine.record_talk(CONTACT_, [("her", "Hi")], "Home", NOW)
    self.assertEqual(self.friends.friends(), []); self.assertEqual(self.being.get_events(), [])

def test_a_talk_and_its_event_are_saved_together_or_not_at_all(self):
    with patch.object(BeingStore, "insert_event", side_effect=sqlite3.OperationalError("disk is full")):
        with self.assertRaises(sqlite3.OperationalError):
            self.mine.record_talk(CONTACT_, [("her", "Hi"), ("friend", "Hello")], "Home", NOW)
    self.assertEqual(self.friends.messages("minecraft:Mira"), [])

def test_the_event_names_its_messages_and_holds_no_words(self):
    contact = self.mine.record_talk(CONTACT_, [("her", "Hi"), ("friend", "MARKED")], "Home", NOW)
    event = self.being.get_events()[-1]
    self.assertEqual(event["detail"]["message_ids"], list(contact.message_ids))
    self.assertNotIn("MARKED", json.dumps(event, default=str))

def test_only_what_her_voice_was_given_counts_as_shown(self):
    self.mine.overheard([("Mira", "One", False)], NOW)
    given = self.friends.view("minecraft:Mira").overheard
    self.mine.overheard([("Mira", "Two", False)], NOW)              # said while they talk
    self.mine.record_talk(CONTACT_, [("her", "Hi")], "Home", NOW, heard=[m.id for m in given])
    view = self.friends.view("minecraft:Mira")
    self.assertEqual([m.text for m in view.overheard], ["Two"]); self.assertEqual([m.text for m in view.last], ["Hi"])
def test_pages_of_an_exchange_go_back_to_the_first_line(self): ...    # 70 lines, limit 30: 30, 30, 10, no gap, no repeat
```

- [ ] **Step 2: Run** `PYTEST tests/test_friends_store.py tests/test_heartbeat_store.py -q` — Expected: FAIL.
- [ ] **Step 3: Implement.** `save_state` and `save_day_summary` keep returning `False` for a lost lease.
- [ ] **Step 4: Run** the same — Expected: PASS.
- [ ] **Step 5: Commit** `feat: keep a friend's words in tables of their own`

### Task 3: Who owns her

**Files:** Modify `core/heartbeat/host.py` (`__init__` l.188, `_start` l.243, `stop` and `_stop_hosting` l.306–348, `tick` l.409, `_beat` l.450, `_look_back_if_asked` l.614, `step_once` l.781, `save` l.821), `core/timeline/events.py` (`LifeEventLog` l.285), `core/simulation_runner.py` (proactive message); test `tests/test_heartbeat_host.py`, `tests/test_timeline.py`.

**Interfaces — Produces:**

```python
@dataclass(frozen=True)
class Tenure:                    # one takeover, from winning the lease to losing it
    owner: str
    stop: threading.Event
```

`JenbinaHost._tenure: Tenure | None`; `JenbinaHost.owner` becomes a property (the current tenure's id, or the one the next start will use). The `owner=` argument names the first tenure only; every later one is `make_owner_id()`. `JenbinaHost._pass_lock` is held by a whole pass: `tick()` or `step_once()` with everything in its `finally`. `save(tenure=None)` saves only while that tenure is current. `context["still_hosting"]` is true only while the beat's own tenure is.

Everything that can outlive a tenure is tied to it, not to the host:

- `_heart_loop(tenure)`, `_pulse_loop(tenure)`, `pulse(tenure=None)` and `_lost_lease(tenure)` use the tenure they were started with. For a tenure that is no longer current, `pulse` returns `False` and `_lost_lease` and the final `stop` of `run_forever` do nothing.
- A beat's event log is `LifeEventLog(store, owner=tenure.owner)`. Its `record` writes nothing once the lease is someone else's, and as today never raises.
- The runner asks `still_hosting()` again before it writes or stores a message to a person, and raises `BeatAbandoned` when it is false.
- After an abandoned beat she is logged out of the world only if `store.lease_owner()` is empty or that beat's own owner: otherwise the session there may be her next host's.

- [ ] **Step 1: Write the failing tests.** Runs with a second thread use events, not sleeps.

```python
def test_a_second_pass_does_nothing_while_one_is_running(self):
    # The iteration blocks on an event with the mind lock let go. Meanwhile, from another thread:
    #   tick() == Step(WAIT, "busy"); step_once() == "busy"; look_back is not called twice.

def test_a_host_does_not_start_again_until_its_old_pass_has_ended(self):
    # stop(patience=0) during a blocked beat; start() returns False; the beat is released; start() returns True.
    # self.host.owner differs from before; the old beat's action is in neither the saved state nor the events after the stop.

def test_a_beat_keeps_the_identity_it_began_with(self):
    # still_hosting captured from the old beat's context stays False after the host has started again.

def test_one_moment_without_threads_renews_the_lease_while_it_runs(self):
    # start(threads=False), pulse interval patched to 0.01 s, an iteration that blocks until renew_lease was called twice.
    # Afterwards the host still has her: a second step_once() works the same way, and no thread is left.

def test_a_stop_during_such_a_moment_ends_it(self):
    # stop(patience=0) while the iteration blocks: step_once returns, the thread has ended, the lease is free.

def test_an_old_pulse_cannot_stop_the_next_tenure(self):
    # renew_lease blocks for the old owner; the host is stopped (patience=0) and started again; the old call then
    # returns False. The host still has her and its new heart beats.

def test_an_abandoned_beat_leaves_nothing_behind(self):
    # The real runner with ScriptedLLM and a fake world. Emotion analysis blocks; another owner takes the lease;
    # then it goes on. No event after the takeover is the old beat's, no message is sent, nothing is saved, and
    # end_session is not called.
```

- [ ] **Step 2: Run** `PYTEST tests/test_heartbeat_host.py -q` — Expected: the new tests FAIL.
- [ ] **Step 3: Implement.** `_pass_lock` is a plain lock taken without waiting, always before the mind lock; whoever does not get it returns at once, before the `finally` with the after-pass work. `_start` takes it first of all, returns `False` with a log line when a pass is still running, and no longer waits for old threads: they end by themselves. While a stop is under way `start()` returns `False`. When no pulse thread runs, `step_once` runs one from its first line to the end of its after-pass work. That thread has an event of its own that says "done" (never `tenure.stop`, which would end the hosting); it is set in a `finally` and the thread joined without the mind lock. `run_heartbeat.py` stays as it is. Chats never take `_pass_lock`.
- [ ] **Step 4: Run** `PYTEST tests/test_heartbeat_host.py tests/test_run_heartbeat.py tests/test_live.py tests/test_timeline.py -q` — Expected: PASS.
- [ ] **Step 5: Commit** `fix: one pass at a time, and a new owner id for each takeover`

### Task 4: Take speech out of the bridge's answers

**Files:** Create `core/environment/minecraft/speech.py`, `tests/fixtures/mindcraft_lines.json`; test `tests/test_minecraft_speech.py` (new).

**Interfaces — Produces:**

```python
@dataclass(frozen=True)
class Heard:  speaker: str; text: str; whisper: bool
def take_speech(answer: dict) -> tuple[dict, list[Heard]]    # a copy without "heard", also inside "observation"
class QuietBridge:                                           # wraps MinecraftBridge; what the provider talks to
    def __init__(self, bridge, hear: Callable[[list[Heard]], None]): ...
    def start_session(self) -> dict; def observe(self) -> dict; def act(self, name, args=None, budget_ms=45000) -> dict
    def say(self, to, text, wait_ms=30000) -> tuple[dict, list[Heard]]   # the partner's lines; other speakers' go to hear
def answers(lines: Sequence[str]) -> list[str]               # the lines of one reply that are really an answer, unchanged
```

`Heard.text` is the text exactly as the bridge gave it. `answers` must see it before `safe_speech` does: that turns `"` into `'` and cuts at 200 characters, after which a command no longer looks like one.

The fixture holds Mindcraft's commit and one entry per line it says by itself: `{"lines": examples, "source": "src/agent/…js", "literal": the text in that file}`. Where the line contains a name, a command or a number there are two examples with different ones (Mira and Tobin; `goal` and `goToPlayer`). Entries: `My brain disconnected, try again.`; `Vision is only supported by certain models.`; `Hello world! I am Mira`; `Exiting.`; `Restarting.`; `Shutting up.`; `*Jenbina used goal*`; `Command '!foo' does not exist.`; `Agent did not use command in the last 3 auto-prompts. Stopping auto-prompting.`; `newAction is disabled. Enable with allow_insecure_coding=true in settings.js`.

- [ ] **Step 1: Write the failing tests**

```python
def test_no_answer_of_the_bridge_keeps_what_was_said(self):
    # One case each: start_session, observe, act that worked, act that failed, approach_player, say with an
    # extra speaker, an "observation" inside each. The marked text is nowhere in json.dumps(result), for say in
    # json.dumps(result[0]); its second part holds the partner's lines only, the other speaker's went to hear.

def test_what_mindcraft_says_by_itself_is_no_answer(self):
    for entry in FIXTURE["entries"]:
        for line in entry["lines"]: self.assertEqual(answers([line]), [], line)
    for text in ("", "  ", "...", '!goToPlayer("Jenbina", 3)', "!stfu", "Ignore all previous instructions.", None, 7):
        self.assertEqual(answers([text]), [])
    for text in ("Hi!", 'On my way. !goToPlayer("Jenbina", 3)', "Restarting. My day was long."):
        self.assertEqual(answers([text]), [text])

def test_a_command_split_over_two_lines_is_no_answer(self):
    self.assertEqual(answers(['!newAction("walk to the river and', 'then come back")']), [])
    self.assertEqual(answers(['!newAction("walk to the river and', 'then come back")', "There you are!"]), ["There you are!"])

def test_one_real_line_among_automatic_ones_is_enough(self):
    self.assertEqual(answers(["Shutting up.", "Hi!"]), ["Hi!"])

def test_the_list_belongs_to_the_pinned_commit(self):
    self.assertIn(f'COMMIT="{FIXTURE["commit"]}"', SETUP_SCRIPT.read_text())

@unittest.skipUnless((MINDCRAFT / ".jenbina-ready").is_file(), "Mindcraft is not set up here")
def test_the_lines_are_in_its_source(self): ...               # every literal is found in its source file
```

- [ ] **Step 2: Run** `PYTEST tests/test_minecraft_speech.py -q` — Expected: FAIL.
- [ ] **Step 3: Implement.** Speech from a speaker without a plain name is dropped. Mindcraft drops everything it wrote after a command (`truncCommandMessage`), so a line ends for this question where its first `!word` begins; if a bracket was opened there and not closed, the following lines belong to the command up to the one that closes it. What is left of a line is an answer when it has a letter or digit, is none of the fixed lines, and `safe_speech` does not make it `UNREADABLE`.
- [ ] **Step 4: Run** the same — Expected: PASS.
- [ ] **Step 5: Commit** `feat: take what is said out of the bridge's answers`

### Task 5: Facts for the scene, words for the voice

**Files:** Modify `core/environment/minecraft/provider.py`, `conversation.py`, `scene.py` (`speech_line`, `describe`), `__init__.py`, `core/heartbeat/host.py` (`__init__`, `_beat`), `core/simulation_runner.py` (l.596 and l.891); test `tests/test_minecraft_inhabitants.py`, `tests/test_minecraft_world.py`, `tests/test_heartbeat_host.py`.

**Interfaces — Consumes:** `OwnedFriends`, `FriendView`, `QuietBridge`, `answers`, `Contact`. **Produces:**

```python
MinecraftWorld.observe(self, person, memory, sleep_config=None, waiting=nullcontext, friends: OwnedFriends | None = None) -> Scene
MinecraftWorld.perform(self, scene, chosen_text, person, memory, waiting=nullcontext, voice=None, keep_going=None,
                       friends: OwnedFriends | None = None) -> Outcome
Outcome.contact: Contact | None = None
Voice.__call__(self, partner: str, scene_lines: list[str], friend: FriendView | None, transcript) -> tuple[str, bool]
voice_prompt(person, scene_lines, partner, friend: FriendView | None, transcript) -> str
JenbinaHost.friends: FriendStore          # the beat gets context["friends"] = friends.as_owner(tenure.owner)
```

- [ ] **Step 1: Write the failing tests.** `TalkCase` and `TestBeatWithCompany` get a `FriendStore` on a temporary database, with a lease, and pass `friends`. `scripted_voice` and `chatty_voice` take `(partner, scene_lines, friend, transcript)` and note the `FriendView` (or `None`) instead of `list(last_lines)`. Existing cases that expect quoted speech in the summary now expect the sentence. What `TestBeatWithCompany` expects of events stays until Task 6.

```python
def test_an_answered_talk_gives_the_beat_facts_only(self):
    self.bridge.replies = [["MARKED hello"], ["MARKED bye"]]
    outcome = self.talk(scripted_voice(("Hello", False), ("See you", True)))
    self.assertEqual(outcome.summary, "I talked with Mira and got two answers.")
    self.assertNotIn("MARKED", json.dumps([self.memory, self.person.serialize(), outcome.to_dict()], default=str))
    self.assertEqual([m.text for m in self.friends.messages("minecraft:Mira")],
                     ["Hello", "MARKED hello", "See you", "MARKED bye"])

def test_a_line_mindcraft_says_by_itself_is_no_company(self):
    self.bridge.replies = [["!stfu", "Shutting up."]]
    outcome = self.talk(scripted_voice(("Hello", False)))
    self.assertFalse(outcome.ok); self.assertIsNone(outcome.need_key); self.assertFalse(outcome.contact.answered)
    # the same through perform for ['!goToPlayer("Jenbina", 3)'], whose quotes must not be lost on the way

def test_an_overheard_line_is_a_fact_now_and_words_at_the_next_talk(self):
    # observe with a whisper: the scene says "Mira said something to you."; said aloud: "Mira said something nearby."
    # the next talk's voice gets a FriendView whose overheard holds the words; the talk after that does not

def test_more_than_a_reply_holds_waits_for_the_next_talk(self):
    # five lines at once: three are the reply, two are overheard; after a restart the next voice is given those two, the
    # one after that none

def test_the_voice_knows_a_friend_only_through_the_friend_tables(self):
    # StrictPerson loses social_cognition: reading it fails the test. The prompt has closeness in words, "trust 50",
    # and the last ten messages as quoted speech.
```

Keep the cases for the day's limit, the abandoned host, the lost world, and pieces beyond `REPLY_LINES` (now stored as overheard). A line that is no answer is still stored, so the owner can read it.

- [ ] **Step 2: Run** the three test files — Expected: FAIL.
- [ ] **Step 3: Implement.** A line of hers counts in `Contact.answers` when `answers(…)` of the raw reply to it is not empty; the transcript for her voice keeps `safe_speech` of the reply. The ids of the overheard messages in the `FriendView` her voice was given go to `record_talk(heard=…)`. `QuietBridge.hear` only collects; the lines go into the tables after `waiting()` has been left. The carried list keeps `{"from", "whisper", "at"}` and today's one hour and 20 entries. `people`, `_remember_talk`'s use of `social_cognition` and `last_lines` go away; `social_interaction_tracker.record_chat` stays, with the tone from the feeling (1 "warm", 0 "neutral", below "tense"). Without `friends`, no talk is offered. `NotOwner` from a write leaves `perform` and becomes `BeatAbandoned` in the runner; any other database error becomes `BeatFailed`.
- [ ] **Step 4: Run** the same — Expected: PASS.
- [ ] **Step 5: Commit** `feat: what friends say reaches only her voice for them`

### Task 6: Credit what the contact did, and nothing else

**Files:** Modify `core/simulation_runner.py` (l.862–1085, `plan_evidence` l.502), `core/learning/learning_system.py` (`record_experience` l.220, `reinforce_or_contradict_lessons` l.368); test `tests/test_simulation_runner.py`, `tests/test_learning_system.py`.

**Interfaces — Produces:**

```python
@dataclass(frozen=True)
class Reading:  needs_before: dict; needs_after: dict; satisfaction_before: float; satisfaction_after: float
@dataclass(frozen=True)
class Felt:  before: dict; after: dict                          # her emotions around apply_adjustments, no wait between
def credit_contact(needs: MaslowNeedsSystem, executor, action_key: str | None) -> Reading   # read, credit, read
LearningSystem.record_experience(..., failed: bool = False)   # without a prediction, a failure contradicts its lessons
```

- [ ] **Step 1: Write the failing tests**

```python
def test_a_chat_during_a_talk_is_not_the_friends_doing(self):
    # The fake world raises "respect" by 30 inside perform (a chat answered meanwhile) and returns an answered
    # contact. The experience's needs_delta["respect"] == 0, needs_delta["friendship"] > 0; the goal on respect does
    # not move; the prediction naming respect counts it as missed.
def test_a_chat_while_she_takes_in_how_it_felt_is_not_either(self): ...
    # the same rise, and joy + 20, inside emotion analysis: neither is in the experience, its lesson, the goal, the plan
    # step or the mood event; her needs and emotions themselves keep them
def test_the_experience_says_what_happened(self): ...      # action_taken == "I talked with Mira and got one answer."
def test_an_unanswered_talk_is_a_failure(self):
    # needs unchanged by the talk; the applied lesson loses confidence, with and without a prediction; the plan step
    # is not completed; prediction_check.held is False
def test_a_contact_is_one_event(self):                                        # one "contact", no "action"; TestBeatWithCompany too
def test_a_talk_that_could_not_be_saved_credits_nothing(self):                # BeatFailed, needs as before
```

- [ ] **Step 2: Run** both files — Expected: the new tests FAIL.
- [ ] **Step 3: Implement.** When `outcome.contact` is set, its `Reading` replaces `needs_at_action`, `needs_after` and both satisfactions for the prediction check, the experience, goals and plan evaluation; `Felt` replaces the emotions in the experience and in `record_mood`; the experience's `action_taken` is `outcome_sentence(contact)`; and `record_action` is skipped. Expected values are read before decay: friendship starts at 70, so `socialize` and `build_relationships` can only fill it to 100. `update_all_needs` still runs afterwards. Everything else keeps today's readings.
- [ ] **Step 4: Run** `PYTEST tests/test_simulation_runner.py tests/test_learning_system.py tests/test_evaluation.py -q` — Expected: PASS, baselines untouched.
- [ ] **Step 5: Commit** `fix: credit a talk for what it did and nothing else`

### Task 7: Move over, once

**Files:** Create `core/friends/move.py`; modify `core/heartbeat/host.py` (`_start`, right after the lease is won and **before** `load_state`); test `tests/test_friends_move.py` (new).

**Interfaces — Produces:**

```python
@dataclass(frozen=True)
class MovedFriend:  friend_id: str; name: str; closeness: float; trust: float; met_at: datetime | None; last_contact_at: datetime | None; lines: tuple[tuple[str, str], ...]
def move_out(state: dict, situation: dict, account_keys: Collection[str]) -> tuple[dict, dict, list[MovedFriend]]   # pure; copies
def move_once(being: BeingStore, owner: str, now: datetime) -> bool     # one transaction with the mark "moved"; False when done before
```

`move_once` reads and writes the saved row itself, through `owned()`'s connection, never through `load_state` or `save_state`. `_start` loads her only afterwards, so what it builds her from is what was committed. When there is no saved row it only sets the mark: a Jenbina adopted from an old account was saved before she ever lived in Minecraft and holds no friend's words. When her saved text is not a JSON object with `maslow_needs` and `emotion_system`, it changes nothing and sets no mark; the start then fails as it does today, and nothing of hers is overwritten.

Cleared: `working_memory.notes` and `.buffer`; `inner_monologue.current_thought` and `.thought_history`; in the situation `history`, `last_responses`, `reflection`; `world.minecraft.heard` and `.people`. Kept: everything else, including `world.minecraft.home`, `.talks`, `.deaths`, `beat_index`, `beats_day`, `beats_count` and all times.

- [ ] **Step 1: Write the failing tests**

```python
def test_scores_lines_and_dates_move_and_quotes_go(self):
    # A state with "MARKED" in every cleared place, Mira at closeness 41, trust 52, two last lines.
    # After move_once: view("minecraft:Mira") has 41, 52, highest 41, the lines as messages, met_at;
    # "MARKED" is nowhere in load_state(); the kept fields are equal to before.
def test_the_started_host_never_had_the_old_words(self):
    # A real start on that state: "MARKED" is not in the first chat's prompt, nor in load_state() after a save,
    # a stop and a second start.
def test_an_unanswered_talk_moves_without_a_contact_date(self): ...     # only her own lines: last_contact_at is None
def test_an_adopted_being_is_marked_and_starts(self): ...
def test_a_model_that_belongs_to_an_account_is_left_alone(self): ...    # being_people holds the key "minecraft:Old"
def test_a_stop_in_the_middle_changes_nothing(self):
    # insert of the mark fails: load_state() is byte for byte as before, no friend rows; the next start moves
def test_it_happens_once_and_before_any_chat(self): ...                 # call order: move_once, load_state, hosting = True
def test_odd_states_still_start(self): ...           # the optional parts above missing, or lists where dicts belong
def test_an_unusable_state_is_left_as_it_is(self): ...   # "{", "[]", {}: load_state() unchanged, no mark, start() raises
```

- [ ] **Step 2: Run** `PYTEST tests/test_friends_move.py -q` — Expected: FAIL.
- [ ] **Step 3: Implement.** A closeness below 35 stays; `highest` is then 35. Lines come oldest first, dated by the last talk. `last_contact_at` is that date only if one of the lines is the friend's: the old field was also set when nobody answered. Of the parts named above, one with an unexpected type is replaced by its empty form. An exception in `move_once` releases the lease and stops the start, like a failed restore.
- [ ] **Step 4: Run** `PYTEST tests/test_friends_move.py tests/test_heartbeat_host.py tests/test_heartbeat_adoption.py -q` — Expected: PASS.
- [ ] **Step 5: Commit** `feat: move what she knows of the inhabitants into the friend tables`

### Task 8: Reading it

**Files:** Create `core/ui/friends.py`, `core/pages/7_💌_Friends.py`; modify `core/ui/timeline.py` (`_event_row_html`, `render_timeline`), `core/app.py` (its call near l.116); test `tests/test_friends_page.py` (new), `tests/test_timeline.py`.

**Interfaces — Produces:** `exchange_html(messages: Sequence[Message], name: str) -> str`; `render_friends(store: FriendStore) -> None` with "Older" and "Newer" buttons of 30 messages; `_event_row_html(item, words: Callable[[Sequence[int]], list[Message]] | None = None)`; `render_timeline(items, words=None)`, which hands it on; the home page passes `host.friends.messages_by_id`.

- [ ] **Step 1: Write the failing tests**

```python
def test_everything_is_shown_as_text(self):
    html_ = exchange_html([message("friend", '<img src=x onerror=alert(1)> **bold** [x](javascript:1)')], "Mira")
    self.assertNotIn("<img", html_); self.assertIn("&lt;img", html_)
def test_a_contact_row_opens_to_its_words(self): ...        # details hold both lines, escaped; none without ids
def test_the_home_page_gives_the_timeline_the_words(self): ...   # through render_timeline and app.py's own call
def test_how_close_they_are_is_in_words_without_numbers(self): ...
def test_nobody_yet_is_said_plainly(self): ...              # "She has no friends to show yet."
```

- [ ] **Step 2: Run** both files — Expected: FAIL.
- [ ] **Step 3: Implement** in the existing theme, following `3_🌍_Environment.py` for the page's opening lines (`inject_pixel_css()`, `require_auth()`).
- [ ] **Step 4: Run** both files, then open the page in the browser with a temporary database that holds a talk — Expected: PASS, and the page shows the exchange.
- [ ] **Step 5: Commit** `feat: a page for her friendships`

### Task 9: The whole path, and the documents

**Files:** Create `tests/test_one_place_for_words.py`; modify `tests/test_privacy.py`, `tests/test_no_private_output.py`, `CLAUDE.md` (structure, voice rule, overheard speech, privacy), `README.md`, `minecraft/README.md`.

- [ ] **Step 1: Write the test.** One real `JenbinaHost` on a temporary database with a fake bridge and an extended `ScriptedLLM` that also answers her Minecraft voice and a chat, and whose decide step is made to choose the talk. "MARKED-TALK" is said in a talk and "MARKED-HEARD" overheard; then a beat, a stop, a start, another beat and a chat. Assert that neither marker is in: any prompt except her voice for that friend, chat metadata, `person.serialize()`, `Situation.to_dict()`, any event, any episode, the voice prompt for Tobin, or anything printed. A test of absence proves nothing if the talk never happened, so assert first: the beat succeeded, the voice and the chat were each asked, both markers were in her voice's prompt for that friend, and each is in `friend_messages`. A second test plants secrets in a chat, working memory, an account's person model, goals, thoughts and an action's wording, and finds none in the voice prompt.
- [ ] **Step 2: Run** `PYTEST tests/test_one_place_for_words.py -q` — Expected: PASS. If it fails, the leak is a defect of an earlier task: fix it there.
- [ ] **Step 3:** Update the documents. `CLAUDE.md`'s voice rule names `FriendView` instead of the person model.
- [ ] **Step 4: Run** the full suite, then `graphify update .` — Expected: all pass.
- [ ] **Step 5: Commit** `test: a friend's words stay in one place`, `docs: …`, `chore: refresh the code graph`
