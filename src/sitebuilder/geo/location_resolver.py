"""Deterministic tag- and title-based geographic resolver for Travel Acorn posts."""

import re

from pydantic import BaseModel

from sitebuilder.domain import Continent, GeoLocation

_COUNTRY_CONTINENTS: dict[str, Continent] = {
    "United States": Continent.NORTH_AMERICA,
    "Cuba": Continent.NORTH_AMERICA,
    "Iceland": Continent.EUROPE,
    "Norway": Continent.EUROPE,
    "Denmark": Continent.EUROPE,
    "Ireland": Continent.EUROPE,
    "United Kingdom": Continent.EUROPE,
    "France": Continent.EUROPE,
    "Switzerland": Continent.EUROPE,
    "Germany": Continent.EUROPE,
    "Andorra": Continent.EUROPE,
    "Spain": Continent.EUROPE,
    "Greece": Continent.EUROPE,
    "Georgia": Continent.EUROPE,
    "China": Continent.ASIA,
    "Japan": Continent.ASIA,
    "Thailand": Continent.ASIA,
    "Cambodia": Continent.ASIA,
}


class PlaceEntry(BaseModel):
    """Gazetteer entry mapping aliases to canonical coordinates."""

    label: str
    country: str
    latitude: float
    longitude: float
    aliases: tuple[str, ...]
    is_city: bool = True

    def to_geo_location(self) -> GeoLocation:
        return GeoLocation(
            label=self.label,
            country=self.country,
            continent=_COUNTRY_CONTINENTS.get(self.country, Continent.OTHER),
            latitude=self.latitude,
            longitude=self.longitude,
        )


# Cities and specific destinations are evaluated before country-level fallbacks.
_GAZETTEER: tuple[PlaceEntry, ...] = (
    # Americas
    PlaceEntry(
        label="Philadelphia, USA",
        country="United States",
        latitude=39.9526,
        longitude=-75.1652,
        aliases=("philadelphia", "philly"),
    ),
    PlaceEntry(
        label="New York City, USA",
        country="United States",
        latitude=40.7128,
        longitude=-74.0060,
        aliases=("new york city", "new york", "nyc", "manhattan", "brooklyn", "jfk", "keansburg"),
    ),
    PlaceEntry(
        label="Las Vegas, USA",
        country="United States",
        latitude=36.1699,
        longitude=-115.1398,
        aliases=("las vegas", "vegas"),
    ),
    PlaceEntry(
        label="Bloomington, USA",
        country="United States",
        latitude=39.1653,
        longitude=-86.5264,
        aliases=("bloomington", "indiana"),
    ),
    PlaceEntry(
        label="Kirksville, USA",
        country="United States",
        latitude=40.1948,
        longitude=-92.5832,
        aliases=("kirksville", "k-vegas"),
    ),
    PlaceEntry(
        label="Varadero, Cuba",
        country="Cuba",
        latitude=23.1568,
        longitude=-81.2444,
        aliases=("varadero",),
    ),
    PlaceEntry(
        label="Havana, Cuba",
        country="Cuba",
        latitude=23.1136,
        longitude=-82.3666,
        aliases=("havana",),
    ),
    # Northern & Western Europe
    PlaceEntry(
        label="Akureyri, Iceland",
        country="Iceland",
        latitude=65.6885,
        longitude=-18.1262,
        aliases=("akureyri", "eyjafjörður"),
    ),
    PlaceEntry(
        label="Lake Mývatn, Iceland",
        country="Iceland",
        latitude=65.6039,
        longitude=-16.9961,
        aliases=("mývatn", "myvatn", "grjótagrá"),
    ),
    PlaceEntry(
        label="Reykjavik, Iceland",
        country="Iceland",
        latitude=64.1466,
        longitude=-21.9426,
        aliases=("reykjavik", "reykjavík"),
    ),
    PlaceEntry(
        label="Bergen, Norway",
        country="Norway",
        latitude=60.3913,
        longitude=5.3221,
        aliases=("bergen",),
    ),
    PlaceEntry(
        label="Drammen, Norway",
        country="Norway",
        latitude=59.7440,
        longitude=10.2045,
        aliases=("drammen",),
    ),
    PlaceEntry(
        label="Oslo, Norway",
        country="Norway",
        latitude=59.9139,
        longitude=10.7522,
        aliases=("oslo",),
    ),
    PlaceEntry(
        label="Copenhagen, Denmark",
        country="Denmark",
        latitude=55.6761,
        longitude=12.5683,
        aliases=("copenhagen",),
    ),
    PlaceEntry(
        label="Galway, Ireland",
        country="Ireland",
        latitude=53.2707,
        longitude=-9.0568,
        aliases=("galway", "corrib"),
    ),
    PlaceEntry(
        label="Cork, Ireland",
        country="Ireland",
        latitude=51.8985,
        longitude=-8.4756,
        aliases=("cork",),
    ),
    PlaceEntry(
        label="Kilkenny, Ireland",
        country="Ireland",
        latitude=52.6541,
        longitude=-7.2448,
        aliases=("kilkenny",),
    ),
    PlaceEntry(
        label="Dublin, Ireland",
        country="Ireland",
        latitude=53.3498,
        longitude=-6.2603,
        aliases=("dublin",),
    ),
    PlaceEntry(
        label="London, UK",
        country="United Kingdom",
        latitude=51.5072,
        longitude=-0.1276,
        aliases=("london",),
    ),
    PlaceEntry(
        label="Nantes, France",
        country="France",
        latitude=47.2184,
        longitude=-1.5536,
        aliases=("nantes",),
    ),
    PlaceEntry(
        label="Nice, France",
        country="France",
        latitude=43.7102,
        longitude=7.2620,
        aliases=("nice",),
    ),
    PlaceEntry(
        label="Strasbourg, France",
        country="France",
        latitude=48.5734,
        longitude=7.7521,
        aliases=("strasbourg",),
    ),
    PlaceEntry(
        label="Paris, France",
        country="France",
        latitude=48.8566,
        longitude=2.3522,
        aliases=("paris",),
    ),
    PlaceEntry(
        label="Geneva, Switzerland",
        country="Switzerland",
        latitude=46.2044,
        longitude=6.1432,
        aliases=("geneva",),
    ),
    PlaceEntry(
        label="Düsseldorf, Germany",
        country="Germany",
        latitude=51.2277,
        longitude=6.7735,
        aliases=("dusseldorf", "düsseldorf"),
    ),
    PlaceEntry(
        label="Braunschweig, Germany",
        country="Germany",
        latitude=52.2689,
        longitude=10.5268,
        aliases=("braunschweig", "goslar", "bergen-belsen"),
    ),
    PlaceEntry(
        label="Frankfurt, Germany",
        country="Germany",
        latitude=50.1109,
        longitude=8.6821,
        aliases=("frankfurt", "hannover", "kassel"),
    ),
    # Southern & Eastern Europe / Caucasus
    PlaceEntry(
        label="Andorra la Vella, Andorra",
        country="Andorra",
        latitude=42.5063,
        longitude=1.5218,
        aliases=("andorra",),
    ),
    PlaceEntry(
        label="Barcelona, Spain",
        country="Spain",
        latitude=41.3874,
        longitude=2.1686,
        aliases=("barcelona",),
    ),
    PlaceEntry(
        label="Valencia, Spain",
        country="Spain",
        latitude=39.4699,
        longitude=-0.3763,
        aliases=("valencia",),
    ),
    PlaceEntry(
        label="Alicante & Elche, Spain",
        country="Spain",
        latitude=38.2699,
        longitude=-0.7126,
        aliases=("elche", "alicante"),
    ),
    PlaceEntry(
        label="Madrid, Spain",
        country="Spain",
        latitude=40.4168,
        longitude=-3.7038,
        aliases=("madrid",),
    ),
    PlaceEntry(
        label="Tbilisi, Georgia",
        country="Georgia",
        latitude=41.7151,
        longitude=44.8271,
        aliases=("tbilisi", "lgtbilisi"),
    ),
    # Asia
    PlaceEntry(
        label="Nanchang, China",
        country="China",
        latitude=28.6820,
        longitude=115.8579,
        aliases=("nanchang", "jiangxi"),
    ),
    PlaceEntry(
        label="Shanghai, China",
        country="China",
        latitude=31.2304,
        longitude=121.4737,
        aliases=("shanghai",),
    ),
    PlaceEntry(
        label="Kuramai, Japan",
        country="Japan",
        latitude=39.7020,
        longitude=141.1545,
        aliases=("kuramai", "iwate", "arumai"),
    ),
    PlaceEntry(
        label="Morioka, Japan",
        country="Japan",
        latitude=39.7020,
        longitude=141.1545,
        aliases=("morioka",),
    ),
    PlaceEntry(
        label="Osaka, Japan",
        country="Japan",
        latitude=34.6937,
        longitude=135.5023,
        aliases=("osaka", "nagoya"),
    ),
    PlaceEntry(
        label="Tokyo, Japan",
        country="Japan",
        latitude=35.6762,
        longitude=139.6503,
        aliases=("tokyo", "akihabara", "roppongi", "chiba", "funabashi", "yokohama"),
    ),
    PlaceEntry(
        label="Pai, Thailand",
        country="Thailand",
        latitude=19.3582,
        longitude=98.4405,
        aliases=("pai",),
    ),
    PlaceEntry(
        label="Chiang Rai, Thailand",
        country="Thailand",
        latitude=19.9105,
        longitude=99.8406,
        aliases=("chiang rai",),
    ),
    PlaceEntry(
        label="Chiang Mai, Thailand",
        country="Thailand",
        latitude=18.7883,
        longitude=98.9853,
        aliases=("chiang mai", "doi suthep", "wat palad"),
    ),
    PlaceEntry(
        label="Loei, Thailand",
        country="Thailand",
        latitude=17.2704,
        longitude=101.1492,
        aliases=("dan sai", "loei"),
    ),
    PlaceEntry(
        label="Ayutthaya, Thailand",
        country="Thailand",
        latitude=14.3692,
        longitude=100.5877,
        aliases=("ayutthaya",),
    ),
    PlaceEntry(
        label="Bangkok, Thailand",
        country="Thailand",
        latitude=13.7563,
        longitude=100.5018,
        aliases=("bangkok", "silom", "khao san"),
    ),
    PlaceEntry(
        label="Koh Rong, Cambodia",
        country="Cambodia",
        latitude=10.7136,
        longitude=103.2683,
        aliases=("koh rong", "koh rong samloen", "sihanoukville", "khao rung"),
    ),
    PlaceEntry(
        label="Siem Reap, Cambodia",
        country="Cambodia",
        latitude=13.3633,
        longitude=103.8564,
        aliases=("siem reap",),
    ),
    PlaceEntry(
        label="Phnom Penh, Cambodia",
        country="Cambodia",
        latitude=11.5564,
        longitude=104.9282,
        aliases=("phnom penh",),
    ),
    # Country-level fallbacks
    PlaceEntry(
        label="Iceland",
        country="Iceland",
        latitude=64.9631,
        longitude=-19.0208,
        aliases=("iceland", "ísland"),
        is_city=False,
    ),
    PlaceEntry(
        label="Norway",
        country="Norway",
        latitude=60.4720,
        longitude=8.4689,
        aliases=("norway",),
        is_city=False,
    ),
    PlaceEntry(
        label="Denmark",
        country="Denmark",
        latitude=56.2639,
        longitude=9.5018,
        aliases=("denmark", "danish"),
        is_city=False,
    ),
    PlaceEntry(
        label="Ireland",
        country="Ireland",
        latitude=53.4129,
        longitude=-8.2439,
        aliases=("ireland",),
        is_city=False,
    ),
    PlaceEntry(
        label="France",
        country="France",
        latitude=46.6034,
        longitude=1.8883,
        aliases=("france",),
        is_city=False,
    ),
    PlaceEntry(
        label="Spain",
        country="Spain",
        latitude=40.4637,
        longitude=-3.7492,
        aliases=("spain",),
        is_city=False,
    ),
    PlaceEntry(
        label="Greece",
        country="Greece",
        latitude=37.9838,
        longitude=23.7275,
        aliases=("greece", "greek", "ελληνικά"),
        is_city=False,
    ),
    PlaceEntry(
        label="Germany",
        country="Germany",
        latitude=51.1657,
        longitude=10.4515,
        aliases=("germany",),
        is_city=False,
    ),
    PlaceEntry(
        label="Switzerland",
        country="Switzerland",
        latitude=46.8182,
        longitude=8.2275,
        aliases=("switzerland",),
        is_city=False,
    ),
    PlaceEntry(
        label="Cuba",
        country="Cuba",
        latitude=21.5218,
        longitude=-77.7812,
        aliases=("cuba",),
        is_city=False,
    ),
    PlaceEntry(
        label="China",
        country="China",
        latitude=35.8617,
        longitude=104.1954,
        aliases=("china",),
        is_city=False,
    ),
    PlaceEntry(
        label="Japan",
        country="Japan",
        latitude=36.2048,
        longitude=138.2529,
        aliases=("japan",),
        is_city=False,
    ),
    PlaceEntry(
        label="Thailand",
        country="Thailand",
        latitude=15.8700,
        longitude=100.9925,
        aliases=("thailand",),
        is_city=False,
    ),
    PlaceEntry(
        label="Cambodia",
        country="Cambodia",
        latitude=12.5657,
        longitude=104.9910,
        aliases=("cambodia",),
        is_city=False,
    ),
    PlaceEntry(
        label="United States",
        country="United States",
        latitude=39.8283,
        longitude=-98.5795,
        aliases=("usa", "united states"),
        is_city=False,
    ),
)


class LocationResolver:
    """Resolves a post's geographic location from tags, title, and slug."""

    def __init__(self, gazetteer: tuple[PlaceEntry, ...] = _GAZETTEER) -> None:
        self._gazetteer = gazetteer

    def resolve(self, tags: list[str], title: str, slug: str) -> GeoLocation | None:
        """Return the most specific GeoLocation matching tags first, then title/slug."""
        lower_tags = {tag.strip().lower() for tag in tags if tag.strip()}
        for place in self._gazetteer:
            if any(alias in lower_tags for alias in place.aliases):
                return place.to_geo_location()

        haystack = f"{title} {slug.replace('-', ' ')}".lower()
        for place in self._gazetteer:
            for alias in place.aliases:
                if re.search(rf"\b{re.escape(alias)}\b", haystack):
                    return place.to_geo_location()
        return None
