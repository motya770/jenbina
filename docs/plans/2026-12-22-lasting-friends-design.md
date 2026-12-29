# Lasting friends

Status: revision 4, approved by the owner on 2026-12-29. The implementation plans
are the four files `2026-12-29-lasting-friends-1` to `-4` in this directory.
Codex reviewed the plans the same day; they were corrected, and three details
here made more exact (unknown letter ids, letters too long for a prompt, the
pause after a stop).

Revision 1 was approved, then reviewed by Codex (GPT-6.3-Astra). Revision 2
answered that review and was reviewed again; both verdicts were "needs
rethinking". Most of what remained came from running Letta while forbidding
everything Letta does by itself. The owner then decided: **"Use our own
code"**. Codex reviewed revision 3 too and called it "ready after the listed
changes"; those changes are made here. "What changed after the reviews" at the
end maps the findings.

Builds on `2026-11-18-minecraft-inhabitants-design.md` (Mira and Tobin) and
`2026-11-15-heartbeat-design.md`.

Choices marked *(my call)* were made by the author, not by the owner.

## Intent

Jenbina hardly talks with anyone. The owner first asked for a framework that
launches other agents to talk with her, then explained that her environment
gives her little communication. Asked what should change in her once she has
more conversations, the owner answered: **"Lasting friendships"**.

Here that means: the same few friends over months; both sides remember what
was said; either side can reach out first; it grows slowly.

## What the owner decided

- The purpose is lasting friendships, not a high number of messages.
- Letters, not live talks, for the two new friends.
- The two new friends run in our own code. They are no longer third-party
  agents; Mira and Tobin still are.

## What was found

From the saved life and logs in the main checkout, 2026-12-22.

1. **One answered conversation in two weeks.** From 2026-11-19 to 2026-12-02:
   one talk, with Mira, on 2026-11-19 at 02:41.
2. **Her company left on the first day.** Mira and Tobin lost their connection
   about every 16 minutes that night, rejoined each time, and left for good at
   11:35. The server ran on without them until 2026-12-02.
3. **Probable cause (a hypothesis).** Each restart of an agent makes LLM calls.
   The log shows 73 request lines in nine hours. The launcher stops them for
   good above 60 calls "an hour", measured with `time.monotonic`, which on
   macOS stands still while the machine sleeps. The drops look like the Mac
   sleeping; its power log no longer reaches back that far.
4. **Her memory of a friend is thin**: six lines, and scores moved by marker
   words that never fade.
5. **An inhabitant's memory is thin and fragile**: up to 15 messages and 500
   characters. When the LLM call that sums it up fails, Mindcraft stores "My
   brain disconnected, try again." as the whole memory. This has not happened
   so far; both memories are still empty.
6. **What an inhabitant says travels through her whole mind**: from the
   action's outcome and the world description into working memory, the saved
   last action and history, every chat prompt, chat metadata and her
   reflection. It exposes nothing people told her, but it lets outside words
   steer her and appear in chats.
7. **An error counts as company.** She is credited for a talk when Mindcraft
   answers "My brain disconnected, try again."
8. **In the described world nobody is there**, yet "socialize" raises
   friendship.

## Goals

1. Mira and Tobin are in her Minecraft world whenever she is, also after the
   machine slept.
2. She remembers each friend: facts, shared moments, things to ask.
3. Two new friends with a lasting memory of their own. They write first, she
   can write to them, in either world.
4. Closeness grows over weeks and fades a little with silence.
5. The owner can read every exchange, also old ones.

## Non-goals

- Bodies in Minecraft, or live talks, for the new friends.
- Friends talking with each other or with the people who use the app.
- Connecting outside agents. All letters a friend writes come from one
  function (`write_as_friend`), so an outside agent could stand behind it
  later; nothing more is prepared.
- Changing how she relates to people who use the app.

## Anti-goals

- Anything a person told her in the app reaching a friend.
- A friend's words steering her decisions or appearing in a chat.
- Spending beyond the daily limit on letters.
- Losing a friend, or mixing two up.
- Friendship credited when nobody answered.

## Approaches

Put to the owner at first: deepening Mira and Tobin only (smallest, but they
never write first); friends on Letta; an open door for any agent over A2A
(nobody controls who comes or whether they return). The owner chose Letta.

After two reviews the choice was put again:

- **Letta.** Its tools, updates, extensions and background memory agents would
  all have to be switched off and proven off, inside a sandbox, with a relay
  for the key and copies of folders for crash safety, resting on undocumented
  behaviour. What it is good at would go unused, since our code would write the
  friends' memory anyway.
- **Our own code.** *Chosen.* A letter is one LLM call that returns text. The
  friend has no tools at all, its memory is rows in her database, and a letter
  is delivered in one transaction.

Within our own code, a separate thread or process for the friends was
considered and dropped: letters are written on her heart thread, between
beats, so nothing ever competes for a friendship.

## The shape of it

```
 heart thread, one thing at a time
 ┌──────────────────────────┐     ┌──────────────────────────┐
 │ beat                     │     │ between beats            │
 │  offers: "Read Elin's    │     │  is a friend's letter    │
 │  letter and answer it"   │     │  due? then write one     │
 │  her voice, for Elin only│     │  as Elin, one LLM call   │
 └──────┬───────────▲───────┘     └────────────┬─────────────┘
        │ words     │ facts: who, answered?    │ words
        ▼           │                          ▼
 ┌────────────────────────────────────────────────────────────┐
 │ friend tables in her database: letters, talks, notes of    │
 │ both sides, closeness, whose turn it is, calls made today  │
 └────────────────────────────────────────────────────────────┘
```

Four parts, each its own pull request, each useful alone, in this order:

1. Company that stays (Mira and Tobin)
2. A friend's words stay in one place
3. Her memory of a friend
4. Elin and Marek

## Part 1: company that stays

In `core/environment/minecraft/launcher.py`. Mindcraft's code stays unedited.

- **They come back.** The limit of 60 LLM calls an hour stays, counted in real
  time, and a limit of 400 a day joins it *(my call)*. Over a limit they are
  stopped, and started again when there is room. Nothing stops them for good
  any more. The count is kept in a small file in `minecraft/logs/`, so
  restarting her mind does not reset it. If their log cannot be read they are
  stopped until it can.
- **This is a soft limit.** It counts the calls that write text, from the log,
  up to a minute after they were made. The small embedding calls at each start
  and during talks do not appear there and are not counted. A relay with a
  hard limit was dropped: starting the two makes more than 100 embedding
  calls, and a refused call at the wrong moment wipes an inhabitant's memory.
- **Starts are spaced.** The pause between two starts is 10 minutes and doubles
  up to an hour, until they have stayed for an hour. It counts from the last
  start, also when her mind was restarted in between. *(My call.)*
- Mindcraft that the launcher did not start is used as today, but not limited;
  that is logged as a warning.
- **All of them stop.** Stopping ends the whole process group and waits until
  none of it is left, not only the main process. Only then may the next step
  touch their files.
- **Before each start**, for each `bots/<Name>/memory.json`: a saved standing
  goal is cleared (`self_prompt`, `self_prompting_state`), so a runaway goal
  does not resume. Memory and messages stay. If the memory is Mindcraft's
  error line, the last good one is put back. Files are written whole or not at
  all. An inhabitant whose file cannot be read is left out until it is
  repaired, and that is reported; the other one still starts.
- **The last good memory** is kept in a separate file, renewed every minute
  while they run, never from an empty memory or an error line. The last few
  lines before a stop can still be lost; only Mindcraft could prevent that.
- `!clearChat` and `!restart` join the blocked commands.
- **Missing company is noticed.** When she looks at the world and an
  inhabitant who should be there is not, by name, it is logged; after 24 hours
  as a warning, once a day.

When Mindcraft restarts one of its agents by itself, its goal does resume. It
can then go on, within the two limits.

A test simulates the night of 2026-11-19. It shows that the old rule would
have stopped them if the hypothesis is right, and that the new one brings them
back; it does not prove the cause. After the change the Mac is put to sleep
once with the world running, and both must be seen in the world after it wakes.

## Part 2: a friend's words stay in one place

**What a friend says or writes is kept in the friend tables and nowhere else.
The rest of her mind gets facts.**

### The friend tables

`core/friends/store.py`, in the same database as her state (`users.db`), so
one file is still the whole backup. A friend has its own id in its own table
(`minecraft:Mira`, `elin`); it is not a person key, so it can never collide
with an account.

Every write is one transaction that first checks, inside it, that this process
still owns her (`being_lease`). The tables hold friends and their scores,
messages, notes, whose turn it is, and the calls made. They are the only place
for a friend's scores: `PersonModel` is no longer used for inhabitants.

### What the rest of her gets

A talk or a letter ends in a `Contact`: friend id, what was tried, whether it
was delivered, whether it was answered, how it felt (a number), and message
ids. No text. The action's outcome is a fixed sentence made from it, such as
"I talked with Mira; she answered twice. It felt good." That sentence goes to
working memory, history, chats, reflection, emotion analysis, learning, plans
and her autobiography.

Lines she overhears in Minecraft become facts too: "Mira said something to
you." The words are taken out of every answer the bridge gives as it arrives,
before anything else reads it. They are kept and shown to her voice when she
next talks with that speaker. *(This changes today's behaviour: what is said in
the game no longer influences what she decides, only that someone spoke.)*

### What counts as an answer

What is left after cleaning, if it is not empty, not a placeholder for
something unreadable, not only a command, and not one of the fixed lines the
pinned Mindcraft says by itself (error, greeting, leaving, goal and "Shutting
up." lines, kept as a list and tested against the pinned commit). Speech in
Minecraft cannot be tied to a question with certainty; that remains.

### Credit

- Friendship is credited only for an answered contact.
- What a contact earned is measured directly around the crediting: her needs
  are read right before and right after it, with no wait in between. The
  prediction, learning, goals and plans use these two readings, so a chat with
  a person before or after is never counted as the friend's doing.
- An unanswered talk therefore earns nothing and counts as a failure. A letter
  that was not written because a call failed is treated like an action she
  held back from: nothing to learn, no goal or plan moves.
- **Imagined company.** With `JENBINA_FRIENDS=1`, a social action in the
  described world that is not a contact raises only `social_connection` and
  `self_esteem`, and completes no plan step about friendship, love or
  belonging. Otherwise she would never need a real friend. With the setting
  off, today's behaviour and the evaluation baselines stay. The setting comes
  with part 4. *(My call.)*

### Moving over, once

At the first start, before any chat is answered, in one transaction together
with a mark that it is done:

1. Inhabitants' scores, last lines and dates are copied into the friend
   tables and removed from her saved state. A model whose key belongs to an
   account of the app is left alone.
2. What is short-lived and may quote speech is cleared: working-memory notes,
   carried overheard lines, her current thoughts, the last responses, the last
   reflection, and the history of the last 12 beats. Beat counters and times
   stay. For a few beats she does not know what she just did.

**The rule holds from then on, not for the past.** *(My call.)* Older text she
wrote herself (experiences, lessons, day summaries) and data stored with old
chats stay. They may paraphrase what Mira or Tobin said; cleaning them would
cost her real memories to remove the traces of one answered talk.

### Who owns her

Three small gaps matter more once friends are involved:

- **One pass at a time.** A pass is a beat with everything that follows it, or
  a waiting or sleeping pass with its letters. `tick()` and `step_once()` share
  one lock for it, separate from the mind lock, so chats stay free. Whoever
  finds it taken does nothing, letters included.
- **A new owner id for each takeover.** A pass uses the id and the stop signal
  it began with to the end. A host whose old pass is still running does not
  start again until it has ended.
- `run_heartbeat.py --once` renews the lease while it runs, like the
  continuous host.

A request already sent when another process takes over still costs money; its
result is thrown away.

### Reading it

A new page, "Friends", shows each friend's whole exchange, page by page, and
in words how close they are. Every account sees it, as with the timeline
today. A timeline event about a contact carries message ids and shows the
words when opened. All of it is escaped as text. The event is written in the
same transaction as the contact, so neither exists without the other, and the
beat does not record the action a second time.

## Part 3: her memory of a friend

### Notes

Each note belongs to one friend and has a kind, one sentence of at most 200
characters, a date, and when it was last used.

| Kind | Example | At most | When full |
|---|---|---|---|
| `fact` | "Her sister moved to Lyon." | 40 | the one unused for longest is retired |
| `shared` | "We laughed about the burrow." | 40 | the same |
| `ask` | "Ask how the exam went." | 10 | the oldest is retired; each expires after 60 days |

A new note that says nearly the same as a live one of its kind replaces it.
Retired notes stay in the table, unused. Notes that `check_injection` flags
are dropped.

After an answered talk in Minecraft, one LLM call reads the talk and the notes
that were recalled for it. It returns up to four new notes, which of the notes
shown are answered or no longer true, and how the contact felt: 1 good, 0
neutral, −1 to −3 hurtful. If the call fails, the contact stands with feeling
0 and no notes; it is not repeated. For letters this comes with the letter
itself (part 4), without another call.

### Use

Her voice, for that friend only, gets up to 4 `ask`, 5 `fact` and 3 `shared`
notes, chosen by recency and word overlap without an LLM; the last 10
messages; how close they are, in words; and how long ago they last had
contact. All of it is given as quoted data, never as instructions. The rule on
the Minecraft voice in `CLAUDE.md` is updated to say exactly this.

### Closeness

Scores start at closeness 35 and trust 50; inhabitants keep theirs.

- Each answered contact adds its feeling to both. In one day a score rises by
  at most 1 and falls by at most 3 per friend.
- After 7 days she lived without an answered contact, closeness falls by 1 for
  each further day she lived. Days when her mind was off do not count.
- Silence never takes it below `35 + (highest − 35) / 2`, and never raises it.
  Someone who reached 70 stays at 52 or more, still a friend.
- In words: new (below 40), getting to know each other (40 to 49), friend (50
  to 69), close friend (70 and up).

With good contact every other day, someone becomes a friend after about a
month and a close friend after about ten weeks.

## Part 4: Elin and Marek

### Who they are

Two *(my call)*, each a character file in `core/friends/characters/`:

- **Elin**, 34, repairs old instruments in a harbour town. Warm, teasing,
  asks good questions, forgets birthdays.
- **Marek**, 58, a night-train conductor who writes down what he sees from the
  window. Dry, patient, loyal, slow to open up.

They live far away and know her only by letters. Each has a life of their own
that moves on between letters. `README.md` says plainly that they are
characters.

### Whose turn it is

An exchange is one letter and one answer. Each friendship is in exactly one of
four states:

| State | What can happen next |
|---|---|
| **quiet** | She may begin a letter. The friend begins one when its time has come. |
| **she wrote** | The friend answers 1 to 4 hours later → *answer waits* |
| **answer waits** | She reads it: **answered contact** → *quiet* |
| **their letter waits** | She reads it and answers: **answered contact** → *quiet* |

- A friend begins a letter 1 to 3 days after it last began one *(my call)*. If
  that time comes in the middle of an exchange, it writes as soon as things
  are quiet, before she can begin another. So however much she writes, they
  still write first sometimes.
- She may begin 4 letters a day.
- A letter waits until she reads it, however long. The scene she is shown says
  so: "A letter from Elin has been waiting for 3 days."
- The first letters come soon after the friends are turned on: Elin's within a
  day, Marek's after one to three. *(My call.)*
- While a friend's own letter is due, she is not offered to begin one to that
  friend.
- Times are drawn once and stored. While the host is off nothing is written;
  the state allows at most one letter per friend when it returns. They may
  write while she sleeps; she finds the letter in the morning.
- Exchanges are numbered. Every change names the exchange and the state it
  expects. If it finds another, it does nothing.

The rules are pure functions (`core/friends/turns.py`), used by the host and
by the evaluation.

### She writes

In each beat, in both worlds, each friend adds at most one action to the ones
she weighs up: "Write a letter to Elin", "Read Elin's letter and answer it" or
"Read Elin's answer".

Each offer has a short id that stands for friend, action and exchange, shown
next to it as goals and lessons are. The decide step returns it in a new field,
`letter`, or null. Names in a sentence decide nothing:

- The id of an offer chooses that offer.
- Without an id, a sentence that is exactly an offer's, apart from case and
  punctuation, chooses it. An id that is not on offer counts as none.
- If id and sentence name two different actions on the list, nothing is
  written, and she knows that her choice was unclear.
- Everything else is an ordinary action.

This is settled as the last step of deciding, before her reflection and the
safety check. From then on the action is the offer's own fixed sentence and
category, without a destination, and that is what everything else sees. Both
worlds carry letters out in the same place in the beat, not through
Minecraft's own actions or the described world's reading of a sentence.

Her voice then makes one call, which returns the letter (none when she only
reads an answer), notes, and how their letter felt. In one transaction the
letters, notes, scores, new state and timeline event are saved. After that her
needs are credited:

- An answered contact earns `build_relationships`.
- Beginning a letter earns `be_creative`, as writing does today, and nothing
  for friendship. *(My call.)*

If the call fails or returns no letter where one is due, nothing has changed:
the letter is still unread, and she knows that she did not find the words. If
her process dies between the transaction and saving her state, she loses what
that beat gave her, never a letter.

### They write

At the end of each pass of her heart, with the mind lock free, the host looks
at most once a minute for a friend whose letter is due and writes one
(`JenbinaHost._post_if_due`, next to `_look_back_if_asked`).
`run_heartbeat.py --once` does it too.

1. In a transaction: still the owner, the exchange and state are as expected,
   there is room in today's limit. An attempt is recorded, and with it the
   call is counted.
2. One LLM call, with no transaction open.
3. In a transaction: still the owner, same exchange, state and attempt. The
   letter, notes, new state and the timeline event "A letter from Elin
   arrived" are saved. Room in the limit is not asked again.

An attempt that failed, or that a crash left open, is followed by the next one
after 1, 4 and 24 hours. After the fourth, an exchange she began ends without
an answer and she learns that none came; a letter the friend wanted to begin
is given a new time. Waiting for room in the limit is not an attempt.

Her own calls are recorded and counted the same way, but have no timetable: the
offer is simply there again in a later beat. A beat can start a minute later
because of a letter; chats are never held up.

### What a friend reads and remembers

One function, `write_as_friend`, builds the prompt:

- **System message:** the character file and the fixed rules. Never anything
  a model wrote.
- **User message, as quoted data:** the date, the last 10 letters, and the
  friend's own notes: the three kinds of part 3 about her, plus `life`, what
  happens in its own life (at most 40, the last 5 shown), so that its life is
  consistent.

It returns the letter and up to four notes, under the same limits as hers.
When a friend begins a letter it is asked what has happened in its life since
the last one. Her answer to a friend's letter is read by the friend when it
next writes; the last 10 letters are always in front of it, unless they are too
long for the prompt; then the oldest are left out.

A friend's notes and her notes are separate. Neither side sees the other's.

### Letters

At most 1,200 characters, cut at the end of a sentence. Paragraphs stay,
control characters go. A letter that tries to give orders can change nothing
but the correspondence: it is quoted to the voice for that one friend, and
nothing in either prompt can call a tool.

### What she may tell

Besides what her Minecraft voice may read today (her name, needs, dominant
emotions), her voice for Elin and Marek gets up to three things from her last
days, put into fixed sentences from a closed list: the place, the kind of
action (its category, in the words of `ACTION_MEANINGS`), and in Minecraft the
label of the world action and whether it worked, talks excepted. The action
event stores the category for this. Never her own sentence for the action, or
thoughts, goals, plans, reflections or day summaries: those may echo a chat.
Names of places and blocks come from our own lists, not from text in the world.

### The limit

Every letter call, hers or a friend's, counts against
`JENBINA_FRIENDS_CALLS_PER_DAY`, over the last 24 hours, and is counted before
it is made. The number of calls is the hard limit. Each has at most 24,000
characters in and 3,000 tokens out, reasoning included, with no automatic
retry and no second call to repair a bad answer. With all 24 used that is
roughly 216,000 tokens a day, an estimate. A normal day needs at most 16
calls. When the limit is reached nothing is offered and nothing is written
until there is room.

### Settings

| Variable | Default | Meaning |
|---|---|---|
| `JENBINA_FRIENDS` | `0` | `1` turns Elin and Marek on. Off again: they fall silent, nothing is deleted |
| `JENBINA_FRIENDS_CALLS_PER_DAY` | `24` | letter calls in 24 hours |
| `JENBINA_FRIENDS_MODEL` | her fast model | the model Elin and Marek write with |

It needs nothing beyond what she runs on today, so it should work on
Railway too; that is not tested here.

## How we know it worked

After 14 days of her living with it:

- On at least 10 of them she had an answered contact.
- Elin and Marek each began at least three letters.
- In each of the two friendships, **both** she and the friend correctly brought
  up something more than a week old and no longer among the last 10 letters.
  Checked on the Friends page; if there are too few letters for that by then,
  as soon as there are enough.
- No friend lost, no daily limit exceeded.

## Testing

Unit tests need no LLM and no network.

- **Launcher**: the simulated night; the hour and day limits, also across a
  restart; spaced starts; a goal cleared and the memory kept; the error line
  replaced by the last good memory, which an empty one never overwrites; a
  damaged file keeps out only its owner; no file touched while a process of
  the group is alive.
- **One place for words**: a marked sentence said in a talk, overheard, and in
  a letter, followed by a real beat, a restart and a chat. It appears in none
  of: chat prompt, chat metadata, working memory, saved state, world
  description, reflection, episode, another friend's prompt. Each kind of
  answer from the bridge is tested by itself. A state saved before the move is
  cleared as described, and a stop in the middle of the move changes nothing.
- **Privacy**: secrets planted in a chat, working memory, an account's person
  model, goals, thoughts and the wording of an action appear in no voice
  prompt and no letter.
- **Contact**: every kind of non-answer; a chat raising needs during a letter
  or a talk, or while she takes in how it felt, moves no lesson, goal or plan
  because of the friend.
- **Notes and closeness**: limits, retiring, ids that were not shown, failed
  calls; 60 answered contacts in a row; the closeness rules above; a bad talk
  is not repaired by silence.
- **Turns**: every state with every event; a friend still begins letters when
  she writes as often as she can; one letter at most after a long absence.
- **Delivery**: a stop at every step, then a restart: each letter arrives once
  or not yet, and the attempts go on counting. Two processes, and one host
  stopped and started again, the first pass with a slow reply: only the
  current owner's result is kept, and the first sends nothing more.
- **Choosing**: an old or unknown id; an id with another action's sentence; a
  friend's name in an ordinary action; the reflection and the safety check see
  what is carried out.
- **Limit**: with a limit of one, that one letter arrives; unchanged by a
  restart or by a clock set back.
- **Evaluation**: 35 simulated days with scripted friends, using the same code
  as the host for attempts, delivery and reading, on a temporary database,
  including silence and downtime. `run_eval.py` reports answered
  contacts and letters per day. With friends off the baselines are unchanged.
- **Live, once**: two exchanges with each friend, about ten paid calls. The
  clock for letters is moved forward; the limit goes by the real one. The
  owner reads them before the feature is turned on.

## Left to the builder

- The wording of prompts and the full characters.
- Column names, and how "nearly the same" is measured for notes.
- The look of contact events and the Friends page, in the existing theme.

## Documents to update

`CLAUDE.md` (structure, settings, voice, privacy, overheard speech, and that
the launcher may write Mindcraft's saved memory but never its code),
`README.md`, `minecraft/README.md` (limits, clearing goals), `.env.example`,
`DEPLOY.md`.

## What changed after the reviews

| Finding | Answer |
|---|---|
| Words reach app chats and later decisions; old quotes stay in saved state | Part 2: facts instead of words; one-time move |
| Letta: isolation, version, tools, system-level memory, folder copies, two backups, a trial too small | Gone with Letta. Model-written text is only ever quoted data; one database |
| Relay used up at start; refused calls wipe a memory | No relay; soft limit; last good memory kept while they run |
| Hard spending limit | Letters: bounded calls, counted first. Inhabitants: soft, and said so |
| Restart resumes a runaway goal | Cleared once no old process is left; `!restart` blocked |
| Second process during a letter; `--once` without renewal; an old pass under a new lease | Part 2, "Who owns her", and the checks before and after each call |
| Beat and post office claim the same friendship | One pass at a time, four states, numbered exchanges |
| Crash between reading, crediting and saving | One transaction, event included; at worst that beat's gains are lost |
| The last allowed call could never deliver; retries undefined | Recorded attempts; the limit is asked only once |
| The move left old quotes behind | Short-lived state cleared whole; the past is an accepted exception |
| Errors count as answers | "What counts as an answer" |
| Reading alone counted as friendship | A contact needs a letter from each side |
| A friend's name in a sentence could send a letter | Offers have ids; names decide nothing |
| Credit from a chat at the same time | Measured directly around the crediting |
| Friends might never write first | Their time is kept, and they go first when things are quiet |
| Key collisions | Friends have their own ids, not person keys |
| Closeness below a stranger; notes fill up; letters expire | New floor; limits per kind; letters wait |
| Replay cannot prove the cause; criteria cannot be checked | Called a simulation; Friends page; evaluation through the host's code |

Accepted *(my calls)*: a live talk with Mira or Tobin still runs inside a beat,
so a second process that takes over in that minute could overlap with it, as
today; and the emotion analysis after a contact can still see needs that a chat
raised in that moment, as for every action today, which touches her mood only.
