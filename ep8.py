# Выпуск 8 — «Ледниковый период»: план и настройки. studio.py читает этот файл, когда EPISODE=8.
# Формат строки плана: (текст, эмоция, ведущий 0/1, действие, картинка, день зимы для шкалы в углу; −1 = без шкалы)

HUD_CFG = {"max": 180, "seg": 6, "left": "WINTER · DAY {v}", "right": "−20°C",
           "ticks": ["NOV", "DEC", "JAN", "FEB", "MAR", "APR"], "c0": (120, 170, 220), "c1": (242, 179, 90)}

BROLL_EP = {"blizzard": "snow storm blizzard", "wind": "snow wind storm", "naya": "campfire night snow", "sew": "leather sewing",
            "bonehouse": "mammoth skeleton", "lightning": "lightning strike", "ember": "torch fire night",
            "oldman": "campfire embers", "marrow": "stone tools", "women": "campfire night", "mammoth": "mammoth", "steppe": "snowy steppe"}
NOSTOCK_EP = ("sil_fireout", "sil_spark", "sil_endcard8", "sil_spring", "sil_cave", "sil_sew", "sil_lightning", "sil_marrow", "sil_ember", "sil_steppe", "sil_women")   # в древности не должно быть современных вещей в стоке

MUSIC_KW = {"eerie": r"wind|blizzard|dark|freez|minus|ice\b|storm|lightning|night",
            "sad": r"won't see|never|died|death|half of|gone\b|alone",
            "hope": r"spring|alive|warm|grow up|refused|you\b.*\bhere|laugh",
            "tense": r"going out|fire|spark|strike|kill|minutes|hunt|fight"}
MUSIC_PROMPT = {"tense": "tense primal documentary underscore, deep slow tribal drums, low cold wind drone, suspense, 80 bpm",
                "eerie": "cold dark ambient, howling wind texture, icy drones, mysterious, sparse",
                "sad": "slow emotional solo cello and piano, melancholic, cinematic, intimate",
                "hope": "warm hopeful piano and strings, gentle sunrise, uplifting, cinematic ending"}

_RAW = [
# ---- ХУК ----
("Night sixty. Minus twenty-five outside. And Naya's fire is going out.", "serious", 0, "idle", S_("fireout"), 60),
("Her son is two months old. If that flame dies tonight, he won't see the morning.", "serious", 0, "idle", S_("naya"), 60),
("This is twenty-two thousand years ago, at the coldest point of the last Ice Age.", "neutral", 0, "idle", S_("blizzard"), 60),
("Most people think our ancestors survived this naked, in cold caves, without fire.", "sly", 1, "nod", G_("list", items=("NAKED", "COLD CAVES", "NO FIRE"), strike_n=0), 60),
("Almost none of that is true. And the real story is stranger.", "sly", 1, "lean", G_("list", items=("NAKED", "COLD CAVES", "NO FIRE"), strike_n=3), 60),
("To understand how Naya gets through tonight, let's go back to the first day of her winter.", "neutral", 0, "idle", S_("naya"), 60),
"---",
# ---- ЗАВЯЗКА ----
("Naya is nineteen. She lives on the plains of what is now Ukraine, with twenty-five people: her family, her group, everyone she has ever known.", "calm", 0, "idle", S_("women"), 1),
("Three days ago she gave birth to her first child. And winter has just begun.", "calm", 0, "idle", S_("naya"), 1),
("At the peak of the Ice Age, sheets of ice covered most of northern Europe. In places, they were kilometers thick.", "thinking", 0, "idle", R_("glacier ice aerial"), 1),
("Naya lives south of the ice, on open grassland scientists call the mammoth steppe. Dry. Windy. Almost no trees.", "neutral", 0, "idle", S_("steppe"), 3),
("And the wind is the real killer. At minus twenty with a strong wind, bare skin can start to freeze in minutes.", "serious", 1, "nod", G_("big", text="−20°C + WIND", sub="FROSTBITE IN MINUTES"), 5),
("Without the right clothes, a person in that climate could last an hour or two.", "serious", 0, "idle", S_("wind"), 5),
("So how does a nineteen-year-old keep a newborn alive for six months of this?", "thinking", 1, "lean", G_("question", text="6 MONTHS · −20°C · A NEWBORN", sub="HOW?"), 5),
"---",
# ---- МИФ 1: ОДЕЖДА ----
("First myth. They were not naked.", "sly", 1, "nod", G_("list", items=("NAKED",), strike_n=1), 10),
("Scientists found the proof in a very strange place: lice.", "sly", 1, "lean", G_("big", text="LICE", sub="THE STRANGEST CLUE"), 10),
("Head lice live in hair. Body lice live in clothes. And by reading their DNA, researchers worked out when the clothing lice split off. About a hundred and seventy thousand years ago.", "thinking", 1, "nod", G_("timeline", value=170, unit="THOUSAND YEARS AGO", marks=((170, "CLOTHES APPEAR", YEL),), label="LICE DNA"), 12),
("Which means people were wearing clothes long before Naya was born.", "calm", 0, "idle", S_("sew"), 14),
("By her time, clothes were serious technology. People carved needles out of bone, with an eye for the thread. The oldest are around forty thousand years old.", "thinking", 0, "idle", S_("sew"), 16),
("Naya's family wears fitted clothes in layers. A soft inner layer, fur on top, hoods, boots, mittens. Fur turned inward where it's coldest.", "calm", 0, "idle", S_("sew"), 18),
("So the first answer is simple: they dressed better than you think.", "happy", 1, "nod", G_("list", items=("NAKED", "COLD CAVES", "NO FIRE"), strike_n=1), 20),
"---",
# ---- МИФ 2: ПЕЩЕРЫ ----
("Second myth: everyone lived in caves.", "sly", 1, "nod", G_("list", items=("COLD CAVES",), strike_n=1), 25),
("Caves were used, and they had a secret. Deep inside, a cave keeps almost the same temperature all year round. And the wind can't get in.", "thinking", 0, "idle", S_("cave"), 26),
("Outside: minus twenty. Deep inside: around freezing at worst. Cold, but survivable.", "thinking", 1, "nod", G_("thermo", a=-20, b=0, label="OUTSIDE → DEEP IN A CAVE"), 26),
("Some caves were used again and again for thousands of years. Generation after generation came back to the same shelter.", "calm", 0, "idle", S_("cave"), 27),
("But out on the open steppe, there are almost no caves. So Naya's people did something wild.", "sly", 0, "idle", S_("steppe"), 28),
("They built houses out of mammoths.", "surprised", 0, "idle", S_("bonehouse"), 30),
("Jaws, tusks and leg bones stacked into a dome, covered with hides and earth, with a fire in the middle. Archaeologists have found the remains of houses like this in Ukraine.", "thinking", 0, "idle", R_("mammoth skeleton museum"), 30),
("Inside, with a fire burning and twenty bodies breathing, it could be twenty-five degrees warmer than outside.", "happy", 1, "nod", G_("thermo", a=-20, b=5, label="OUTSIDE → MAMMOTH HOUSE"), 32),
"---",
# ---- ОГОНЬ ----
("And that fire in the middle is the whole story. Because humans didn't always know how to make it.", "serious", 0, "idle", S_("lightning"), 40),
("For hundreds of thousands of years, our ancestors could use fire, but probably couldn't start one. They took it from wildfires and lightning strikes.", "thinking", 0, "idle", S_("lightning"), 40),
("Then they had to keep it alive. Carry it. Feed it. If it went out, it was simply gone.", "serious", 0, "idle", S_("ember"), 40),
("In 2025, archaeologists in England published something remarkable. At a site called Barnham, they found burnt earth, fire-cracked flint, and two pieces of a mineral called pyrite.", "thinking", 1, "nod", G_("big", text="BARNHAM, ENGLAND", sub="BURNT EARTH · FLINT · PYRITE"), 42),
("Strike pyrite with flint, and you get sparks.", "happy", 0, "idle", S_("spark"), 42),
("The site is about four hundred thousand years old. That's the oldest evidence of humans making fire on purpose. Before it, the record was only fifty thousand years.", "thinking", 1, "nod", G_("timeline", value=400, unit="THOUSAND YEARS AGO", marks=((50, "OLD RECORD", CORAL), (400, "BARNHAM", YEL)), label="FIRE ON PURPOSE"), 44),
("And on the steppe there's almost no wood. So Naya's people burn bone. Mammoth bones are full of fat. And fat burns.", "calm", 0, "idle", S_("oldman"), 46),
"---",
# ---- ТЕЛО ----
("Now, Naya's body. In the cold, it fights back on its own.", "neutral", 0, "idle", S_("wind"), 50),
("First, the blood vessels in her hands and feet squeeze tight, keeping warm blood for her heart and brain.", "thinking", 1, "nod", G_("vessels", mode="close", label="WARM BLOOD STAYS IN THE CORE"), 50),
("Then she shivers. Thousands of tiny muscle twitches, all making heat.", "neutral", 0, "idle", S_("wind"), 52),
("And she has very little room for error. If her core temperature drops by just two degrees, her hands stop working properly. Below about twenty-eight degrees, the heart itself can stop.", "serious", 1, "nod", G_("thermo", a=37, b=28, label="BODY CORE TEMPERATURE"), 53),
("She also carries a special kind of fat. Brown fat. It doesn't store energy. It burns it, just to make heat.", "thinking", 1, "nod", G_("big", text="BROWN FAT", sub="BURNS ENERGY JUST TO MAKE HEAT", color=AMBER), 54),
("All of that costs fuel. A hunter in that cold could burn around four thousand calories a day. Twice what an office worker needs today.", "serious", 1, "nod", G_("bars", a="TODAY", b="ICE AGE", va=2000, vb=4000, big="×2", what="CALORIES A DAY"), 55),
("So they ate fat. Meat, marrow cracked out of bones, even brains. On the mammoth steppe, fat was worth more than anything.", "neutral", 0, "idle", S_("marrow"), 56),
"---",
# ---- ОХОТА ----
("And fat means hunting. On the mammoth steppe, that means facing animals many times your size.", "serious", 0, "idle", S_("steppe"), 57),
("A grown woolly mammoth weighed around six tonnes. As much as a truck. Its tusks could be longer than a man is tall.", "thinking", 1, "nod", G_("big", text="≈ 6 TONNES", sub="AS HEAVY AS A TRUCK"), 57),
("Nobody fought one head-on. Hunters worked as a team and used the land, driving animals into deep snow, bogs and narrow valleys.", "serious", 0, "idle", S_("steppe"), 58),
("Naya's partner leaves with the hunters for days at a time. And some winters, not everyone comes back.", "serious", 0, "idle", S_("wind"), 58),
("Nothing from an animal was wasted. Meat to eat. Fat to burn. Bones to build with. Skin to wear. Sinew to sew with.", "thinking", 1, "nod", G_("list", items=("MEAT → FOOD", "FAT → FIRE", "BONES → HOUSE", "SKIN → CLOTHES", "SINEW → THREAD"), strike_n=0), 59),
"---",
# ---- НОЧЬ 60: ОГОНЬ ГАСНЕТ (развязка хука) ----
("Which brings us back to night sixty.", "serious", 0, "idle", S_("fireout"), 60),
("A storm has been blowing for three days. The fuel is wet. The fire is down to a few red coals.", "serious", 0, "idle", S_("fireout"), 60),
("Naya holds her son inside her clothes, skin to skin. Her body is now his only heater.", "serious", 0, "idle", S_("naya"), 60),
("He cries for a while. Then he goes quiet. And in this cold, quiet is worse.", "serious", 0, "idle", S_("fireout"), 60),
("And then the oldest woman in the group takes out two stones. One flint. One pyrite.", "neutral", 0, "idle", S_("spark"), 60),
("Strike. Nothing. Strike. A spark lands on dry grass from her pouch. She blows. Once. Twice.", "serious", 0, "idle", S_("spark"), 60),
("And the house fills with light again.", "happy", 0, "idle", S_("oldman"), 61),
"---",
# ---- ДЕТИ ----
("So how did people even have children in this?", "thinking", 1, "lean", G_("question", text="BABIES IN THE ICE AGE", sub="HOW?"), 70),
("Skin to skin. A mother carried her baby against her body, under her clothes, day and night.", "calm", 0, "idle", S_("naya"), 70),
("She breastfed for years, not months. Among hunter-gatherers that's normal, and it spaces births out, often three or four years apart.", "thinking", 1, "nod", G_("timeline", value=12, unit="YEARS", marks=((0, "BABY 1", YEL), (4, "BABY 2", YEL), (8, "BABY 3", YEL)), label="ONE CHILD AT A TIME"), 80),
("One child at a time, so every child could be carried.", "calm", 0, "idle", S_("women"), 85),
("At night, the whole group sleeps pressed together under piles of furs. Every body is a heater for the bodies next to it.", "calm", 0, "idle", S_("women"), 88),
("And no mother was alone. Grandmothers, sisters, aunts. Babies were raised by the whole group.", "happy", 0, "idle", S_("women"), 90),
"---",
# ---- ПРОДОЛЖИТЕЛЬНОСТЬ ЖИЗНИ ----
("So how long did people like Naya live? You've probably heard: about thirty years. That number is a trap.", "sly", 1, "lean", G_("big", text="30 YEARS?", sub="THE NUMBER IS A TRAP"), 110),
("It's an average. And it's dragged down by children. Close to half of children in hunter-gatherer groups never reached adulthood.", "serious", 1, "nod", G_("lifespan", label="HOW LONG THEY LIVED"), 110),
("But if you made it through childhood, the picture changes. Studies of hunter-gatherers show the risk of dying stays almost flat until about forty, and many people lived into their sixties and seventies.", "thinking", 1, "nod", G_("lifespan", label="SURVIVED CHILDHOOD → OFTEN 60+", adult=True), 120),
("And the old ones weren't a burden. They remembered where the herds went in a bad winter. They kept the fire. They held the babies.", "calm", 0, "idle", S_("oldman"), 130),
"---",
# ---- НЕАНДЕРТАЛЬЦЫ ----
("And Naya's people weren't the only humans to face the ice. Neanderthals lived through ice ages in Europe for hundreds of thousands of years.", "thinking", 0, "idle", S_("steppe"), 132),
("They were built for it. Shorter, stockier bodies that lose less heat. Enormous strength. They made fire and tools too.", "thinking", 1, "nod", G_("big", text="NEANDERTHALS", sub="BUILT FOR THE COLD"), 134),
("And yet, around forty thousand years ago, they disappeared. While people like Naya made it through the worst of the Ice Age.", "serious", 1, "nod", G_("big", text="GONE ≈ 40,000 YEARS AGO", sub="WHY THEM — AND NOT US?"), 135),
("Scientists still argue about why. One leading idea is about connections. Groups like Naya's were linked to other groups across huge distances. They traded, shared, and married between groups.", "thinking", 0, "idle", S_("women"), 136),
("Shell beads from Ice Age sites have turned up hundreds of kilometers from the coast they came from.", "calm", 0, "idle", S_("sew"), 137),
("So in a bad winter, they had somewhere to go, and someone to help. In the Ice Age, friends were a survival tool.", "happy", 1, "nod", G_("big", text="FRIENDS", sub="A SURVIVAL TOOL"), 138),
("Naya is a fictional character. But everything about her world comes from real research.", "neutral", 1, "nod", G_("fiction", who="NAYA"), 140),
"---",
# ---- ВЕСНА И КОНЦОВКА ----
("Day one hundred and eighty. The wind changes.", "calm", 0, "idle", S_("spring"), 180),
("Naya walks out of the mammoth house. Her son is six months old. Fat. Loud. Alive.", "happy", 0, "idle", S_("spring"), 180),
("He'll grow up. He'll have children of his own. And somewhere at the end of that long chain of people who refused to freeze, is you.", "happy", 0, "idle", S_("spring"), 180),
("Your ancestors beat the cold. But there's one thing even they couldn't live without.", "sly", 0, "idle", S_("endcard8"), -1),
("Sleep. What happens if you go seven days without it? That's in this video, right here. Watch it next.", "sly", 0, "idle", S_("endcard8"), -1),
]
