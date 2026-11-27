"""Libellé court d'une variante dans sa famille (D77) : ce qui la distingue
(matériel et/ou prise), en français. Ex. « Bench Press (Dumbbell) » → « Haltères ».

Règle : on retire le nom de la famille du nom de l'exercice, puis on traduit les
mots de matériel et de prise. Les cas que la règle ne couvre pas sont dans
OVERRIDES (nom exact de l'exercice → libellé).
"""
import re

# Mots à traduire (le plus long d'abord pour « Smith Machine » avant « Machine »).
WORDS = [
    ("Single-Arm Chest-Supported", "Un bras"),
    ("Double Kettlebell", "2 kettlebells"),
    ("Double Dumbbell", "2 haltères"),
    ("Smith Machine", "Smith"),
    ("Plate-Loaded", "Machine à disques"),
    ("Band Assisted", "Assisté (élastique)"),
    ("Close-Grip", "Prise serrée"),
    ("Close Grip", "Prise serrée"),
    ("Wide-Grip", "Prise large"),
    ("Wide Grip", "Prise large"),
    ("Neutral Grip", "Prise neutre"),
    ("Reverse Grip", "Prise inversée"),
    ("Hex Bar", "Trap bar"),
    ("EZ-Bar", "Barre EZ"),
    ("EZ Bar", "Barre EZ"),
    ("V-Bar", "Poignée en V"),
    ("Stability Ball", "Ballon"),
    ("Bodyweight", "Poids du corps"),
    ("Kettlebell", "Kettlebell"),
    ("Dumbbell", "Haltères"),
    ("Barbell", "Barre"),
    ("Machine", "Machine"),
    ("Cable", "Poulie"),
    ("Banded", "Élastique"),
    ("Weighted", "Lesté"),
    ("Assisted", "Assisté (machine)"),
    ("Rings", "Anneaux"),
    ("Ring", "Anneaux"),
    ("Plate", "Disque"),
    ("TRX", "TRX"),
]

# Exercices dont le nom ne suit pas la règle.
OVERRIDES = {
    "Push-Up": "Classique",
    "Pull-Up": "Prise large (classique)",
    "Chin-Ups": "Supination",
    "Diamond Push Ups": "Mains en diamant",
    "Chest Dip": "Poids du corps",
    "Straight Bar Dips": "Barre droite",
    "Lunge": "Poids du corps",
    "Split Squat": "Poids du corps",
    "Bulgarian Split Squat": "Haltères",
    "Glute Bridge": "Poids du corps",
    "Clamshells": "Poids du corps",
    "Plank": "Poids du corps",
    "Side Plank": "Poids du corps",
    "Russian Twist": "Poids du corps",
    "Reverse Lunge": "Haltères",
    "Sumo Squat": "Haltère",
    "Pistol Squat": "Poids du corps",
    "Romanian Deadlift": "Barre",
    "Front Squat": "Barre",
    "Floor Press": "Barre",
    "Push Press": "Barre",
    "Push Jerk": "Barre",
    "Split Jerk": "Barre",
    "Clean": "Barre",
    "Inverted Row": "Barre",
    "Barbell Row": "Barre",
    "Muscle Ups": "Barre",
    "Dead Hang": "Barre",
    "Svend Press": "Disque",
    "Single Dumbbell Svend Press": "1 haltère",
    "Hammer Curl": "Haltères",
    "Concentration Curl": "Haltère",
    "Spider Curl": "Haltères",
    "Tricep Kickback": "Haltère",
    "Lying Tricep Extension": "Haltères (au sol)",
    "Overhead Tricep Extension (Dumbbell)": "Haltère",
    "Standing Calf Raise": "Machine",
    "Machine Calf Raise": "Machine (autre)",
    "Donkey Calf Raise": "Poids du corps",
    "Hip Abduction (Machine)": "Machine",
    "Leg Press": "45°",
    "Horizontal Leg Press": "Horizontale",
    "Hanging Leg Raise": "Suspendu",
    "Captain's Chair Leg Raise": "Chaise romaine",
    "Hanging Knee Raise": "Suspendu",
    "Captain's Chair Knee Raise": "Chaise romaine",
    "Ab Wheel Rollout": "Roue",
    "Pec Deck (Machine)": "Pec deck",
    "Machine Chest Fly": "Machine (autre)",
    "Seated Cable Row": "Poignée serrée",
    "Chest-Supported Row (Machine)": "Machine",
    "Single Leg Romanian Deadlift": "Haltère",
    "Kettlebell Single Leg Deadlift": "Kettlebell",
    "Dumbbell Kickstand Deadlift": "Haltère",
    "Double Dumbbell Kickstand Deadlift": "2 haltères",
    "Kettlebell Kickstand Deadlift": "Kettlebell",
    "One-Arm Dumbbell Row": "Haltère",
    "One Arm Kettlebell Row": "Kettlebell",
    "One-Arm Dumbbell Push Press": "Haltère",
    "One Arm Kettlebell Push Press": "Kettlebell",
    "One Arm Kettlebell Swing": "Kettlebell",
    "One-Arm Dumbbell Swing": "Haltère",
    "One-Arm Single-Leg Dumbbell Romanian Deadlift": "Haltère",
    "One-Arm Single-Leg Kettlebell Romanian Deadlift": "Kettlebell",
    "Dumbbell Overhead Carry": "Haltère",
    "Kettlebell Overhead Carry": "Kettlebell",
    "Double Dumbbell Overhead Carry": "Haltères",
    "Double Kettlebell Overhead Carry": "Kettlebells",
    "Wrist Curl (Dumbbell)": "Haltère",
    "Bilateral Dumbbell Wrist Curl": "Haltères (2 mains)",
    "Reverse Wrist Curl (Dumbbell)": "Haltère",
    "Seated Barbell Overhead Press": "Barre",
    "Seated Dumbbell Shoulder Press": "Haltères",
    "Shoulder Press (Machine)": "Machine",
    "Smith Machine Shoulder Press": "Smith",
    "Seated Smith Machine Shoulder Press": "Smith (autre)",
    "Straight-Bar Cable Front Raise": "Poulie, barre droite",
    "Cable Front Raise": "Poulie, poignée",
    "Plate-Loaded Glute Drive": "Machine",
    "Close-Grip Bench Press": "Barre",
    "Close-Grip Dumbbell Bench Press": "Haltères",
    "Close-Grip EZ-Bar Bench Press": "Barre EZ",
    "Close-Grip Barbell Curl": "Barre, prise serrée",
    "Close-Grip EZ-Bar Curl": "Barre EZ, prise serrée",
    "EZ-Bar Lying Triceps Extension": "Barre EZ",
    "Bent-Over Dumbbell Row": "Haltères",
    "Bent-Over EZ-Bar Row": "Barre EZ",
    "EZ Bar Reverse Grip Row": "Barre EZ, prise inversée",
    "Smith Machine Reverse Grip Bent Over Row": "Smith, prise inversée",
    "Cable Bent-Over Row": "Poulie",
    "Bent Arm Barbell Pullover": "Barre",
    "Bent-Arm EZ-Bar Pullover": "Barre EZ",
    "Kettlebell Goblet Lunge": "Kettlebell (goblet)",
    "Decline Bench Press": "Haltères",
    "Decline Barbell Bench Press": "Barre",
    "Incline Bench Press (Dumbbell)": "Haltères",
    "Lat Pulldown (Cable)": "Prise large",
    "Tricep Pushdown (Cable)": "Barre droite",
    "Ring Dead Hang": "Anneaux",
    "Rings Inverted Row": "Anneaux (pieds au sol)",
    "Ring Row": "Anneaux",
    "Bench Pull": "Barre",
    "Machine Assisted Dips": "Assisté (machine)",
    "Sumo Deadlift": "Barre",
    "Stability Ball Leg Curl": "Ballon",
    "TRX Hamstring Curl": "TRX",
}

# Mots anglais du mouvement qui peuvent rester après le retrait du nom de la
# famille (ex. « Incline EZ-Bar Bench Press » dans « Incline Bench Press »).
MOVEMENT = {"bench", "press", "row", "curl", "calf", "raise", "face", "pull", "jerk", "extension",
            "overhead", "leg", "hamstring", "chest-supported", "incline", "decline", "floor", "s", "ups"}


def label(exercise, family):
    if exercise in OVERRIDES:
        return OVERRIDES[exercise]
    rest = exercise
    # nom de la famille retiré (au singulier ou au pluriel, avec ou sans tiret)
    for f in {family, family.replace("-", " "), family + "s", family.replace("-", " ") + "s"}:
        rest = re.sub(re.escape(f), " ", rest, flags=re.I)
    rest = re.sub(r"[()]", " ", rest)
    out = []
    while rest.strip():
        rest = rest.strip()
        for en, fr in WORDS:
            if rest.lower().startswith(en.lower()):
                out.append(fr)
                rest = rest[len(en):]
                break
        else:
            word = rest.split()[0]
            if word.lower() not in MOVEMENT:
                out.append(word)
            rest = rest[len(word):]
    return ", ".join(out) if out else "?"
