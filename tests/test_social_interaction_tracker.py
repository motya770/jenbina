"""Tests for the SocialInteractionTracker system."""

import time
import unittest

from core.social.social_interaction_tracker import (
    SocialInteractionTracker,
    SocialInteraction,
    infer_emotional_tone,
)
from core.person.person import Person


class TestInferEmotionalTone(unittest.TestCase):
    def test_positive_message(self):
        self.assertEqual(infer_emotional_tone("Thank you so much, that was great!"), "warm")

    def test_negative_message(self):
        self.assertEqual(infer_emotional_tone("I am angry and frustrated"), "tense")

    def test_neutral_message(self):
        self.assertEqual(infer_emotional_tone("The weather is cloudy today"), "neutral")

    def test_mixed_leans_positive(self):
        # 2 positive (happy, great) vs 1 negative (worried)
        self.assertEqual(
            infer_emotional_tone("I'm happy and great but a bit worried"), "warm"
        )


class TestSocialInteraction(unittest.TestCase):
    def test_to_dict_round_trip(self):
        interaction = SocialInteraction(
            person_name="Alice",
            interaction_type="chat",
            emotional_tone="warm",
            sentiment="I felt good about talking to Alice",
            timestamp=1000.0,
        )
        data = interaction.to_dict()
        restored = SocialInteraction.from_dict(data)
        self.assertEqual(restored.person_name, "Alice")
        self.assertEqual(restored.interaction_type, "chat")
        self.assertEqual(restored.emotional_tone, "warm")
        self.assertEqual(restored.sentiment, "I felt good about talking to Alice")
        self.assertEqual(restored.timestamp, 1000.0)

    def test_from_dict_defaults(self):
        restored = SocialInteraction.from_dict({})
        self.assertEqual(restored.person_name, "unknown")
        self.assertEqual(restored.interaction_type, "chat")
        self.assertEqual(restored.emotional_tone, "neutral")


class TestSocialInteractionTracker(unittest.TestCase):
    def setUp(self):
        self.tracker = SocialInteractionTracker()

    def test_record_chat_warm(self):
        interaction = self.tracker.record_chat("Alice", emotional_tone="warm")
        self.assertEqual(interaction.person_name, "Alice")
        self.assertEqual(interaction.interaction_type, "chat")
        self.assertEqual(interaction.emotional_tone, "warm")
        self.assertEqual(len(self.tracker.interactions), 1)

    def test_record_chat_default_neutral(self):
        interaction = self.tracker.record_chat("Alice")
        self.assertEqual(interaction.emotional_tone, "neutral")

    def test_record_chat_explicit_sentiment(self):
        interaction = self.tracker.record_chat(
            "Bob", emotional_tone="tense", sentiment="Felt uneasy"
        )
        self.assertEqual(interaction.emotional_tone, "tense")
        self.assertEqual(interaction.sentiment, "Felt uneasy")

    def test_record_chat_no_message_content_stored(self):
        """Ensure no message text leaks into the stored interaction."""
        interaction = self.tracker.record_chat("Alice", emotional_tone="warm")
        data = interaction.to_dict()
        all_values = " ".join(str(v) for v in data.values())
        # Sentiment may mention the person name, but should not contain
        # any raw user message text — only tone-derived feelings.
        self.assertNotIn("raw message", all_values)

    def test_record_social_action(self):
        interaction = self.tracker.record_social_action(
            "Talk to neighbor about the weather", emotional_tone="warm"
        )
        self.assertEqual(interaction.person_name, "a neighbor")
        self.assertEqual(interaction.interaction_type, "simulated_social")
        self.assertEqual(interaction.emotional_tone, "warm")

    def test_record_social_action_extracts_person(self):
        interaction = self.tracker.record_social_action("Chat with barista at cafe")
        self.assertEqual(interaction.person_name, "a barista")

    def test_record_social_action_fallback(self):
        interaction = self.tracker.record_social_action("Go outside and enjoy the sun")
        self.assertEqual(interaction.person_name, "someone")

    def test_people_met_count(self):
        self.tracker.record_chat("Alice", emotional_tone="warm")
        self.tracker.record_chat("Bob", emotional_tone="neutral")
        self.tracker.record_chat("Alice", emotional_tone="warm")
        self.assertEqual(self.tracker.people_met_count(), 2)

    def test_get_unique_people_today(self):
        self.tracker.record_chat("Alice")
        self.tracker.record_chat("Bob")
        self.tracker.record_chat("Charlie")
        people = self.tracker.get_unique_people_today()
        self.assertEqual(people, ["Alice", "Bob", "Charlie"])

    def test_describe_day_no_interactions(self):
        result = self.tracker.describe_day()
        self.assertEqual(result, "I didn't really talk to anyone today.")

    def test_describe_day_one_person(self):
        self.tracker.record_chat("Alice", emotional_tone="warm")
        result = self.tracker.describe_day(partner="Alice")
        self.assertEqual(result, "Today I met 1 person: you. I had a brief exchange with you — it felt warm.")
        self.assertNotIn("Alice", self.tracker.describe_day())

    def test_describe_day_names_nobody_but_the_partner(self):
        self.tracker.record_chat("Alice", emotional_tone="neutral")
        self.tracker.record_chat("Bob", emotional_tone="tense")
        self.tracker.record_chat("Charlie", emotional_tone="neutral")
        result = self.tracker.describe_day(partner="Alice")
        self.assertIn("3 people: you and 2 others", result)
        for name in ("Alice", "Bob", "Charlie", "tense"):
            self.assertNotIn(name, result)
        self.assertEqual(self.tracker.describe_day(), "Today I met 3 people.")

    def test_describe_day_long_conversation(self):
        for i in range(5):
            self.tracker.record_chat("Alice")
        result = self.tracker.describe_day(partner="Alice")
        self.assertIn("long conversation", result)

    def test_format_for_prompt_empty(self):
        result = self.tracker.format_for_prompt()
        self.assertIn("none so far", result)

    def test_format_for_prompt_with_interactions(self):
        self.tracker.record_chat("Alice", emotional_tone="warm")
        self.tracker.record_chat("Bob", emotional_tone="tense")
        self.assertEqual(self.tracker.format_for_prompt(partner="Bob"),
                         "Social interactions today: met 2 people (you and 1 other person). "
                         "With you it has felt tense.")
        self.assertEqual(self.tracker.format_for_prompt(partner="Carol"),
                         "Social interactions today: met 2 people, not counting you.")
        for partner in ("Bob", "Carol", None):
            self.assertNotIn("Alice", self.tracker.format_for_prompt(partner=partner))
        # Alice's tone is part of her conversation: never in Bob's prompt.
        self.assertNotIn("warm", self.tracker.format_for_prompt(partner="Bob"))

    def test_get_stats(self):
        self.tracker.record_chat("Alice", emotional_tone="warm")
        self.tracker.record_chat("Bob")
        stats = self.tracker.get_stats()
        self.assertEqual(stats, {"total_interactions": 2, "people_met_today": 2})
        bob = self.tracker.get_stats(partner="Bob")
        self.assertEqual(len(bob["with_you"]), 1)
        self.assertNotIn("Alice", str(bob))
        self.assertNotIn("warm", str(bob))
        full = self.tracker.get_full_stats()
        self.assertEqual(len(full["unique_people_today"]), 2)
        self.assertEqual(len(full["recent_interactions"]), 2)

    def test_automatic_feelings_name_nobody(self):
        self.assertNotIn("Alice", self.tracker.record_chat("Alice", "warm").sentiment)
        self.assertNotIn("Alice", self.tracker.record_chat("Alice", "tense").sentiment)

    def test_serialization_round_trip(self):
        self.tracker.record_chat("Alice", emotional_tone="warm")
        self.tracker.record_social_action("Talk to neighbor")
        data = self.tracker.to_dict()
        restored = SocialInteractionTracker.from_dict(data)
        self.assertEqual(len(restored.interactions), 2)
        self.assertEqual(restored.interactions[0].person_name, "Alice")
        self.assertEqual(restored.interactions[1].interaction_type, "simulated_social")

    def test_from_dict_empty(self):
        restored = SocialInteractionTracker.from_dict({})
        self.assertEqual(len(restored.interactions), 0)

    def test_from_dict_none(self):
        restored = SocialInteractionTracker.from_dict(None)
        self.assertEqual(len(restored.interactions), 0)

    def test_max_history_limit(self):
        for i in range(250):
            self.tracker.record_chat(f"Person{i}")
        self.assertLessEqual(len(self.tracker.interactions), SocialInteractionTracker.MAX_HISTORY)

    def test_get_today_interactions_filters_old(self):
        # Record an interaction with a very old timestamp
        old_interaction = SocialInteraction(
            person_name="OldFriend",
            interaction_type="chat",
            emotional_tone="neutral",
            sentiment="",
            timestamp=1000.0,  # very old
        )
        self.tracker.interactions.append(old_interaction)
        self.tracker.record_chat("NewFriend")
        # Today's interactions should only include NewFriend
        today = self.tracker.get_today_interactions()
        names = [i.person_name for i in today]
        self.assertNotIn("OldFriend", names)
        self.assertIn("NewFriend", names)

    def test_infer_then_record_pattern(self):
        """Test the intended usage: infer tone separately, pass only tone."""
        tone = infer_emotional_tone("Thank you for your help!")
        interaction = self.tracker.record_chat("Alice", emotional_tone=tone)
        self.assertEqual(interaction.emotional_tone, "warm")
        self.assertEqual(interaction.person_name, "Alice")
        # Verify no message text is stored
        self.assertNotIn("Thank you", interaction.sentiment)
        self.assertNotIn("help", interaction.sentiment)


class TestPersonSocialInteractionTracker(unittest.TestCase):
    def test_person_init_tracker(self):
        person = Person("Jenbina")
        person.init_social_interaction_tracker()
        self.assertIsNotNone(person.social_interaction_tracker)

    def test_person_describe_day_no_tracker(self):
        person = Person("Jenbina")
        result = person.describe_day()
        self.assertEqual(result, "I didn't really talk to anyone today.")

    def test_person_describe_day_with_tracker(self):
        person = Person("Jenbina")
        person.init_social_interaction_tracker()
        person.social_interaction_tracker.record_chat("Alice", emotional_tone="warm")
        self.assertIn("with you", person.describe_day(partner="Alice"))
        result = person.describe_day()
        self.assertIn("1 person", result)
        self.assertNotIn("Alice", result)

    def test_person_serialize_with_tracker(self):
        person = Person("Jenbina")
        person.init_social_interaction_tracker()
        person.social_interaction_tracker.record_chat("Alice", emotional_tone="warm")

        raw = person.serialize()
        restored = Person.deserialize(raw, llm=None)
        self.assertIsNotNone(restored.social_interaction_tracker)
        self.assertEqual(len(restored.social_interaction_tracker.interactions), 1)
        self.assertEqual(
            restored.social_interaction_tracker.interactions[0].person_name, "Alice"
        )

    def test_person_serialize_without_tracker(self):
        person = Person("Jenbina")
        raw = person.serialize()
        restored = Person.deserialize(raw, llm=None)
        self.assertIsNone(restored.social_interaction_tracker)

    def test_get_current_state_includes_tracker(self):
        person = Person("Jenbina")
        person.init_social_interaction_tracker()
        person.social_interaction_tracker.record_chat("Alice")
        state = person.get_current_state()
        self.assertIn("social_interactions", state)
        self.assertEqual(state["social_interactions"]["people_met_today"], 1)



class TestPromptWithoutNames(unittest.TestCase):
    def test_without_a_partner_nobody_is_named(self):
        from core.social.social_interaction_tracker import SocialInteractionTracker
        tracker = SocialInteractionTracker()
        tracker.record_chat("Ann", "warm")
        tracker.record_chat("Bob", "warm")
        self.assertEqual(tracker.format_for_prompt(),
                         "Social interactions today: met 2 people. Overall tone: warm.")


if __name__ == "__main__":
    unittest.main()
