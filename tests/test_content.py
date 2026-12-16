"""Tests that the Swedish and English texts in dashboard/content.py match.

A key or item missing in one language would crash the dashboard, or
show text in the wrong language, only when that language is chosen.
"""

import content
import formatting as fmt


def test_both_languages_have_the_same_keys():
    assert content.SV.keys() == content.EN.keys()


def test_lists_and_tables_have_the_same_length_in_both_languages():
    for key, swedish in content.SV.items():
        english = content.EN[key]
        if isinstance(swedish, (list, dict)):
            assert len(swedish) == len(english), key


def test_nested_dictionaries_have_the_same_keys_in_both_languages():
    for key, swedish in content.SV.items():
        if isinstance(swedish, dict):
            assert swedish.keys() == content.EN[key].keys(), key


def test_every_language_choice_has_content():
    for lang in fmt.LANGUAGES.values():
        assert lang in content.CONTENT


def test_every_rule_has_a_label_and_an_explanation_in_both_languages():
    for rule in fmt.RULES.values():
        assert set(rule["label"]) == set(fmt.LANGUAGES.values())
    for lang in fmt.LANGUAGES.values():
        assert len(fmt.RULE_EXPLANATIONS[lang]) == len(fmt.RULES)
        