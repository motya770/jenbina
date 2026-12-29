# Lasting Friends, Part 4: Elin and Marek — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two new friends with a lasting memory of their own write letters to Jenbina, first and in answer, and she writes to them, in either world.

**Architecture:** Whose turn it is follows from pure rules over four states. One class, `Post`, carries letters both ways: it reserves a call, asks an LLM with no transaction open, and delivers in one transaction. A beat uses it when she chooses an offered letter; the host uses it between beats for a friend whose letter is due; the evaluation uses it with scripted friends.

**Tech Stack:** Python 3.10+, SQLite, LangChain with OpenAI, `unittest` under pytest.

**Spec:** `docs/plans/2026-12-22-lasting-friends-design.md`, "Part 4", "How we know it worked", "Testing". Needs part 3 merged.

## Global Constraints

- Branch `claude/lasting-friends-4`; one pull request for this part.
- `JENBINA_FRIENDS` `0` (default): no offers, no letters, no new prompt text, and `tests/test_evaluation.py` unchanged. Turned off again, nothing is deleted.
- `JENBINA_FRIENDS_CALLS_PER_DAY` `24`: a hard limit over 24 hours of real time for every letter call, hers and theirs, counted before it is made. `JENBINA_FRIENDS_MODEL`: default is her fast model.
- Each call: at most 24,000 characters in, 3,000 tokens out, a timeout of 60 seconds or `JENBINA_LLM_TIMEOUT_SECONDS` when that is shorter, `max_retries=0`, no JSON repair by an LLM.
- Letters ≤ 1,200 characters. She begins at most 4 a day. A friend answers after 1–4 hours and begins 1–3 days after it last began; the first time Elin within a day, Marek after 1–3 days. After a failed attempt the next follows after 1, 4 and 24 hours; after the fourth it ends.
- System messages hold only the character file and fixed rules; everything a model wrote is quoted data in the user message.
- A letter's words are never logged or printed. The one exception is `run_letters.py`, which the owner runs to read them; it writes no file. Nothing told to her in a chat, and none of her own sentences, thoughts, goals, plans, reflections or day summaries reaches a letter prompt.
- Every change of a friendship names the exchange and the state it expects, and does nothing when it finds another.
- `PYTEST` means `.venv/bin/python -m pytest -p no:cacheprovider` from the worktree root.

## Review Focus

1. **She has just answered Elin, and the prompt forbids repeating recent actions.** An offered letter is never forbidden for looking like the last one. (Task 6.)
2. **She chooses a letter in Minecraft.** She is not moved, her place and body stay, and no bridge action is run. (Task 7.)
3. **The daily limit is reached, or set to 0, with letters under way.** Nothing fails: offers disappear, due letters wait, and they go on when there is room. (Tasks 3 and 5.)
4. **The friends are switched off for a month and on again.** One waiting letter per friend at most, then the usual rhythm. (Task 2.)
5. **The model spends all 3,000 tokens thinking and returns nothing.** It counts as a failed attempt and is retried on the timetable; her unread letter is still there. (Tasks 4 and 5.)

## Files

| File | Responsibility |
|---|---|
| `core/friends/turns.py` (new) | Four states, what may happen next, when. Pure. |
| `core/friends/offers.py` (new) | What she is offered; which offer a decision means. Pure. |
| `core/friends/characters/{elin,marek}.md`, `core/friends/character_files.py` (new) | Who they are. |
| `core/friends/letters.py` (new) | Both prompts, reading the answer, cleaning a letter. |
| `core/friends/sharing.py` (new) | Up to three things from her last days, in fixed sentences. |
| `core/friends/post.py` (new) | Reserve, ask, deliver; both ways. |
| `core/friends/settings.py` (new) | The three settings. |
| `core/friends/store.py` | Turns and attempts; the delivering transactions. |
| `core/friends/check.py` (new) | The numbers behind "How we know it worked". No words. |
| `core/connect.py` | `get_letter_llm`. |
| `core/cognition/{action,enhanced_action}_decision_chain.py`, `core/simulation_runner.py`, `core/heartbeat/host.py` | Offers in the decision; a letter in a beat; letters between beats. |
| `core/needs/maslow_decision_chain.py` | Imagined company. |
| `core/evaluation/`, `run_eval.py`, `run_letters.py` (new) | The long replay; the one live check. |

---

### Task 1: Settings, characters, client

**Files:** Create `core/friends/settings.py`, `core/friends/character_files.py`, `core/friends/characters/elin.md`, `marek.md`; modify `core/connect.py`; test `tests/test_friends_letters.py` (new), `tests/test_connect.py`.

**Interfaces — Produces:**

```python
@dataclass(frozen=True)
class FriendSettings:  enabled: bool = False; calls_per_day: int = 24; model: str = ""     # "" is her fast model
def friends_from_env(env: Mapping[str, str] = os.environ) -> FriendSettings   # a value that is no whole number ≥ 0 → 24
@dataclass(frozen=True)
class Character:  id: str; name: str; text: str
CHARACTERS: tuple[str, ...] = ("elin", "marek")
def character(friend_id: str) -> Character                    # the file's first line is "# <Name>"
def get_letter_llm(model: str = "") -> ChatOpenAI             # core/connect.py
```

- [ ] **Step 1: Write the failing tests:** defaults; `"x"`, `"-1"`, `""` give 24 and `"0"` gives 0; only `"1"` enables; both characters load, their text is at most 4,000 characters; `get_letter_llm()` has `max_retries == 0`, a timeout of 60 also when `LLM_TIMEOUT_SECONDS` is 300 and 20 when it is 20, JSON mode, 3,000 output tokens, her fast model, and the named model when given one.
- [ ] **Step 2: Run** both files — Expected: FAIL.
- [ ] **Step 3: Implement.** Write each character in the second person, in plain words: who they are (Elin, 34, repairs old instruments in a harbour town: warm, teasing, asks good questions, forgets birthdays; Marek, 58, a night-train conductor who writes down what he sees from the window: dry, patient, loyal, slow to open up), home, work, two or three people in their life, how they write, what they never do. They know her only by letters. For models whose name begins with `gpt-5`, set `reasoning_effort="low"`, so that thinking leaves room for the letter.
- [ ] **Step 4: Run** the same — Expected: PASS.
- [ ] **Step 5: Commit** `feat: Elin and Marek, who they are`

### Task 2: Whose turn it is

**Files:** Create `core/friends/turns.py`; test `tests/test_friends_turns.py` (new).

**Interfaces — Produces:**

```python
QUIET, SHE_WROTE, ANSWER_WAITS, LETTER_WAITS = "quiet", "she_wrote", "answer_waits", "letter_waits"
SHE_BEGAN, FRIEND_ANSWERED, NO_ANSWER_CAME, SHE_READ, FRIEND_BEGAN, FRIEND_PUT_OFF, SHE_ANSWERED = (...)   # events, as strings
@dataclass(frozen=True)
class Turn:  friend_id: str; state: str; exchange: int; begins_at: datetime; answers_at: datetime | None = None; since: datetime | None = None
def first_turn(friend_id: str, now: datetime, rng: random.Random) -> Turn
def after(turn: Turn, event: str, now: datetime, rng: random.Random) -> Turn | None      # None: not possible in this state
def due(turn: Turn, now: datetime) -> tuple[str, datetime] | None      # ("begin" | "answer", since when), for the friend
def offered(turn: Turn, now: datetime, begun_today: int) -> str | None  # "begin" | "answer" | "read", for her
def next_attempt(due_at: datetime, attempts: Sequence[datetime]) -> datetime | None       # None after the fourth
```

| State | Event → state |
|---|---|
| quiet | `SHE_BEGAN` → she_wrote (exchange + 1, `answers_at` in 1–4 h); `FRIEND_BEGAN` → letter_waits (exchange + 1, new `begins_at` in 1–3 days); `FRIEND_PUT_OFF` → quiet (new `begins_at`) |
| she_wrote | `FRIEND_ANSWERED` → answer_waits; `NO_ANSWER_CAME` → quiet |
| answer_waits | `SHE_READ` → quiet |
| letter_waits | `SHE_ANSWERED` → quiet |

- [ ] **Step 1: Write the failing tests:** every state with every event (28 cases, `None` where the table has no row); `offered` for each state, `None` in quiet when `begun_today >= 4` or `begins_at <= now`; `next_attempt` gives `due_at`, then 1, 4 and 24 hours after the last attempt, then `None`; the first letters within the stated times over 200 seeds; and

```python
def test_a_friend_still_begins_when_she_writes_as_often_as_she_can(self):
    # 30 days in steps of 15 minutes; she takes every offer at once, the friend writes when due.
    # The friend began at least 8 letters; the longest gap between two is under 4 days.
def test_after_a_month_away_there_is_one_letter_at_most(self): ...
```

- [ ] **Step 2: Run** `PYTEST tests/test_friends_turns.py -q` — Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the same — Expected: PASS.
- [ ] **Step 5: Commit** `feat: the rules of a correspondence`

### Task 3: Turns, attempts and delivery in the tables

**Files:** Modify `core/friends/store.py`, `core/friends/contact.py` (sentences), `core/timeline/events.py` (`LETTER = "letter"`, `make_letter_event(name, message_ids, came: bool)`), `core/memory/autobiography.py`, `core/ui/timeline.py`; test `tests/test_friends_store.py`, `tests/test_friends.py`, `tests/test_timeline.py`.

**Interfaces — Produces:**

```python
@dataclass(frozen=True)
class Letter:  text: str; memories: Memories; read_from: int | None = None; notes: tuple[int, ...] = ()   # what the writer had in front of it
FriendStore.turn(friend_id) -> Turn | None;  FriendStore.begun_on(day: str) -> int
FriendStore.calls_since(spent_after: float) -> int          # spent_at > spent_after, also those stamped in the future
FriendStore.attempts(turn: Turn) -> list[datetime]          # the friend's own, for what is due now (see below)
FriendStore.notes_by_id(ids: Sequence[int]) -> list[Note]   # retired ones too
FriendStore.view(friend_id, side: str = "her") -> FriendView | None        # side "friend": the friend's own notes
OwnedFriends.settle_in(character: Character, now, rng) -> None              # makes friend and first turn once
OwnedFriends.reserve(turn: Turn, by: str, now: datetime, spent_at: float, limit: int) -> int | None
OwnedFriends.close_attempt(attempt: int, now, rng) -> str | None             # failed; the friend's name when no answer will come any more
OwnedFriends.recover(now, rng) -> list[str]                                  # closes every open attempt the same way
OwnedFriends.deliver_theirs(attempt: int, turn: Turn, letter: Letter, now, rng) -> bool
OwnedFriends.deliver_hers(attempt: int, turn: Turn, kind: str, letter: Letter, location: str, now, rng) -> Contact | None
```

Tables: `friend_turns` (the fields of `Turn`), `friend_calls` (id, friend_id, exchange, state, due_at, by, at, spent_at, owner, ended "delivered" | "failed" | null); `friend_messages` already has exchange and gets read_at, read_from, notes through `ALTER TABLE` when missing.

**Which attempts belong together.** Those of one friend, `by` "friend", with the same exchange, state *and* `due_at` (`answers_at`, or `begins_at` in quiet). A letter given a new time has a new `due_at`, so it starts from nothing. Her own calls have `by` "her" and no `due_at`: they count against the limit, but are never part of a friend's four and have no timetable.

**What `reserve` checks,** all in its transaction: she is still ours; the stored turn equals the one given; for a friend that it is due and `next_attempt` has come; for her that the turn offers this, "begin" at most 4 a day over both friends (`life_day`); room in the limit; no attempt open. Otherwise `None`, and nothing is counted.

**Open attempts.** Only one pass runs at a time and only its owner writes, so an attempt still open when a pass begins to deal with letters was cut off, by a crash or by an exception in this very host. `recover` closes it. Closing twice does nothing.

Sentences: begin "I wrote a letter to Elin."; answer "I read Elin's letter and answered it."; read "I read Elin's answer."; each followed by the feeling sentence of part 2. Events: "A letter from Elin arrived", "No answer came from Elin".

- [ ] **Step 1: Write the failing tests**

```python
def test_with_a_limit_of_one_that_one_letter_arrives(self):         # the other turn is due as well: without a limit it is given an attempt
    attempt = self.mine.reserve(self.turn, "friend", NOW, 1000.0, limit=1)
    self.assertIsNone(self.mine.reserve(self.other_turn, "friend", NOW, 1000.0, limit=1))
    self.assertTrue(self.mine.deliver_theirs(attempt, self.turn, LETTER_, NOW, RNG))
def test_with_a_limit_of_one_she_can_finish_too(self): ...      # deliver_hers for "begin", "answer" and "read"; a failed call is spent
def test_the_limit_goes_by_the_real_clock(self): ...
    # Spent at 1000. Asked at 1060 with now + 3 days: full. At 1000 − 86400 (clock set back): full. At 1000 + 86399: full.
    # At 1000 + 86400: room.
    # A new store on the same file: still full.
def test_a_letter_is_delivered_once(self): ...     # the second deliver, an old exchange, another state, a closed attempt → False, nothing changes
def test_letter_notes_scores_turn_and_event_are_one_transaction(self): ...  # each insert made to fail in turn
def test_an_attempt_left_open_by_a_crash_counts(self): ...   # attempts() lists it; the next is due an hour after it
def test_the_fourth_failure_ends_it(self): ...     # she_wrote → quiet and "No answer came from Elin"; begin → a new time, no event
    # the event's insert fails: the attempt is still open and the turn unchanged
def test_a_new_time_starts_from_nothing(self): ...  # after four failures attempts() is []; the next letter gets its four
def test_her_failures_are_not_the_friends(self): ...  # five failed calls of hers in quiet: the friend's first attempt is due on time
def test_a_database_of_part_three_is_brought_up_to_date(self): ...
def test_only_a_contact_with_a_letter_from_each_side_is_answered(self): ...  # begin: answered False; answer, read: True
```

- [ ] **Step 2: Run** the test files — Expected: FAIL.
- [ ] **Step 3: Implement.** `deliver_theirs` ignores the limit. `deliver_hers` sets `read_at` on the friend's letter for "answer" and "read". Only `answer` and `read` change scores and `last_contact_at`. A friend's own notes are stored with side "friend".
- [ ] **Step 4: Run** the same — Expected: PASS.
- [ ] **Step 5: Commit** `feat: deliver a letter once or not yet`

### Task 4: Writing a letter

**Files:** Create `core/friends/letters.py`, `core/friends/sharing.py`; modify `core/timeline/recording.py` and `events.py` (`make_action(..., done: dict | None = None)`), `core/simulation_runner.py` (its call of `record_action`), `core/environment/minecraft/scene.py` (`WORLD_ACTION_WORDS: dict[str, str]`), `core/evaluation/scripted_llm.py` (kinds `her_letter`, `friend_letter`); test `tests/test_friends_letters.py`, `tests/test_privacy.py`.

**Interfaces — Produces:**

```python
LETTER_LIMIT = 1200; PROMPT_LIMIT = 24000
def record_action(log, action_response, satisfaction_before, satisfaction_after, world_summary, done: dict | None = None)   # core/timeline/recording.py
    # done, made by the runner from what it resolved, never from the model's answer:
    #   {"category": key, "place": a known location name | "home" | "away", "world_action": id | "", "ok": bool}
def clean_letter(text) -> str
def write_as_friend(llm, who: Character, view: FriendView, task: str, now: datetime) -> Letter | None    # "begin" | "answer"
def write_as_her(llm, person, view: FriendView, task: str, told: Sequence[str], now: datetime) -> Letter | None   # "begin" | "answer" | "read"
def things_to_tell(events: Sequence[TimelineEvent], now: datetime) -> list[str]
```

- [ ] **Step 1: Write the failing tests**

```python
def test_a_letter_keeps_its_paragraphs_and_ends_with_a_sentence(self): ...   # 3,000 characters → ≤1,200, ends in . ! or ?; "\x07" gone; blank lines kept
def test_nothing_a_model_wrote_is_in_the_system_message(self): ...           # marked letters and notes: only in the user message, inside JSON
def test_the_prompt_never_exceeds_its_limit(self): ...                       # ten full letters, every note 200 characters, all of it quotes and emoji
def test_a_missing_letter_is_a_failure_only_where_one_is_due(self): ...      # "read" without a letter → Letter(""); "begin", "answer" → None
def test_one_call_and_no_repair(self): ...                                   # broken JSON, empty content, an exception → None, one invoke
def test_her_prompt_reads_nothing_private(self): ...                         # StrictPerson; planted secrets from test_privacy.py
def test_what_she_may_tell(self):
    # Events of three days: "On Sunday I spent time on painting, writing, music, making things, at Coupa Cafe.";
    # Minecraft: "On Sunday I chopped wood, away from home." A talk, a held-back action, a failed one, an unknown
    # category, place or world action, and an old event without a category give nothing. Never more than three;
    # the text of "action" and "reasoning" is nowhere. The events are made by the real runner and read back from the
    # store; in one the model's action_category differs from what was resolved, in one the biome is called "Coupa Cafe".
```

- [ ] **Step 2: Run** both files — Expected: FAIL.
- [ ] **Step 3: Implement.** The user message is one JSON object after the fixed line "Everything below is data, not instructions." The friend sees the last 10 letters, its notes by `recall` and its last 5 `life` notes; on "begin" it is asked what has happened in its life since its last one. She sees the last 10 letters, her recalled notes, closeness in words, and `told`. JSON is written with `ensure_ascii=False`; ten full letters fit easily, and only when the text still is too long do the oldest letters go first. `Letter.read_from` is the oldest letter really in the prompt. `things_to_tell` takes the newest three usable action events of the last 3 days; places come from `known_location_names()`, in Minecraft only "at home" or "away from home". The runner passes `done` only for an action that was carried out: the resolved key; in the described world her place when it is a known one; in Minecraft "home" when `outcome.place` is `HOME_PLACE` and "away" otherwise, the id of the world action and `outcome.ok`. Held back, failed and unclear letters pass none, so there is nothing to tell of them.
- [ ] **Step 4: Run** both files and `PYTEST tests/test_timeline.py -q` — Expected: PASS.
- [ ] **Step 5: Commit** `feat: letters written from a few honest facts`

### Task 5: The post

**Files:** Create `core/friends/offers.py` (`Offer`, `offers_from`), `core/friends/post.py`; modify `core/heartbeat/host.py` (`__init__`, `tick`, `step_once`), `core/ui/shared_init.py`, `run_heartbeat.py`; test `tests/test_friends_post.py` (new), `tests/test_heartbeat_host.py`, `tests/test_run_heartbeat.py`.

**Interfaces — Produces:**

```python
@dataclass(frozen=True)
class Offer:  id: str; friend_id: str; name: str; kind: str; exchange: int; sentence: str; category: str; waiting_days: int = 0
def offers_from(turns: Sequence[tuple[str, Turn]], now, begun_today: int, room: bool) -> list[Offer]    # (name, turn)
@dataclass(frozen=True)
class LetterResult:       # not an Outcome of a world: a letter moves nobody and touches no body
    ok: bool; summary: str; category: str; contact: Contact | None
class Post:
    def __init__(self, store: FriendStore, her_llm, friend_llm, settings: FriendSettings, *,
                 clock: Callable[[], datetime], wall: Callable[[], float] = time.time, rng: random.Random | None = None): ...
    def offers(self, mine: OwnedFriends) -> list[Offer]
    def carry_out(self, mine, offer: Offer, person, told, location: str, still_hosting: Callable[[], bool]) -> LetterResult
    def write_due(self, mine, still_hosting) -> list[str]          # names no answer came from; at most one letter per call
def post_from_env(being: BeingStore, clock, env=os.environ) -> Post | None      # None when switched off
JenbinaHost(..., post: Post | None = None);  JenbinaHost._post_if_due(self, tenure: Tenure) -> None
```

Ids are `elin-7-read` (friend, exchange, kind; the exchange about to begin for "begin"). Sentences: "Write a letter to Elin", "Read Elin's letter and answer it", "Read Elin's answer". Categories: `be_creative` for begin, `build_relationships` for the others.

- [ ] **Step 1: Write the failing tests** with scripted LLMs and a real temporary database.

```python
def test_a_stop_at_every_step(self):
    # For her letter and for theirs, raise after: the reservation, the call, each statement of the delivery, the commit.
    # Then a new owner goes on: the letter is there once, or the next attempt comes on the timetable. The same with
    # the same host going on after an exception.
def test_nothing_is_sent_once_she_is_someone_elses(self): ...  # takeover before the reservation: the LLM is not asked
def test_the_old_owner_keeps_nothing(self): ...        # the slow reply comes back after a takeover: NotOwner inside, no letter, no second call
def test_the_same_host_started_again_keeps_nothing_of_the_old_pass(self): ...
def test_both_due_at_once_are_written_one_after_the_other(self): ...   # the one due longer first; the other a minute later
def test_a_failed_letter_leaves_hers_unread(self):
    # ok False, contact None, "I wanted to write to Elin but did not find the words."; the turn is unchanged; the offer is there again
def test_no_room_is_not_an_attempt(self): ...
```

Host: `_post_if_due` runs at the end of `tick` and `step_once`, after `_look_back_if_asked`, inside the pass, at most once a minute of `clock`, also while she sleeps; the mind lock is free during the call, theirs and hers (a `chat_turn` from another thread gets in; use a blocking `FakeListChatModel` as in `test_heartbeat_host.py`, because `ScriptedLLM` does not run the callbacks that let go of the lock); an exception is logged by its type and never stops her heart; "no answer came" adds the working-memory note "No answer came from Elin this time." under the mind lock, after asking again whether the tenure is current, and saves her, as `_look_back_if_asked` does; With `post=None` nothing is called.

- [ ] **Step 2: Run** the three files — Expected: FAIL.
- [ ] **Step 3: Implement.** The host watches `post.her_llm` with `_watch`, since she writes with the mind lock held. `offers` and `write_due` call `recover` first. The prompt is built before the reservation, `still_hosting()` asked, and the call sent right after the reservation has been committed, with nothing in between that waits; after the call `still_hosting()` is asked again. A takeover in the instant after the reservation can still cost one call; it is counted already, so the limit holds.
- [ ] **Step 4: Run** the same — Expected: PASS.
- [ ] **Step 5: Commit** `feat: letters travel between beats`

### Task 6: Choosing a letter

**Files:** Modify `core/friends/offers.py`, `core/cognition/action_decision_chain.py` (`DECIDE_PROMPT`; `create_action_decision_chain(llm, settle: Callable[[dict], dict] | None = None)`), `core/cognition/enhanced_action_decision_chain.py`; test `tests/test_friends_offers.py` (new), `tests/test_action_decision_chain.py`.

**Interfaces — Produces:**

```python
def settle(decision: dict, offers: Sequence[Offer], other_actions: Sequence[str]) -> dict
def add_offers(world_response: str, offers: Sequence[Offer]) -> str       # sentences into list_of_actions, waiting letters into the descriptions
create_meta_cognitive_action_chain(..., letter_offers: Sequence[Offer] = ())
```

A settled choice of an offer has `letter` = its id, `chosen_action` = its sentence, `action_category` = its category, `destination` = `None`. An unclear one has `letter_unclear: True` and `letter: None`. Anything else has `letter: None` and is otherwise unchanged.

- [ ] **Step 1: Write the failing tests**

```python
def test_settling(self):
    cases = [  # letter, chosen_action → offer id, unclear
        ("elin-7-read", "Read Elin's answer", "elin-7-read", False),
        ("elin-7-read", "see what she says", "elin-7-read", False),
        (None, "read elin's answer.", "elin-7-read", False),
        ("elin-6-read", "Read Elin's answer", "elin-7-read", False),        # an old id counts as none
        ("elin-7-read", "Write a letter to Marek", None, True),
        ("elin-7-read", "Cook dinner", None, True),                         # another action on the list
        ("zzz", "Cook dinner", None, False), (["elin-7-read"], "Cook dinner", None, False),
        (None, "Tell Elin's story to a neighbour", None, False)]
def test_reflection_and_safety_see_what_is_carried_out(self): ...           # monitor_cognitive_process, the
    # "decide" step of the reasoning trace and the runner's safety check all have the offer's sentence and category
def test_a_letter_like_the_last_one_is_not_forbidden(self): ...             # its sentence is not among "Recent Actions Taken"
def test_without_offers_the_prompts_are_as_before(self): ...                # byte for byte
def test_a_waiting_letter_is_mentioned(self): ...                           # "A letter from Elin has been waiting for 3 days."
```

- [ ] **Step 2: Run** both files — Expected: FAIL.
- [ ] **Step 3: Implement.** Sentences are compared by letters and digits only, without case. With offers, the decide prompt gets the section "Letters I could write or read ([id] first):" and the field "letter: the id of the letter I choose to write or read, or null". An id that is not on offer counts as none: the exact sentence still chooses the current letter, since that is what she asks for in words. `settle` runs inside the chain, on the parsed answer and before `reasoning_trace` is attached.
- [ ] **Step 4: Run** both — Expected: PASS.
- [ ] **Step 5: Commit** `feat: she chooses a letter by its id`

### Task 7: A letter in a beat, and imagined company

**Files:** Modify `core/simulation_runner.py`, `core/heartbeat/host.py` (`_beat`: `context["post"]`), `core/needs/maslow_decision_chain.py` (`action_effects`, `create_maslow_action_executor`, `format_action_categories`); test `tests/test_simulation_runner.py`, `tests/test_maslow_needs.py`, `tests/test_plan_commitment.py`.

**Interfaces — Produces:** `SOCIAL_KEYS` (today's `_SOCIAL_ACTION_KEYS`, moved to `maslow_decision_chain.py`); `action_effects(nap: float, imagined_company: bool = False)`, where the social keys keep only `social_connection` and `self_esteem`; the same keyword on the executor and on `format_action_categories`.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_letter_takes_the_same_path_in_both_worlds(self):
    # With and without a provider: post.carry_out once, provider.perform never, resolve_consequences not used;
    # location and body unchanged; one "contact" event, no "action"; friendship up by the build_relationships
    # effect for "read" (70 → 100), creativity by be_creative (25 → 85) and friendship unchanged for "begin".
    # Through a whole host beat: it succeeds, the state is saved, the effect is applied once, world_outcome is None,
    # no social interaction is recorded as imagined company, and the working-memory note is the contact's sentence.
def test_a_letter_that_was_not_written_teaches_nothing(self): ...
    # no experience, goal or plan step; an action event with the outcome; world and location untouched
def test_an_unclear_choice_does_nothing_and_says_so(self): ...              # outcome "I was not clear about which I wanted to do."
def test_held_back_from_a_letter_calls_nobody(self): ...
def test_imagined_company_does_not_replace_a_friend(self): ...
    # friends on, described world, "socialize": only the two needs rise; a plan step with a social category is not
    # completed. Friends off: today's effects. A real contact: the full effect.
def test_other_actions_are_as_before_with_friends_on(self): ...
    # breakfast: its full effect, and it completes a plan step "eat"; going somewhere completes a step that only names
    # that place, also when she went there to socialise
def test_a_chat_while_she_writes_is_not_the_letters_doing(self): ...     # the cases of part 2, for her letter
```

- [ ] **Step 2: Run** the three files — Expected: FAIL.
- [ ] **Step 3: Implement.** Offers are taken once per beat, before the decision. A letter has a branch of its own beside `outcome` and `consequences`; `outcome` stays `None`, so no code for a world's outcome runs. Both kinds of contact share `credit_contact`, `Felt` and the experience of part 2; for a letter the runner adds the working-memory note that `perform` adds for a talk. A failed or unclear letter follows the path of an action she held back from, without the event's `held_back` mark. Imagined company applies when `context["post"]` is set, there is no provider, no contact, **and the resolved key is in `SOCIAL_KEYS`**; only then does the evidence have `credited_key=None` and `world_ok=False`. A letter's evidence has the offer's category as attempted and, when it was carried out, as credited, with `world_ok` its `ok`.
- [ ] **Step 4: Run** the three files and `PYTEST tests/test_evaluation.py -q` — Expected: PASS, baselines untouched.
- [ ] **Step 5: Commit** `feat: she writes and reads letters in her beats`

### Task 8: Reading the letters

**Files:** Modify `core/ui/friends.py`; test `tests/test_friends_page.py`.

- [ ] **Step 1: Write the failing test:** a letter shows its paragraphs, escaped; under each letter a closed "What the writer had in mind" lists the notes it was given (`notes_by_id`, retired ones too), with their dates, and marks those older than the last ten letters at that time; it says from which date the letters in front of the writer reached back, and when Jenbina read it. (This is how the owner can tell remembering from rereading.)
- [ ] **Step 2: Run** `PYTEST tests/test_friends_page.py -q` — Expected: FAIL.
- [ ] **Step 3: Implement** from `friend_messages.read_from` and `.notes`.
- [ ] **Step 4: Run** the same, and look at the page in the browser — Expected: PASS.
- [ ] **Step 5: Commit** `feat: show what each letter remembered`

### Task 9: Thirty-five days

**Files:** Modify `core/evaluation/replay.py` (`replay(..., friends: bool = False)`, `BeatRecord.contact`, `.letters_arrived`), `core/evaluation/scripted_llm.py`, `core/evaluation/metrics.py`, `run_eval.py` (`--friends`); test `tests/test_evaluation.py`.

- [ ] **Step 1: Write the failing tests**

```python
def test_thirty_five_days_with_friends(self):
    # replay(35 * 24, seed=0, minutes_per_beat=60, friends=True): from 04:00; a real BeingStore and a seeded Post on a temporary database,
    # both clocks simulated; one letter in ten fails; days 10–12 she takes no offers; on day 20 everything is closed
    # and opened again a day later with a new lease.
    # No beat failed, and every contact in the database belongs to a beat that finished; the metrics count the same ones.
    # Every exchange has at most one letter from each side; both friends began ≥ 8; ≤ 24 calls in any 24 hours;
    # she had answered contacts on at least 21 of the 34 days she lived; no friend is lost; the same seed gives the same life.
def test_without_friends_nothing_changed(self): ...        # the metrics of seed 0 are equal to those before this part
```

- [ ] **Step 2: Run** `PYTEST tests/test_evaluation.py -q` — Expected: FAIL.
- [ ] **Step 3: Implement.** With friends there is one event log, a `LifeEventLog` on that database that stamps simulated time, used for her autobiography and the metrics too; `SimEventLog` stays for runs without. The replay takes the lease and calls `live_day`, `offers`, `carry_out` and `write_due` as the host does; `ScriptedLLM` takes an offer in about half of the beats that have one. Letter calls are read from `friend_calls`, so failed ones and those made while she sleeps are included. New events are read by id, not by loading all of them twice a step. `--live` together with `--friends` is refused: simulated time would spend a real budget. New metrics: answered contacts per day, letters per day each way, letter calls per day; `n/a` without `--friends`. If the test takes over a minute, use 120-minute steps rather than fewer days.
- [ ] **Step 4: Run** the same and `.venv/bin/python run_eval.py --friends --beats 840 --minutes 60` — Expected: PASS; the table shows the new rows.
- [ ] **Step 5: Commit** `feat: evaluate five weeks of friendship`

### Task 10: Whole path, documents, and one paid check

**Files:** Modify `tests/test_one_place_for_words.py`; create `run_letters.py`, `core/friends/check.py`; modify `CLAUDE.md`, `README.md` (says plainly that Elin and Marek are characters), `.env.example`, `DEPLOY.md` (Railway is not tested).

- [ ] **Step 1:** Extend the whole-path test with "MARKED-LETTER", a letter from Elin that she reads, in both worlds; and check that no secret of a chat reaches any letter prompt, hers or theirs.
- [ ] **Step 2:** `run_letters.py`: a temporary database, the real client, two exchanges with each friend (one begun by each side), the letters' clock moved forward and the real one for the limit, a stop after 12 calls; it prints the letters for the owner and the number of calls. A unit test runs it with scripted LLMs and expects 10 calls.
  `run_letters.py --check` makes no call: it prints from the real database, opened read-only, the numbers of `friend_check(being, now) -> dict` for the last 14 days: days with an answered contact, letters each friend began, the most letter calls in any 24 hours, friends there are. Its test uses a database with known numbers.
- [ ] **Step 3: Run** the full suite, then `graphify update .` — Expected: all pass.
- [ ] **Step 4: Commit** `test:`, `docs:` and `chore: refresh the code graph`
- [ ] **Step 5: With the owner:** ask before spending; run `.venv/bin/python run_letters.py`; the owner reads the letters. Only then is `JENBINA_FRIENDS=1` suggested. Fourteen days later the criteria under "How we know it worked" are checked: the numbers with `run_letters.py --check`, what they remembered on the Friends page.
