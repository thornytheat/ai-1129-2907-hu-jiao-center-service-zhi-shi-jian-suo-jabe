from dataclasses import dataclass
import re
from .contracts import canonical

BREAKS=re.compile(r'[，。！？；,.!?;]+')
GRAVITY={'不是','没有','并非','not','no','without'}

@dataclass(frozen=True)
class Symptom:
    intent: str
    phrase: str
    negated: bool


def scan(call, glossary):
    transcript = canonical(call)
    segments = BREAKS.split(transcript)
    found = set()
    for mapping in glossary:
        for phrase in mapping['phrases']:
            alias = canonical(phrase)
            if not alias:
                continue
            pattern = re.escape(alias)
            if alias.isascii() and alias[0].isalnum() and alias[-1].isalnum():
                pattern = r'(?<![a-z0-9])'+pattern+r'(?![a-z0-9])'
            for fragment in segments:
                for match in re.finditer(pattern, fragment):
                    lead = fragment[max(0,match.start()-12):match.start()].strip()
                    negate = any(lead.endswith(marker) or lead.endswith(marker+'有') for marker in GRAVITY)
                    found.add(Symptom(mapping['concept'], alias, negate))
    return sorted(found,key=lambda row:(row.intent,row.negated,row.phrase))

def signal(symptoms):
    positive = {}
    negated = set()
    for row in symptoms:
        if row.negated:
            negated.add(row.intent)
        else:
            positive.setdefault(row.intent, set()).add(row.phrase)
    return {key:sorted(words) for key,words in positive.items() if key not in negated}, sorted(negated)

def audit_matches(indications, excluded):
    concepts = []
    for key, aliases in sorted(indications.items()):
        has_latin = any(alias.isascii() for alias in aliases)
        has_han = any(not alias.isascii() for alias in aliases)
        evidence = 'mixed' if has_latin and has_han else ('latin' if has_latin else 'han')
        concepts.append({'key':key,'basis':evidence,'synonyms':len(aliases)})
    concepts.extend({'key':key,'basis':'negated','synonyms':0} for key in excluded)
    return concepts
