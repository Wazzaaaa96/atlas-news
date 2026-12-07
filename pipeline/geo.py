"""Work out which region a story is ABOUT (not which region the outlet is in).

A Singapore paper's world feed reports on Washington; that story belongs under North America.
"""
from __future__ import annotations
import re

PLACES = {
    "north-america": """United States|America|American|Americans|Washington|White House|Congress|
        Trump|New York|California|Texas|Florida|Chicago|Los Angeles|Canada|Canadian|Ottawa|Toronto|Vancouver|
        Quebec|Alberta|Ontario|Greenland|Alaska|Hawaii|Fort Hood|Wall Street|Fed|Federal Reserve|Pentagon""",
    "latin-america": """Mexico|Mexican|Brazil|Brazilian|Argentina|Argentine|Argentinian|Chile|Chilean|Colombia|
        Colombian|Peru|Peruvian|Venezuela|Venezuelan|Ecuador|Bolivia|Paraguay|Uruguay|Cuba|Cuban|Haiti|Haitian|
        Guatemala|Honduras|El Salvador|Nicaragua|Costa Rica|Panama|Dominican Republic|Puerto Rico|Jamaica|
        Caribbean|Latin America|Lula|Milei|Bogota|Caracas|Buenos Aires|Sao Paulo|São Paulo|Rio de Janeiro|Lima|Santiago""",
    "europe": """Europe|European|EU|Brussels|NATO|Germany|German|Berlin|France|French|Paris|Macron|Britain|British|UK|
        London|England|Scotland|Wales|Ireland|Irish|Dublin|Italy|Italian|Rome|Spain|Spanish|Madrid|Portugal|Lisbon|
        Netherlands|Dutch|Amsterdam|Belgium|Switzerland|Swiss|Austria|Vienna|Poland|Polish|Warsaw|Czech|Prague|
        Hungary|Hungarian|Budapest|Romania|Bulgaria|Greece|Greek|Athens|Serbia|Croatia|Bosnia|Kosovo|Albania|
        Sweden|Swedish|Norway|Norwegian|Denmark|Danish|Finland|Finnish|Iceland|Estonia|Latvia|Lithuania|
        Ukraine|Ukrainian|Kyiv|Kiev|Zelensky|Zelenskyy|Russia|Russian|Moscow|Kremlin|Putin|Belarus|Moldova|
        Tbilisi|Armenia|Azerbaijan|Kazakhstan|Uzbekistan|Vatican|Pope""",
    "mena": """Middle East|Israel|Israeli|Israelis|Gaza|West Bank|Palestinian|Palestinians|Hamas|Hezbollah|Netanyahu|
        Jerusalem|Tel Aviv|Knesset|Lebanon|Lebanese|Beirut|Syria|Syrian|Damascus|Jordan|Jordanian|Iraq|Iraqi|
        Baghdad|Iran|Iranian|Tehran|Saudi|Riyadh|Yemen|Yemeni|Houthi|Houthis|Oman|UAE|Emirates|Emirati|Dubai|
        Abu Dhabi|Qatar|Qatari|Doha|Bahrain|Kuwait|Turkey|Turkish|Ankara|Istanbul|Erdogan|Egypt|Egyptian|Cairo|
        Libya|Libyan|Tunisia|Algeria|Algerian|Morocco|Moroccan|Sudan|Sudanese|Khartoum|Strait of Hormuz|Hormuz|Red Sea""",
    "sub-saharan-africa": """Africa|African|Nigeria|Nigerian|Lagos|Abuja|Kenya|Kenyan|Nairobi|Ethiopia|Ethiopian|
        South Africa|Johannesburg|Cape Town|Ghana|Ghanaian|Uganda|Tanzania|Rwanda|Congo|Congolese|DRC|Kinshasa|
        Somalia|Somali|Mali|Niger|Burkina Faso|Senegal|Cameroon|Zimbabwe|Zambia|Mozambique|Angola|Namibia|
        Botswana|Malawi|Madagascar|Gambia|Sierra Leone|Liberia|Ivory Coast|Côte d'Ivoire|Chad|South Sudan|
        Eritrea|Burundi|Sahel|Tinubu|Ramaphosa""",
    "south-asia": """India|Indian|New Delhi|Delhi|Mumbai|Modi|Pakistan|Pakistani|Islamabad|Karachi|Lahore|
        Afghanistan|Afghan|Kabul|Taliban|Bangladesh|Bangladeshi|Dhaka|Nepal|Kathmandu|Sri Lanka|Sri Lankan|
        Colombo|Bhutan|Maldives|Kashmir|Balochistan|Karnataka|Kerala|Tamil Nadu|Bihar|Punjab|Bengal|
        Gujarat|Maharashtra|Bengaluru|Bangalore|Chennai|Hyderabad|Kolkata|Sindh|Khyber|Rawalpindi|Reko Diq""",
    "east-asia": """China|Chinese|Beijing|Shanghai|Hong Kong|Xi Jinping|Xi|Taiwan|Taiwanese|Taipei|Japan|Japanese|
        Tokyo|Osaka|South Korea|North Korea|Korean|Koreans|S. Korean|Seoul|Busan|Pyongyang|Kim Jong Un|Mongolia|KBO|HK|
        Shenzhen|Guangzhou|Lee Jae-myung""",
    "sea-oceania": """Malaysia|Malaysian|Kuala Lumpur|Anwar|Singapore|Singaporean|Indonesia|Indonesian|Jakarta|
        Thailand|Thai|Bangkok|Vietnam|Vietnamese|Hanoi|Philippines|Philippine|Filipino|Manila|Myanmar|Burma|
        Cambodia|Cambodian|Laos|Brunei|Timor|ASEAN|Australia|Australian|Australians|Sydney|Melbourne|Canberra|
        New Zealand|NZ|Auckland|Wellington|Papua New Guinea|Fiji|Pacific Islands|Sabah|Sarawak|Johor|MH370|Marcos|Duterte|Mindanao|Cebu|Davao|Penang|Bali|Queensland|Victoria""",
}

_ACRONYMS = {"UK", "EU", "UAE", "DRC", "NZ", "US", "U.S.", "NATO", "ASEAN", "Fed", "HK", "KBO"}
# Generic US words appear in stories from everywhere, so they count for less.
_WEAK = re.compile(r"(?<![\w.])(US|U\.S\.|Fed|America|American|Americans|Washington|Trump)(?![\w])", re.I)


def _compile(words: list[str]) -> tuple[re.Pattern, re.Pattern | None]:
    plain = [w for w in words if w not in _ACRONYMS]
    acro = [w for w in words if w in _ACRONYMS]
    p = re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, sorted(plain, key=len, reverse=True))) + r")(?![\w-])", re.I)
    a = re.compile(r"(?<![\w.])(" + "|".join(map(re.escape, acro)) + r")(?![\w])") if acro else None
    return p, a


_PATTERNS = {r: _compile([w.strip() for w in s.split("|") if w.strip()]) for r, s in PLACES.items()}
_PATTERNS["north-america"] = (_PATTERNS["north-america"][0], re.compile(r"(?<![\w.])(US|U\.S\.|Fed)(?![\w])"))


def _hits(text: str, region: str) -> list[int]:
    p, a = _PATTERNS[region]
    pos = [m.start() for m in p.finditer(text)]
    if a:
        pos += [m.start() for m in a.finditer(text)]
    return pos


def place_of(title: str, summary: str, fallback: str | None) -> str | None:
    """Region the story is about. Title mentions count 3x (generic US words 1x); the outlet's
    home region gets a small bonus when it is mentioned at all; ties go to the earliest title mention."""
    best, best_key = fallback, (0, 0)
    for r in PLACES:
        t, s = _hits(title, r), _hits(summary, r)
        if not t and not s:
            continue
        weak_t = len(_WEAK.findall(title)) if r == "north-america" else 0
        weak_s = len(_WEAK.findall(summary)) if r == "north-america" else 0
        score = 3 * (len(t) - weak_t) + weak_t + (len(s) - weak_s) + 0.5 * weak_s
        if r == fallback:
            score += 2
        key = (score, -(min(t) if t else 10_000))
        if key > best_key:
            best, best_key = r, key
    return best
