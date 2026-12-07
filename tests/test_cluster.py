from datetime import datetime, timezone, timedelta
from pipeline.cluster import cluster, headlines, regional, tokens
from pipeline.models import Item, CONTINENT

NOW = datetime(2026, 12, 7, 9, tzinfo=timezone.utc)


def it(title, source, region, mins=0):
    return Item(title=title, url=f"https://{source}.x/{abs(hash(title))}", summary="", source=source,
                published=NOW - timedelta(minutes=mins), region=region, continent=CONTINENT[region])


def test_same_event_clusters_across_outlets():
    cs = cluster([
        it("Magnitude 7.1 earthquake strikes off Japan coast, tsunami warning issued", "NHK", "east-asia"),
        it("Japan earthquake: tsunami warning after 7.1 magnitude quake strikes coast", "BBC", "europe"),
        it("Strong earthquake strikes Japan, tsunami warning issued", "CBC", "north-america"),
        it("Brazil central bank raises interest rates again", "Folha", "latin-america"),
    ])
    sizes = sorted(len(c.items) for c in cs)
    assert sizes == [1, 3]


def test_unrelated_titles_do_not_cluster():
    cs = cluster([it("Election results in Germany", "DW", "europe"),
                  it("Football results in Germany weekend", "BBC", "europe")])
    assert len(cs) == 2


def test_same_outlet_counts_once():
    items = [it(f"EU leaders agree new sanctions package on Russia {n}", "BBC", "europe", n) for n in range(3)]
    c = cluster(items)[0]
    assert len(c.items) == 3 and c.sources == {"BBC"} and c.continents == {"europe"}


def test_headline_needs_three_continents():
    three = [it("UN climate summit ends with deal on fossil fuels", s, r) for s, r in
             [("BBC", "europe"), ("NHK", "east-asia"), ("CBC", "north-america")]]
    two = [it("Ceasefire talks collapse in Sudan capital Khartoum", s, r) for s, r in
           [("AJ", "mena"), ("M&G", "sub-saharan-africa")]]
    cs = cluster(three + two)
    hs = headlines(cs)
    assert len(hs) == 1 and "climate" in hs[0].title.lower()
    reg = regional(cs, hs)
    assert any("Ceasefire" in c.title for c in reg["mena"])
    assert all("climate" not in c.title.lower() for r in reg.values() for c in r)


def test_tokens_drop_stopwords():
    assert "the" not in tokens("The quake in the city")


def test_differently_worded_headlines_about_same_person_merge():
    a = [it("Gadi Eisenkot set to become Israel's next prime minister", s, r) for s, r in
         [("NPR", "north-america"), ("BBC", "europe"), ("AJ", "mena")]]
    b = [it("Eisenkot says he has formed a government to replace Netanyahu", s, r) for s, r in
         [("CNA", "sea-oceania"), ("DW", "europe")]]
    other = [it("Netanyahu trial resumes in Jerusalem court", "TOI", "mena"),
             it("Netanyahu allies protest in Tel Aviv", "AJ", "mena")]
    cs = cluster(a + b + other)
    big = max(cs, key=lambda c: len(c.items))
    assert len(big.items) == 5
    assert all("Eisenkot" not in i.title for c in cs if c is not big for i in c.items)


def test_common_words_do_not_merge_stories():
    items = [it(f"Gaza aid convoy reaches north {k}", "BBC", "europe", k) for k in range(2)] + \
            [it(f"Gaza ceasefire vote delayed {k}", "AJ", "mena", k) for k in range(2)] + \
            [it(f"Gaza hospital fuel runs out {k}", "NPR", "north-america", k) for k in range(2)]
    assert len(cluster(items)) == 3


def test_story_shown_once_across_headlines_and_regions():
    heads_src = [it("UN climate summit ends with fossil fuel deal", s, r) for s, r in
                 [("BBC", "europe"), ("NHK", "east-asia"), ("CBC", "north-america")]]
    echo = [it("Fossil fuel deal at UN climate summit criticised by activists", "DW", "europe")]
    twins = [it("Spain floods kill dozens in Valencia region", "BBC", "europe"),
             it("Dozens dead as floods hit Valencia, Spain", "France 24", "europe", 5)]
    cs = cluster(heads_src + echo + twins)
    hs = headlines(cs)
    reg = regional(cs, hs)
    titles = [c.title for c in reg["europe"]]
    assert not any("climate" in t.lower() for t in titles)
    assert sum("Valencia" in t for t in titles) == 1


def test_shared_common_word_does_not_merge_unrelated_stories():
    a = [it("Premier League says Manchester City misled inquiry", s, "europe", k) for k, s in enumerate(["BBC", "Sky", "DM"])]
    b = [it("Indian cricket league final postponed by rain", s, "south-asia", k) for k, s in enumerate(["Hindu", "Dawn"])]
    assert len(cluster(a + b)) == 2


def test_busy_names_do_not_merge():
    titles = ["Trump signs order on tariffs", "Trump meets Pope in Rome", "Trump golf trip draws protest",
              "Trump rally in Ohio", "Trump comments on Fed chair"]
    items = [it(t, f"S{k}", "north-america", k) for k, t in enumerate(titles)]
    assert len(cluster(items)) == 5


def test_name_merge_does_not_chain_unrelated_stories():
    eastern_cape = [it("Children's rights on hold as Eastern Cape schools close", s, "sub-saharan-africa", k) for k, s in enumerate(["GU", "M&G"])]
    eastern_leb = [it("Protesters block roads in Eastern Lebanon", "AJ", "mena")]
    gambia = [it("Polls close in Gambia where voters use marbles", s, r) for s, r in [("NYT", "north-america"), ("BBC", "europe"), ("AJ", "mena")]]
    cs = cluster(eastern_cape + eastern_leb + gambia)
    big = max(cs, key=lambda c: len(c.items))
    assert all("marbles" in i.title for i in big.items)


def test_same_named_person_appears_once_on_page():
    heads = [it("Gadi Eisenkot says he has formed a government", s, r) for s, r in
             [("BBC", "europe"), ("NHK", "east-asia"), ("CBC", "north-america")]]
    follow = [it("History shows Eisenkot shouldn't celebrate yet", "NYT", "north-america")]
    cs = cluster(heads + follow)
    reg = regional(cs, headlines(cs))
    assert not any("Eisenkot" in c.title for r in reg.values() for c in r)
