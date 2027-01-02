"""
Content for the command createdemodata. The materials and categories come from the same
files as importmaterial, everything in here is added to that. All people are made up.
"""

# First name, last name and group. The email address is <first name>@example.com.
LEADERS = [
    ("Sanne", "de Bruijn", "Groep 1-2N"),
    ("Joris", "van Gils", "Groep 1-2H"),
    ("Fleur", "Hendriks", "Groep 3-4"),
    ("Daan", "Verhoeven", "Groep 3-4"),
    ("Lotte", "Willemsen", "Groep 5-6"),
    ("Bram", "Kuijpers", "Groep 7-8"),
    ("Noor", "Jansen", "WS groep 3-4"),
    ("Thijs", "van Dongen", "WS groep 5-6-7-8"),
    ("Eva", "Smits", "COS"),
    ("Ruben", "Peeters", "Feestzaal"),
    ("Iris", "Vermeulen", "Leidingactiviteit"),
    ("Stijn", "Maas", "Kinderactiviteit"),
]

# Name: (parent, start of the names of the materials that are moved to the category)
SUBCATEGORIES = {
    "Ballen": ("Sport en spel", ("bal ", "strandbal", "sponsbal", "skippybal")),
    "Sjoelbakken": ("Sport en spel", ("sjoelbak",)),
    "Luchtkussens": (
        "Sport en spel",
        ("springkussen", "stormbaan", "kussenmepspel", "ballenbak lucht"),
    ),
    "Dranken": (
        "Food",
        ("chocomel", "diksap", "ranja", "melk", "krat fris", "appelsap", "wijn"),
    ),
    "Verf": ("Verbruiksmateriaal", ("verf",)),
    "Hout": ("Verbruiksmateriaal", ("hout ",)),
}

# Food that GM takes care of, which puts it in the list "GM Food". Other food stays in
# the common list.
GM_FOOD = [
    *("appels", "Ei", "melk ltr", "ranja", "marshmellows", "Krat fris", "Drank"),
    *("Ijsjes", "Schepijs", "ijskar"),
]

# Name: (description, rate in euros)
RATE_CLASSES = {
    "Klein materiaal": ("Per stuk, per weekend", "2.50"),
    "Spel": ("Per spel, per weekend", "7.50"),
    "Groot spel": ("Per spel, per dag, inclusief uitleg", "25.00"),
    "Luchtkussen": ("Per dag, inclusief blower, exclusief borg", "125.00"),
    "Licht en geluid": ("Per set, per dag", "40.00"),
}

# Category: (location, highest stock, rate class). Without a stock it is unknown.
CATEGORY_DEFAULTS = {
    "Sport en spel": ("Gang 2 (Sport en Spel)", 30, "Spel"),
    "Ballen": ("Gang 2 (Sport en Spel)", 60, "Klein materiaal"),
    "Sjoelbakken": ("Gang 2 (Sport en Spel)", 6, "Spel"),
    "Luchtkussens": ("Gang 3 (Buitenartikelen)", 2, "Luchtkussen"),
    "Licht en geluid": ("Geluidshok", 4, "Licht en geluid"),
    "Scouting": ("Gang 3 (Buitenartikelen)", 80, None),
    "Rekwisieten toneel": ("Kledingzolder", 5, None),
    "Gebruikersmateriaal": ("Gang 1 (Decorattributen)", 40, None),
    "Diversen": ("Gang 3 (Buitenartikelen)", 12, None),
}

# Materials that are worth looking at. {image} is replaced by an embedded image.
MATERIALS = {
    "springkussen": {
        "description": (
            "<p>Groot springkussen in de vorm van een <strong>kasteel</strong>, "
            "geschikt voor maximaal <strong>12 kinderen</strong> tegelijk.</p>"
            "<ul><li>Afmetingen: 5 x 4 x 3,5 meter</li><li>Vraagt één stopcontact "
            "(230 V) binnen 25 meter</li><li>Altijd vastzetten met de haringen</li>"
            "</ul><p><em>Niet gebruiken bij regen of harde wind.</em></p>"
        ),
        "aliases": ["luchtkussen", "springkasteel"],
        "images": 3,
        "stock": (2, 1, ""),
        "attachment": "Handleiding opzetten en afbreken",
    },
    "stormbaan": {
        "description": (
            "<p>Opblaasbare stormbaan van 15 meter, bestaat uit twee delen.</p>"
            "<table border='1'><thead><tr><th>Onderdeel</th><th>Aantal</th></tr>"
            "</thead><tbody><tr><td>Blower</td><td>2</td></tr><tr><td>Haring</td>"
            "<td>14</td></tr><tr><td>Grondzeil</td><td>1</td></tr></tbody></table>"
        ),
        "aliases": ["Kelly", "Rambler"],
        "images": 2,
        "stock": (1, 1, ""),
        "attachment": "Veiligheidsinstructie",
    },
    "geluidsset": {
        "description": (
            "<p>Complete set voor in een zaal tot 150 personen:</p><ol><li>Twee "
            "speakers met statief</li><li>Mengpaneel met 6 kanalen</li><li>Twee "
            "microfoons met kabel</li></ol><p>Uitleg nodig? Vraag het aan de "
            "<a href='mailto:materiaal@example.com'>materiaalboeren</a>.</p>"
        ),
        "aliases": ["PA-set", "muziekinstallatie"],
        "images": 2,
        "stock": (3, 2, "sets"),
        "attachment": "Aansluitschema",
    },
    "jenga groot": {
        "description": (
            "<p>Reuze-jenga van 54 houten blokken. Zo ziet een volledige toren "
            "eruit:</p><p>{image}</p><p>Tel de blokken na bij het inleveren!</p>"
        ),
        "aliases": ["stapeltoren", "vallende toren"],
        "images": 2,
        "stock": (4, 3, ""),
    },
    "parachute": {
        "description": "<p>Gekleurde speldoek met 16 handvatten, doorsnee 6 meter.</p>",
        "aliases": ["speldoek"],
        "images": 1,
        "stock": (3, 2, ""),
    },
    "touw sisal": {
        "description": "<p>Niet geschikt om mee te klimmen of te hijsen.</p>",
        "aliases": ["sisaltouw"],
        "images": 1,
        "stock": (187.5, None, "meter"),
    },
    "ranja": {
        "description": "<p>Aanlengen: 1 deel ranja op <strong>7 delen water</strong>.</p>",
        "aliases": ["limonadesiroop"],
        "images": 1,
        "stock": (24, None, "flessen"),
    },
    "rad van fortuin": {
        "description": "<p>Houten rad met 20 vakken. De vakken zijn uitwisbaar.</p>",
        "aliases": ["draairad"],
        "images": 1,
        "stock": (2, 2, ""),
    },
    "schminkkoffer": {
        "description": (
            "<p>Bevat 24 kleuren, penselen en sponsjes. Maak de penselen na gebruik "
            "schoon met <u>lauw</u> water.</p>"
        ),
        "aliases": ["grime", "facepaint"],
        "images": 1,
        "stock": (6, None, ""),
    },
}

# Materials that only get an image
MATERIALS_WITH_IMAGE = [
    *("bal voetbal", "bal basketbal", "hoepel", "pionnen", "stelten", "skippybal"),
    *("sjoelbak normaal", "blikgooien", "kruiptunnel", "touw touwtrek", "frisbee"),
    *("megafoon", "beamer", "Rookmachine klein", "microfoon draadloos", "portofoon"),
    *("tafel", "stoel", "statafel", "dranghekken", "aggregaat", "vuurton"),
    *(
        "verkleedkleren",
        "Pruik",
        "Heksenhoed",
        "schatkist",
        "blinddoek",
        "waterpistool",
    ),
]

# Name, location (or None) and bookings: material, amount and optionally a comment.
# Names that start with + are not in the catalog, names that start with * are needed
# during the workweek.
GAMES = [
    (
        "Levend stratego",
        "Bos achter de speelweide",
        [
            ("hesje oranje", "30"),
            ("pionnen", "20"),
            ("fluitje", "4"),
            ("+Speelkaarten levend stratego", "2 sets", "De geplastificeerde"),
        ],
    ),
    (
        "Waterspelletjes",
        "Speelweide",
        [
            ("emmer normaal", "10"),
            ("sponzen", "40"),
            ("tuinslang", "2", "Graag met koppelstukken"),
            ("glijzeil", "1"),
            ("waterpistool", "25"),
        ],
    ),
    (
        "Pannenkoeken bakken",
        "Keukentent",
        [
            ("meel", "8 kg"),
            ("Ei", "60", "Graag om 11.00 uur bij de keukentent"),
            ("melk ltr", "15 liter"),
            ("gasstel", "3"),
            ("Koekenpan", "6"),
            ("bord wegwerp", "80"),
        ],
    ),
    (
        "Zeskamp",
        None,
        [
            ("springkussen", "1", "Blower en verlengsnoer niet vergeten"),
            ("stormbaan", "1"),
            ("jute zak", "12"),
            ("touw touwtrek", "1"),
            ("loopskis (paar)", "4"),
            ("stopwatch", "6"),
        ],
    ),
    (
        "Speurtocht",
        "Start bij de hoofdingang",
        [
            ("potgrond", "2 zakken", "Om de aanwijzingen in te verstoppen"),
            ("schatkist", "1"),
            ("goudklompje", "150"),
            ("+Routebeschrijvingen", "8 stuks", "Leveren wij zelf aan ter controle"),
        ],
    ),
    (
        "Schminken en verkleden",
        "Grote tent",
        [
            ("schminkkoffer", "3"),
            ("spiegel", "4"),
            ("verkleedkleren", "2 kisten"),
            ("tafel", "3"),
            ("stoel", "12"),
        ],
    ),
    (
        "Casino",
        "Grote tent",
        [
            ("roulette", "1"),
            ("rad van fortuin", "1"),
            ("pokerset", "3"),
            ("statafel", "6"),
            ("muntjes", "500"),
            ("kleed", "6", "Bij voorkeur groen"),
        ],
    ),
    (
        "Hutten bouwen",
        "Bouwveld",
        [
            ("*pallets hutten", "35", "Verdelen over de vakken"),
            ("*hamer", "40"),
            ("spijker", "10 kg"),
            ("werkhandschoenen", "50 paar"),
            ("EHBO doos", "2"),
        ],
    ),
    (
        "Bonte avond",
        "Feestzaal",
        [
            ("geluidsset", "1", "Vanaf 18.30 uur soundcheck"),
            ("microfoon draadloos", "2"),
            ("Rookmachine klein", "1"),
            ("*podiumdeel", "12"),
            ("slingers", "20 meter"),
            ("chips", "15 zakken"),
            ("ranja", "10 flessen"),
        ],
    ),
    (
        "Sjoelkampioenschap",
        None,
        [
            ("sjoelbak normaal", "5"),
            ("sjoelbak groot", "1"),
            ("tafel", "6"),
            ("Medailles", "3", "Goud, zilver en brons"),
        ],
    ),
    (
        "Knutselen: vliegers maken",
        "Knutseltent",
        [
            ("papier knutsel", "100 vellen"),
            ("schaar kleuter", "25"),
            ("lijmpotje", "15"),
            ("touw hals", "100 meter"),
            ("satestokjes lang", "4 pakken"),
        ],
    ),
    (
        "Kampvuur met marshmallows",
        "Kampvuurplaats",
        [
            ("vuurton", "3"),
            ("marshmellows", "12 zakken"),
            ("Stookhout", "2 kruiwagens"),
            ("Blusdeken", "2"),
            ("+Gitaar", "1"),
        ],
    ),
    (
        "Ren je rot",
        "Speelweide",
        [
            ("ren je rot borden", "3"),
            ("ren je rot vragen", "1 set"),
            ("megafoon", "1"),
            ("krijtwagen", "1"),
        ],
    ),
    (
        "Parachutespelen",
        None,
        [("parachute", "2"), ("bal zacht klein", "15"), ("strandbal", "4")],
    ),
]

# Days are relative to today. Text between { and } is replaced by the year of the event.
# games is the number of games per group: a list to vary between the groups.
EVENTS = [
    {
        "name": "Speelweek {year}",
        "booking": (-30, 21, 35),
        "event": (50, 54),
        "games": [6, 4, 8, 5, 0, 3, 7, 4, 2, 1, 2, 3],
    },
    {
        "name": "Kinderfeestdag {year}",
        "booking": (7, 20, 27),
        "event": (40, 40),
        "games": [],
    },
    {
        "name": "Kampweekend {year}",
        "booking": (-45, -2, 10),
        "event": (17, 19),
        "games": [2, 3, 2, 1, 3],
    },
    {
        "name": "Vrijwilligersfeest {year}",
        "booking": (-60, -20, -5),
        "event": (4, 4),
        "games": [0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 1],
    },
    {
        "name": "Speelweek {year}",
        "booking": (-450, -370, -350),
        "event": (-335, -331),
        "games": [5, 5, 6, 4, 7, 3, 4, 5, 2, 1, 1, 2],
    },
    {
        "name": "Jubileumfeest {year} (concept)",
        "booking": (60, 100, 110),
        "event": (120, 121),
        "games": [],
        "visible": False,
    },
]
