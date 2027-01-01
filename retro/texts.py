"""Everything the video writes on screen, per language."""
TEXTS = {
    "pt": {
        "title": "meu {year} no mapa", "title_range": "meu caminho no mapa",
        "panel": "{year} em movimento", "panel_range": "Em movimento", "date": "{day} de {month} de {year}", "span": "{0} a {1}",
        "modes": {"plane": "Avião", "car": "Carro", "ship": "Navio", "train": "Trem", "bus": "Ônibus", "bike": "Bicicleta", "motorcycle": "Moto", "walk": "A pé"},
        "months": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(),
        "day": "{day} de {month}", "first": "1º", "whole": "o ano todo", "whole_range": "o caminho todo", "thousands": ".", "decimal": ",",
        "flights": ("voo", "voos"), "countries": ("país", "países"), "cities": ("cidade", "cidades"),
        "laps": ("volta na Terra", "voltas na Terra"), "days": ("dia", "dias"),
        "credits": "Dados: Google Maps  ·  Mapa: Natural Earth  ·  Distâncias aproximadas",
        "seas": ["OCEANO ATLÂNTICO", "ATLÂNTICO SUL", "OCEANO PACÍFICO", "PACÍFICO SUL", "OCEANO ÍNDICO", "MAR DO CARIBE", "MAR MEDITERRÂNEO"],
    },
    "en": {
        "title": "my {year} on the map", "title_range": "my route on the map",
        "panel": "{year} in motion", "panel_range": "In motion", "date": "{month} {day}, {year}", "span": "{0} to {1}",
        "modes": {"plane": "Plane", "car": "Car", "ship": "Ship", "train": "Train", "bus": "Bus", "bike": "Bike", "motorcycle": "Motorbike", "walk": "On foot"},
        "months": "January February March April May June July August September October November December".split(),
        "day": "{month} {day}", "first": "1", "whole": "the whole year", "whole_range": "the whole route", "thousands": ",", "decimal": ".",
        "flights": ("flight", "flights"), "countries": ("country", "countries"), "cities": ("city", "cities"),
        "laps": ("lap of the Earth", "laps of the Earth"), "days": ("day", "days"),
        "credits": "Data: Google Maps  ·  Map: Natural Earth  ·  Approximate distances",
        "seas": ["ATLANTIC OCEAN", "SOUTH ATLANTIC", "PACIFIC OCEAN", "SOUTH PACIFIC", "INDIAN OCEAN", "CARIBBEAN SEA", "MEDITERRANEAN SEA"],
    },
    "es": {
        "title": "mi {year} en el mapa", "title_range": "mi ruta en el mapa",
        "panel": "{year} en movimiento", "panel_range": "En movimiento", "date": "{day} de {month} de {year}", "span": "{0} a {1}",
        "modes": {"plane": "Avión", "car": "Auto", "ship": "Barco", "train": "Tren", "bus": "Autobús", "bike": "Bicicleta", "motorcycle": "Moto", "walk": "A pie"},
        "months": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
        "day": "{day} de {month}", "first": "1", "whole": "todo el año", "whole_range": "todo el recorrido", "thousands": ".", "decimal": ",",
        "flights": ("vuelo", "vuelos"), "countries": ("país", "países"), "cities": ("ciudad", "ciudades"),
        "laps": ("vuelta a la Tierra", "vueltas a la Tierra"), "days": ("día", "días"),
        "credits": "Datos: Google Maps  ·  Mapa: Natural Earth  ·  Distancias aproximadas",
        "seas": ["OCÉANO ATLÁNTICO", "ATLÁNTICO SUR", "OCÉANO PACÍFICO", "PACÍFICO SUR", "OCÉANO ÍNDICO", "MAR CARIBE", "MAR MEDITERRÁNEO"],
    },
}
# position and smallest view width (km) at which each sea name makes sense
SEAS = [(28, -42, 4200), (-26, -14, 4200), (18, -150, 5000), (-28, -128, 5000), (-18, 78, 4200), (15, -74.5, 1500), (34.5, 19, 1700)]


def number(value, lang):
    return f"{int(round(value)):,}".replace(",", TEXTS[lang]["thousands"])


def plural(key, value, lang):
    one = value == 1 if lang == "en" else value < 2  # "1,7 volta" in Portuguese, "1.7 laps" in English
    return TEXTS[lang][key][0 if one else 1]
