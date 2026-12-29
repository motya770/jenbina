#!/usr/bin/env python3
"""A contact with a friend, said without the friend's words (core.friends)."""

import os
import sys
import unittest

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from core.friends.closeness import closeness_word
from core.friends.contact import Contact, outcome_sentence
from core.timeline import CONTACT, KINDS, make_contact


def said(**kw):
    return outcome_sentence(Contact("minecraft:Mira", "Mira", "talk", **kw))


class TestContact(unittest.TestCase):
    def test_sentences(self):
        self.assertEqual(said(delivered=True, answered=True, answers=2, feeling=1),
                         "I talked with Mira and got two answers. It felt good.")
        self.assertEqual(said(delivered=True, answered=True, answers=1), "I talked with Mira and got one answer.")
        self.assertEqual(said(delivered=True, answered=True, answers=1, feeling=-1),
                         "I talked with Mira and got one answer. It left me a little uneasy.")
        self.assertEqual(said(delivered=True, answered=True, answers=1, feeling=-2),
                         "I talked with Mira and got one answer. It hurt.")
        self.assertEqual(said(delivered=True, answered=True, answers=1, feeling=-3),
                         "I talked with Mira and got one answer. It hurt.")
        self.assertEqual(said(delivered=True, answered=False), "I spoke to Mira but got no answer.")
        self.assertEqual(said(delivered=False, answered=False, problem="not_found"),
                         "I looked for Mira but could not find them in the world.")
        self.assertEqual(said(delivered=False, answered=False, problem="no_words"),
                         "I could not find the words to say to Mira.")
        self.assertEqual(said(delivered=True, answered=True, answers=1, problem="lost_touch"),
                         "I talked with Mira and got one answer. Then I lost touch with the world.")
        self.assertEqual(said(delivered=True, answered=False, problem="lost_touch"),
                         "I spoke to Mira but got no answer. Then I lost touch with the world.")
        self.assertEqual(said(delivered=False, answered=False, problem="lost_touch"),
                         "I wanted to talk with Mira but lost touch with the world.")

    def test_closeness_in_words(self):
        self.assertEqual([closeness_word(c) for c in (35, 39.9, 40, 49.9, 50, 69.9, 70)],
                         ["new", "new", "getting to know each other", "getting to know each other",
                          "friend", "friend", "close friend"])


class TestContactEvent(unittest.TestCase):
    def test_the_event_holds_the_contact_its_place_and_the_sentence(self):
        contact = Contact("minecraft:Mira", "Mira", "talk", delivered=True, answered=True, answers=2,
                          feeling=1, message_ids=(3, 4))
        event = make_contact(contact, "Home")
        self.assertEqual(event.kind, CONTACT)
        self.assertEqual(CONTACT, "contact")
        self.assertIn(CONTACT, KINDS)
        self.assertEqual(event.title, "Jenbina talked with Mira and got two answers.")
        self.assertEqual(event.detail, {
            "friend_id": "minecraft:Mira", "name": "Mira", "tried": "talk", "delivered": True,
            "answered": True, "answers": 2, "feeling": 1, "message_ids": [3, 4], "problem": None,
            "location": "Home", "sentence": "I talked with Mira and got two answers. It felt good.",
        })

    def test_every_title_names_her_in_place_of_i(self):
        contact = Contact("minecraft:Mira", "Mira", "talk", delivered=False, answered=False, problem="no_words")
        self.assertEqual(make_contact(contact, "Home").title,
                         "Jenbina could not find the words to say to Mira.")


if __name__ == "__main__":
    unittest.main()
