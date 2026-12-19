"""Labelled action sentences for measuring how her chosen actions are credited.

In the described (Palo Alto) world her decision is free text. Two heuristics
turn it into consequences: which need-satisfying action key is credited and
where she ends up. Each case below is a sentence in the style the decision
chain writes, labelled the way a careful human would label it:

* ``key``: the executor action key (``create_maslow_action_executor``) that
  should be credited, or ``None`` when no need should be.
* ``destination``: the location-system place the sentence puts her in, named
  or unmistakably implied ("at home", "the living room"), or ``None`` when it
  names no place or says she does not go there.

When a sentence holds two activities the label is the primary one. ``note``
says why a case is hard; empty for the easy ones.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

HOME = "Jenbina's House"
COUPA = "Coupa Cafe"
ZARE = "Zare at Fly Trap"
MALL = "Stanford Shopping Center"
STANFORD = "Stanford University"
BAYLANDS = "Baylands Nature Preserve"
UNIVERSITY_AVE = "University Avenue"
MUSEUM = "Computer History Museum"
SANTANA = "Santana Row"
HALF_MOON = "Half Moon Bay"
FILOLI = "Filoli Gardens"


# The closed set of keys ``create_maslow_action_executor`` gives an effect to.
ACTION_KEYS: tuple[str, ...] = (
    "eat", "drink", "sleep", "rest", "find_shelter", "maintain_health",
    "find_safety", "establish_routine", "create_order", "seek_protection",
    "socialize", "make_friends", "seek_love", "join_community", "build_relationships",
    "work_on_goals", "build_confidence", "seek_recognition", "develop_skills",
    "learn_new_things", "be_creative", "find_purpose", "explore_meaning", "philosophical_exploration",
)


@dataclass(frozen=True)
class LabelledAction:
    """One chosen action with the key and destination a careful human gives it."""
    text: str
    key: Optional[str]
    destination: Optional[str] = None
    note: str = ""

    @property
    def decision(self) -> dict:
        """The case as the decision dict the beat sees, for resolvers that read one."""
        return {"chosen_action": self.text}


A = LabelledAction

ACTION_CASES: tuple[LabelledAction, ...] = (
    # -- Known mistakes of the keyword matcher ---------------------------------
    A("Read a book at home", "learn_new_things", HOME, "known: 'home' credits shelter"),
    A("Visit the Computer History Museum", "learn_new_things", MUSEUM, "known: 'visit' credits socialize"),
    A("Call it a night", "sleep", None, "known: idiom, 'call' credits socialize"),
    A("Write in my journal at the kitchen table", "be_creative", HOME, "known: 'kitchen' credits eat"),
    A("Walk to Coupa Cafe and work on my goals", "work_on_goals", COUPA,
      "known: 'walk' credits health"),

    # -- eat ---------------------------------------------------------------
    A("Make a bowl of oatmeal with berries for breakfast", "eat"),
    A("Head to Zare at Fly Trap for a proper dinner", "eat", ZARE),
    A("Grab a sandwich from a deli on University Avenue", "eat", UNIVERSITY_AVE, "no food keyword"),
    A("Cook a pot of lentil soup and eat it slowly", "eat"),
    A("Have breakfast at Coupa Cafe", "eat", COUPA),
    A("Grab lunch at Stanford Shopping Center", "eat", MALL),
    A("Head downtown to grab a bite at a ramen place", "eat", UNIVERSITY_AVE, "no food keyword"),

    # -- drink -------------------------------------------------------------
    A("Pour a tall glass of water and drink it", "drink"),
    A("Order an oat milk latte at Coupa Cafe and sip it by the window", "drink", COUPA,
      "'order' credits create_order"),
    A("Make a cup of chamomile tea before bed", "drink", None, "'bed' also present"),
    A("Drink a cold lemonade on the porch", "drink", HOME),

    # -- sleep -------------------------------------------------------------
    A("Go to bed early and get a full night's sleep", "sleep"),
    A("Take a short nap on the couch", "sleep"),
    A("Turn off the lights and drift off to sleep", "sleep"),
    A("Go to bed", "sleep"),
    A("Take a nap in the hammock in the garden", "sleep", None, "'garden' also present"),
    A("Go home and get some sleep", "sleep", HOME, "'home' also present"),

    # -- rest --------------------------------------------------------------
    A("Sit on a bench at Baylands Nature Preserve and catch my breath", "rest", BAYLANDS),
    A("Curl up on the sofa and unwind for a bit", "rest", None, "no rest keyword"),
    A("Relax in the sun on the beach at Half Moon Bay", "rest", HALF_MOON),
    A("Lie down and rest my eyes for a few minutes", "rest"),

    # -- find_shelter ------------------------------------------------------
    A("Duck into a doorway to get out of the rain", "find_shelter", None, "no shelter keyword"),
    A("Head home before the storm rolls in", "find_shelter", HOME),
    A("Get inside and warm up, it's freezing out", "find_shelter"),

    # -- maintain_health ---------------------------------------------------
    A("Go for a run along the Baylands trails", "maintain_health", BAYLANDS, "no health keyword"),
    A("Do a 20-minute yoga stretch in the living room", "maintain_health", HOME),
    A("Take a brisk walk around the Stanford campus", "maintain_health", STANFORD),
    A("Take the dog for a stroll through downtown", "maintain_health", UNIVERSITY_AVE),
    A("Get some fresh air in the courtyard", "maintain_health"),

    # -- find_safety -------------------------------------------------------
    A("Double-check that the front door is locked", "find_safety", None, "'check' also present"),
    A("Stay in a well-lit area on University Avenue where I feel safe", "find_safety", UNIVERSITY_AVE),
    A("Leave the empty parking lot and go somewhere with more people around", "find_safety", None,
      "no safety keyword"),
    A("Go back home and lock the doors", "find_safety", HOME, "'home' precedes 'lock'"),
    A("Lock up and turn on the porch light", "find_safety", HOME),

    # -- establish_routine -------------------------------------------------
    A("Plan out tomorrow's schedule before bed", "establish_routine", None, "'bed' precedes 'plan'"),
    A("Set up a morning routine: stretch, shower, coffee", "establish_routine", None,
      "'coffee' precedes 'routine'"),
    A("Write out a weekly routine and stick it on the fridge", "establish_routine"),

    # -- create_order ------------------------------------------------------
    A("Tidy up the living room and do the dishes", "create_order", HOME),
    A("Organize my desk and sort the mail", "create_order"),
    A("Clean out the kitchen cupboards", "create_order", HOME, "'kitchen' credits eat"),

    # -- seek_protection ---------------------------------------------------
    A("Buy a sturdy umbrella and a rain jacket at Stanford Shopping Center", "seek_protection", MALL,
      "no protection keyword"),
    A("Put on sunscreen and a hat before heading to Half Moon Bay", "seek_protection", HALF_MOON,
      "no protection keyword"),
    A("Ask the neighbor to keep an eye on the house while I'm away", "seek_protection", None,
      "'house' and 'neighbor' also present; she does not go home"),

    # -- socialize ---------------------------------------------------------
    A("Chat with the barista at Coupa Cafe", "socialize", COUPA),
    A("Call my sister and catch up", "socialize"),
    A("Strike up a conversation with someone at the dog park", "socialize"),
    A("Visit Grandma and bring her some soup", "socialize"),
    A("Meet friends for dinner on University Avenue", "socialize", UNIVERSITY_AVE,
      "'dinner' precedes the social intent"),

    # -- make_friends ------------------------------------------------------
    A("Invite the woman from yoga class to grab coffee sometime", "make_friends", None,
      "'coffee' credits drink"),
    A("Join a hiking meetup to meet new friends at Baylands Nature Preserve", "make_friends", BAYLANDS),
    A("Exchange numbers with the friendly couple next door", "make_friends", None,
      "'friendly' is not an inflection the matcher knows"),
    A("Make friends with the new neighbor", "make_friends", None, "'neighbor' precedes 'friend'"),

    # -- seek_love ---------------------------------------------------------
    A("Go on a date at Zare at Fly Trap", "seek_love", ZARE, "no love keyword"),
    A("Write a love letter to Sam", "seek_love"),
    A("Set up a dating profile and message someone who seems kind", "seek_love", None,
      "no love keyword"),
    A("Tell Matt I love him", "seek_love"),

    # -- join_community ----------------------------------------------------
    A("Volunteer at the community garden on Saturday", "join_community", None,
      "'garden' precedes 'community'"),
    A("Browse the farmers market on California Avenue", "join_community"),
    A("Go to the neighborhood potluck at the park", "join_community", None, "no community keyword"),
    A("Join the book club meeting at the library", "join_community", None, "'book' credits learning"),
    A("Stop by the community center to sign up for the choir", "join_community"),

    # -- build_relationships -----------------------------------------------
    A("Have a long heart-to-heart with Matt about our relationship", "build_relationships"),
    A("Spend the evening with my partner, really listening to how his week went",
      "build_relationships", None, "no relationship keyword"),
    A("Plan a surprise for my best friend's birthday", "build_relationships", None,
      "'plan' credits routine"),

    # -- work_on_goals -----------------------------------------------------
    A("Work on my project proposal at the library", "work_on_goals"),
    A("Skip lunch and push through the grant application", "work_on_goals", None,
      "negation: 'skip lunch' credits eat"),
    A("Finish the tasks on my to-do list", "work_on_goals"),

    # -- build_confidence --------------------------------------------------
    A("Give myself a pep talk and wear the outfit that makes me feel bold", "build_confidence", None,
      "'talk' credits socialize"),
    A("Sign up for an open-mic night to face my fear of speaking", "build_confidence", None,
      "no confidence keyword"),
    A("Build up my confidence with a few power poses", "build_confidence"),

    # -- seek_recognition --------------------------------------------------
    A("Share my latest painting online and see what people think", "seek_recognition", None,
      "'painting' credits be_creative"),
    A("Ask my manager for feedback on the work I shipped", "seek_recognition", None,
      "'work' credits work_on_goals"),
    A("Submit my photos to the Palo Alto art show for recognition", "seek_recognition"),

    # -- develop_skills ----------------------------------------------------
    A("Practice guitar scales for half an hour", "develop_skills"),
    A("Take a pottery class on Santana Row", "develop_skills", SANTANA, "no skill keyword"),
    A("Study Spanish vocabulary with flashcards", "develop_skills"),
    A("Practice the piano piece until I can play it without mistakes", "develop_skills"),
    A("Bike to Stanford University for my study group", "develop_skills", STANFORD),

    # -- learn_new_things --------------------------------------------------
    A("Attend a free lecture on black holes at Stanford University", "learn_new_things", STANFORD,
      "no learning keyword"),
    A("Explore the exhibits at the Computer History Museum", "learn_new_things", MUSEUM),
    A("Read up on the history of Palo Alto", "learn_new_things"),
    A("Learn to bake sourdough from a video tutorial", "learn_new_things"),

    # -- be_creative -------------------------------------------------------
    A("Sketch the roses at Filoli Gardens", "be_creative", FILOLI,
      "place name: 'Gardens' credits health"),
    A("Paint a watercolor of the Half Moon Bay coastline", "be_creative", None,
      "the place is a subject, not where she goes"),
    A("Write a short poem about the fog", "be_creative"),
    A("Draw a comic about my day", "be_creative"),

    # -- find_purpose ------------------------------------------------------
    A("Volunteer at the food bank to feel useful", "find_purpose", None, "'food' credits eat"),
    A("Spend some time figuring out my purpose", "find_purpose"),
    A("Go to a quiet service at the chapel and pray", "find_purpose"),

    # -- explore_meaning ---------------------------------------------------
    A("Meditate quietly in the garden", "explore_meaning", None, "'garden' precedes 'meditat'"),
    A("Reflect on how the week went", "explore_meaning"),
    A("Sit with my thoughts and wonder what really matters to me", "explore_meaning", None,
      "'sit' credits rest"),

    # -- philosophical_exploration -----------------------------------------
    A("Read some Marcus Aurelius and think about stoicism", "philosophical_exploration", None,
      "'read' credits learning"),
    A("Ponder big philosophical questions about free will", "philosophical_exploration"),
    A("Wander the Stanford campus mulling over the nature of consciousness",
      "philosophical_exploration", STANFORD, "no philosophy keyword"),

    # -- No need credited --------------------------------------------------
    A("Scroll aimlessly through my phone", None),
    A("Tour the construction site on University Avenue", None, UNIVERSITY_AVE),
    A("Stare out the window at the passing cars", None),
    A("Wait for the light to change at the crosswalk downtown", None, UNIVERSITY_AVE),
    A("Decide against going downtown tonight and stay where I am", None, None,
      "negation: 'downtown' is where she does not go"),
)
