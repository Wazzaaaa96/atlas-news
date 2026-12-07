from pipeline.geo import place_of


def test_story_goes_where_it_happens_not_where_outlet_is():
    assert place_of("US Senate leader Chuck Schumer to retire", "", "sea-oceania") == "north-america"
    assert place_of("Houthis strike skyscraper in centre of Saudi capital", "", "sea-oceania") == "mena"
    assert place_of("Nigeria's Tinubu calls for order", "", "sea-oceania") == "sub-saharan-africa"


def test_fallback_when_no_place_named():
    assert place_of("Local council approves new budget", "", "europe") == "europe"


def test_title_beats_summary():
    assert place_of("Japan approves record defence budget", "Analysts in Washington and Washington said", "europe") == "east-asia"


def test_word_boundaries():
    assert place_of("Indiana floods", "", "europe") == "europe"
    assert place_of("Niger junta", "", None) == "sub-saharan-africa"
    assert place_of("USB standard update", "", "europe") == "europe"
