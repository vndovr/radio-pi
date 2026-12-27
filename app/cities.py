"""Other names of cities, for the station search.

The directory stores cities under their local names, and often only in the station name.
Keys are lower case, with "ё" written as "е".
"""

CITY_NAMES: dict[str, tuple[str, ...]] = {
    "warsaw": ("Warszawa",), "варшава": ("Warszawa",),
    "краков": ("Kraków",), "гданьск": ("Gdańsk",),
    "вроцлав": ("Wrocław",), "познань": ("Poznań",), "лодзь": ("Łódź",),
    "moscow": ("Moskva", "Москва"), "москва": ("Moskva",),
    "saint petersburg": ("Sankt-Peterburg", "Петербург"),
    "st petersburg": ("Sankt-Peterburg", "Петербург"),
    "санкт-петербург": ("Sankt-Peterburg", "Петербург"),
    "петербург": ("Sankt-Peterburg",),
    "kyiv": ("Київ", "Киев"), "kiev": ("Kyiv", "Київ"), "киев": ("Kyiv", "Київ"),
    "минск": ("Minsk",), "вильнюс": ("Vilnius",), "рига": ("Riga",),
    "таллин": ("Tallinn",), "тбилиси": ("Tbilisi",),
    "берлин": ("Berlin",), "гамбург": ("Hamburg",),
    "munich": ("München",), "мюнхен": ("München",),
    "cologne": ("Köln",), "кельн": ("Köln",),
    "vienna": ("Wien",), "вена": ("Wien",),
    "prague": ("Praha",), "прага": ("Praha",),
    "будапешт": ("Budapest",), "bucharest": ("București",), "бухарест": ("București",),
    "rome": ("Roma",), "рим": ("Roma",), "milan": ("Milano",), "милан": ("Milano",),
    "лондон": ("London",), "париж": ("Paris",),
    "мадрид": ("Madrid",), "барселона": ("Barcelona",),
    "lisbon": ("Lisboa",), "лиссабон": ("Lisboa",),
    "стамбул": ("Istanbul",), "нью-йорк": ("New York",),
    "warschau": ("Warszawa",), "varsovie": ("Warszawa",), "varsovia": ("Warszawa",),
    "varsavia": ("Warszawa",), "varşova": ("Warszawa",), "krakau": ("Kraków",), "danzig": ("Gdańsk",),
    "київ": ("Kyiv", "Киев"), "kijów": ("Kyiv", "Київ"), "kiew": ("Kyiv", "Київ"),
    "moskau": ("Moskva", "Москва"), "moscou": ("Moskva", "Москва"), "moskwa": ("Moskva", "Москва"),
    "mailand": ("Milano",), "milán": ("Milano",), "mediolan": ("Milano",), "rom": ("Roma",), "rzym": ("Roma",),
    "londres": ("London",), "londra": ("London",), "londyn": ("London",),
    "monachium": ("München",), "münih": ("München",), "colonia": ("Köln",),
    "wiedeń": ("Wien",), "vienne": ("Wien",), "viyana": ("Wien",), "відень": ("Wien",),
    "prag": ("Praha",), "praga": ("Praha",), "lissabon": ("Lisboa",), "lisbonne": ("Lisboa",), "lizbona": ("Lisboa",),
    "paryż": ("Paris",), "parigi": ("Paris",), "stambuł": ("Istanbul",), "i̇stanbul": ("Istanbul",),
}


def names_for(query: str) -> tuple[str, ...]:
    """Return the local names of a city that was typed in another language."""
    return CITY_NAMES.get(" ".join(query.lower().replace("ё", "е").split()), ())
