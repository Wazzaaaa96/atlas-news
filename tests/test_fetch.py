from datetime import datetime, timezone
from pathlib import Path
from pipeline.fetch import parse_feed, clean
from pipeline.models import Source

NOW = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
SRC = Source(name="Ex", url="https://ex.com/rss", region="europe")
RAW = Path("tests/fixtures/sample.xml").read_bytes()


def test_html_is_stripped_and_entities_decoded():
    items = parse_feed(RAW, SRC, NOW)
    a = items[0]
    assert a.title == "Quake hits & shakes city"
    assert "<" not in a.summary and "onerror" not in a.summary
    assert a.summary.startswith("A strong earthquake struck.")
    assert a.continent == "europe" and a.region == "europe"


def test_missing_date_uses_now():
    items = parse_feed(RAW, SRC, NOW)
    assert next(i for i in items if i.title == "Undated story").published == NOW


def test_clean_drops_old_and_duplicates():
    items = clean(parse_feed(RAW, SRC, NOW), NOW, max_age_hours=48)
    titles = [i.title for i in items]
    assert "Old story" not in titles
    assert titles.count("Quake hits & shakes city") == 1


def test_garbage_returns_empty():
    assert parse_feed(b"<html>nope", SRC, NOW) == []
    assert parse_feed(b"\x00\xff\x00", SRC, NOW) == []


def test_summary_limited_to_three_sentences():
    a = parse_feed(RAW, SRC, NOW)[0]
    assert a.summary == "A strong earthquake struck. Thousands fled. Rescue is under way."


def test_double_escaped_quotes_cleaned():
    from pipeline.fetch import strip_html
    assert strip_html('said \\"incorrect targeting\\" by') == 'said "incorrect targeting" by'


def test_summary_that_repeats_title_is_trimmed():
    raw = b"""<rss><channel><item><title>Gaza storms damage tents</title><link>https://x/1</link>
    <description>Gaza storms damage tents Storms have flooded camps. Aid is short.</description></item></channel></rss>"""
    assert parse_feed(raw, SRC, NOW)[0].summary == "Storms have flooded camps. Aid is short."


def test_wire_datelines_removed_from_summary():
    from pipeline.fetch import _DATELINE
    assert _DATELINE.sub("", "BANJUL, Dec 6 (Reuters) - Gambia's leader won.") == "Gambia's leader won."
    assert _DATELINE.sub("", "Dec 6 - A preliminary assessment.") == "A preliminary assessment."
    assert _DATELINE.sub("", "Officials said - nothing") == "Officials said - nothing"


def test_junk_titles_and_double_dash_datelines():
    from pipeline.fetch import _JUNK, _DATELINE
    for t in ["12/6: Face the Nation", "Photos of the week", "Opinion: Six governors", "Comfort Systems stock price target cut"]:
        assert _JUNK.search(t), t
    assert not _JUNK.search("Japan approves record defence budget")
    assert _DATELINE.sub("", "SEOUL, Dec. 7 (Yonhap) -- The won rose.") == "The won rose."


def test_image_from_media_content_and_img_tag():
    from pipeline.fetch import _image
    assert _image({"media_content": [{"url": "https://x.com/a.jpg", "medium": "image", "width": "800"},
                                     {"url": "https://x.com/small.jpg", "width": "100"}]}) == "https://x.com/a.jpg"
    assert _image({"summary": '<p><img src="https://cdn.x.com/p.jpg"> text</p>'}) == "https://cdn.x.com/p.jpg"
    assert _image({"media_thumbnail": [{"url": "http://insecure.com/a.jpg"}]}) is None
    assert _image({"enclosures": [{"type": "image/jpeg", "href": "https://x.com/e.jpg"}]}) == "https://x.com/e.jpg"
    assert _image({}) is None


def test_small_photos_are_upgraded_or_dropped():
    from pipeline.fetch import _image, url_width
    bbc = "https://ichef.bbci.co.uk/ace/standard/240/cpsprodpb/x.jpg"
    assert _image({"media_thumbnail": [{"url": bbc, "width": "240"}]}) == "https://ichef.bbci.co.uk/ace/standard/976/cpsprodpb/x.jpg"
    assert _image({"media_content": [{"url": "https://static.srpcdigital.com/styles/414x217/public/a.jpg"}]}) is None
    assert url_width("https://s.france24.com/media/display/x/w:1024/p:16x9/a.jpg") == 1024
    assert url_width("https://cdn.dailymaverick.co.za/i/abc=/800x0/smart/a.jpg") == 800
