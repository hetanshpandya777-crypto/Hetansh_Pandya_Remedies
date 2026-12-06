"""Index entities: every class-note bullet, PDF-page bullet and transcript window is tagged with the planets, tithis,
nakṣatras, weekdays, signs, houses, months and deities it mentions.
  nd  regex on the note text as written (NFC, with diacritics; case-sensitive unless (?i:...) is used)
  tr  regex on the transcript text folded to plain ASCII lowercase (ASR and translations spell without diacritics)
"""
import re, unicodedata

def fold(s):
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()

E = []  # (kind, id, name, alt, nd, tr)
def add(kind, id_, name, alt, nd, tr):
    folded = nd.startswith("§FOLD§")
    E.append((kind, id_, name, alt, (folded, re.compile(nd[6:] if folded else nd)), re.compile(tr) if tr else None))

# ------------------------------------------------------------------ planets
add("planet", "Sun", "Sun", "Sūrya · Ravi · Āditya", r"(?i:\bsun\b|\bsun's|\bsūrya|\bsurya|\bravi\b|\bāditya)", r"\bsun\b|\bsurya|\bsuraj|\bravi\b|\baditya")
add("planet", "Moon", "Moon", "Candra · Soma", r"(?i:\bmoon\b|\bmoon's|\bcandra\b|\bcandram|\bchandra\b|\bsoma\b|\bsomāya)", r"\bmoon\b|\bchandra|\bchandrama|\bsoma\b")
add("planet", "Mars", "Mars", "Maṅgala · Kuja · Bhauma · Aṅgāraka", r"(?i:\bmars\b|\bkuja\b|\bbhauma|aṅgāraka)|\bMaṅgala\b(?![\s-]*(?:mantra|stotra|śloka|ślok))", r"\bmars\b|\bkuja\b|\bbhauma|angarak|\bmangal\b(?! (mantra|stotra))")
add("planet", "Mercury", "Mercury", "Budha", r"(?i:\bmercury|\bbudha\b|\bbudhāya)", r"\bmercury|\bbudh\b|\bbudha\b")
add("planet", "Jupiter", "Jupiter", "Guru · Bṛhaspati", r"(?i:\bjupiter|bṛhaspati)", r"\bjupiter|brihaspati|brhaspati")
add("planet", "Venus", "Venus", "Śukra", r"(?i:\bvenus|\bśukra\b|\bśukrā)", r"\bvenus|\bshukra\b|\bsukra\b")
add("planet", "Saturn", "Saturn", "Śani · Śanaiścara", r"(?i:\bsaturn|\bśani\b|śanaiścar|\bshani\b)", r"\bsaturn|\bshani\b|\bsani\b|shanishchar|sanaiscar")
add("planet", "Rahu", "Rahu", "Rāhu", r"(?i:\brahu|\brāhu)", r"\brahu")
add("planet", "Ketu", "Ketu", "", r"(?i:\bketu)", r"\bketu")

# ------------------------------------------------------------------ tithis (matched on folded text — tithi names are not ambiguous)
TITHIS = [("Pratipada", "Pratipadā", "1st", r"\bpratipad"), ("Dvitiya", "Dvitīyā", "2nd", r"\bdvitiya|\bdwitiya|\bdvitiya"),
          ("Tritiya", "Tṛtīyā", "3rd", r"\btrtiya|\btritiya|\btrutiya|akshaya tritiya"), ("Chaturthi", "Caturthī", "4th", r"\bcaturthi|\bchaturthi|\bchauth\b|\bsankasht"),
          ("Panchami", "Pañcamī", "5th", r"\bpancami|\bpanchami"), ("Shashthi", "Ṣaṣṭhī", "6th", r"\bsasthi\b|\bshashthi\b|\bshashti\b|\bsashti\b|\bchhath"),
          ("Saptami", "Saptamī", "7th", r"\bsaptami"), ("Ashtami", "Aṣṭamī", "8th", r"\bastami|\bashtami"), ("Navami", "Navamī", "9th", r"\bnavami"),
          ("Dashami", "Daśamī", "10th", r"\bdasami|\bdashami"), ("Ekadashi", "Ekādaśī", "11th", r"\bekadasi|\bekadashi|\bekadash\b"),
          ("Dvadashi", "Dvādaśī", "12th", r"\bdvadasi|\bdvadashi|\bdwadashi|\bdwadasi"), ("Trayodashi", "Trayodaśī", "13th", r"\btrayodasi|\btrayodashi|\btriyodashi|\bteras\b|\bpradosa|\bpradosh"),
          ("Chaturdashi", "Caturdaśī", "14th", r"\bcaturdasi|\bchaturdashi|\bchaudas"), ("Purnima", "Pūrṇimā", "15th · full Moon", r"\bpurnima\b|\bpoornima\b|\bfull moon\b"),
          ("Amavasya", "Amāvāsyā", "new Moon", r"\bamavasya|\bamavasya|\bamavas\b|\bnew moon\b")]
for id_, n, alt, rx in TITHIS:
    add("tithi", id_, n, alt + " tithi", "§FOLD§" + rx, rx)

# ------------------------------------------------------------------ nakṣatras  (nd on raw text with diacritics where the plain form is ambiguous)
NAK = [("Ashvini", "Aśvinī", r"Aśvinī|Ashvini|Ashwini|Aśvini\b", r"\bashvini|\bashwini|\basvini"),
       ("Bharani", "Bharaṇī", r"Bharaṇī|Bharani", r"\bbharani"),
       ("Krittika", "Kṛttikā", r"Kṛttikā|Krittika|Kṛttika", r"\bkrittika|\bkrttika|\bkritika"),
       ("Rohini", "Rohiṇī", r"Rohiṇī|Rohini", r"\brohini"),
       ("Mrigashira", "Mṛgaśirā", r"Mṛgaśir|Mrigashir|Mṛgaśīrṣa(?!\s*(?:month|Kṛṣṇa|Śukla))", r"\bmrigashir|\bmrgasir|\bmrigasir"),
       ("Ardra", "Ārdrā", r"Ārdrā|\bArdra\b", r"\bardra\b|\baardra"),
       ("Punarvasu", "Punarvasu", r"Punarvasu", r"\bpunarvasu"),
       ("Pushya", "Puṣya", r"Puṣya|Pushya", r"\bpushya|\bpusya|\bpushy\b"),
       ("Ashlesha", "Āśleṣā", r"Āśleṣā|Ashlesha|Aśleṣā", r"\bashlesha|\baslesa|\bashlesa"),
       ("Magha", "Maghā", r"\bMaghā", r"\bmagha nakshatra"),
       ("PPhalguni", "Pūrva Phalgunī", r"Pūrva[\s-]?Phalgun|P\.\s?Phalgun|Purva[\s-]?Phalgun", r"purva ?phalgun"),
       ("UPhalguni", "Uttara Phalgunī", r"Uttara[\s-]?Phalgun|U\.\s?Phalgun", r"uttara ?phalgun"),
       ("Hasta", "Hasta", r"\bHasta\b", r"\bhasta nakshatra|\bhasta\b(?= (on|nakshatra|and sunday))"),
       ("Chitra", "Citrā", r"\bCitrā|\bChitra\b", r"\bcitra\b|\bchitra\b(?! maas)"),
       ("Svati", "Svātī", r"Svātī|Swati|Svati", r"\bswati|\bsvati"),
       ("Vishakha", "Viśākhā", r"Viśākhā|Vishakha", r"\bvishakha|\bvisakha"),
       ("Anuradha", "Anurādhā", r"Anurādhā|Anuradha", r"\banuradha"),
       ("Jyeshtha", "Jyeṣṭhā", r"Jyeṣṭhā", r"jyeshtha nakshatra|jyestha nakshatra"),
       ("Mula", "Mūla", r"\bMūla\b(?![\s-]*(?:mantra|trikoṇa))", r"\bmoola nakshatra|\bmula nakshatra"),
       ("PAshadha", "Pūrvāṣāḍhā", r"Pūrvāṣāḍh|P\.\s?Āṣāḍh|Purvashadh", r"purvashadh|purva ?ashadh"),
       ("UAshadha", "Uttarāṣāḍhā", r"Uttarāṣāḍh|U\.\s?Āṣāḍh|Uttarashadh", r"uttarashadh|uttara ?ashadh"),
       ("Shravana", "Śravaṇa", r"\bŚravaṇa\b", r"shravan nakshatra|shravana nakshatra"),
       ("Dhanishtha", "Dhaniṣṭhā", r"Dhaniṣṭh|Dhanishth", r"\bdhanisht|\bdhanist"),
       ("Shatabhisha", "Śatabhiṣā", r"Śatabhiṣ|Shatabhish", r"\bshatabhish|\bsatabhis"),
       ("PBhadrapada", "Pūrva Bhādrapadā", r"Pūrva[\s-]?Bhādrapad|P\.\s?Bhādrapad", r"purva ?bhadrapad"),
       ("UBhadrapada", "Uttara Bhādrapadā", r"Uttara[\s-]?Bhādrapad|U\.\s?Bhādrapad", r"uttara ?bhadrapad"),
       ("Revati", "Revatī", r"Revatī|Revati", r"\brevati"),
       ("Abhijit", "Abhijit", r"Abhijit(?![\s-]*muhūrta)", r"\babhijit nakshatra")]
for id_, n, nd, tr in NAK:
    add("nakshatra", id_, n, "nakṣatra", nd, tr)

# ------------------------------------------------------------------ weekdays
WK = [("Sunday", "Sun", r"Sunday|Ravivāra|ravivār", r"\bsunday|\bravivar|\braviwar|\bitwar"),
      ("Monday", "Moon", r"Monday|Somavāra|somavār", r"\bmonday|\bsomvar|\bsomavar"),
      ("Tuesday", "Mars", r"Tuesday|Maṅgalavāra", r"\btuesday|\bmangalvar|\bmangalavar"),
      ("Wednesday", "Mercury", r"Wednesday|Budhavāra", r"\bwednesday|\bbudhvar|\bbudhavar"),
      ("Thursday", "Jupiter", r"Thursday|Guruvāra|Bṛhaspativāra", r"\bthursday|\bguruvar|\bbrihaspativar"),
      ("Friday", "Venus", r"Friday|Śukravāra", r"\bfriday|\bshukravar"),
      ("Saturday", "Saturn", r"Saturday|Śanivāra", r"\bsaturday|\bshanivar")]
for id_, pl, nd, tr in WK:
    add("weekday", id_, id_, "day of " + pl, nd, tr)

# ------------------------------------------------------------------ signs (English names; the Sanskrit ones that are not also ordinary words)
SG = [("Aries", "Meṣa", r"\bAries\b|\bMeṣa\b"), ("Taurus", "Vṛṣabha", r"\bTaurus\b|\bVṛṣabha\b"), ("Gemini", "Mithuna", r"\bGemini\b|\bMithuna\b"),
      ("Cancer", "Karka", r"\bCancer\b|\bKarka\b"), ("Leo", "Siṃha", r"\bLeo\b"), ("Virgo", "Kanyā", r"\bVirgo\b"), ("Libra", "Tulā", r"\bLibra\b|\bTulā\b"),
      ("Scorpio", "Vṛścika", r"\bScorpio\b|\bVṛścika\b"), ("Sagittarius", "Dhanu", r"\bSagittarius\b|\bDhanu\b"), ("Capricorn", "Makara", r"\bCapricorn\b"),
      ("Aquarius", "Kumbha", r"\bAquarius\b"), ("Pisces", "Mīna", r"\bPisces\b|\bMīna\b")]
for n, sk, nd in SG:
    add("sign", n, n, sk, nd, r"\b" + n.lower() + r"\b")

# ------------------------------------------------------------------ houses
ORD = {1: "1st|first", 2: "2nd|second", 3: "3rd|third", 4: "4th|fourth", 5: "5th|fifth", 6: "6th|sixth", 7: "7th|seventh", 8: "8th|eighth",
       9: "9th|ninth", 10: "10th|tenth", 11: "11th|eleventh", 12: "12th|twelfth"}
NOT_HOUSE = r"(?![\s-]*(?:morning|evening|night|hour|minute|lunar|solar|Navarātri|Sunday|day|days|tithi|navāṃśa|navamsa|nakṣatra|nakshatra|name|names|ślok|verse|chapter|year|years|month|century|time|times|Navadurgā|class|Ekādaśī|tārā|set|Saturday|Monday|Tuesday|Wednesday|Thursday|Friday|Sunday|mālā|oblation|week|generation|part|page|sign|degree|°|of the month|petal|form|avatar|incarnation|limb|step|mantra|one|Śrāvaṇa|Saturdays|Mondays|Tuesdays))"
HOUSE_NAMES = {1: "Lagna — self, body", 2: "wealth, family, speech", 3: "courage, siblings", 4: "home, mother, happiness", 5: "children, intelligence, pūrva-puṇya",
               6: "disease, enemies, debt", 7: "marriage, partners", 8: "longevity, obstacles", 9: "luck, father, dharma", 10: "profession, karma",
               11: "gains", 12: "loss, expenses, liberation"}
for n in range(1, 13):
    o = ORD[n]
    nd = rf"(?i:\b(?:{o})(?:[\s-]+(?:house|lord|bhāva|bhava))|\b(?:in|to|from|of|on|aspecting|aspects) (?:the )?(?:{o})\b{NOT_HOUSE}|\blord of (?:the )?(?:{o})\b)"
    if n == 1: nd = nd[:-1] + r"|\blagna\b(?![\s-]*(?:lord's|of the muhūrta))|\bascendant\b)"
    tr = rf"\b(?:{o}) (?:house|lord)\b"
    add("house", f"H{n}", f"{ORD[n].split('|')[0]} house", HOUSE_NAMES[n], nd, tr)

# ------------------------------------------------------------------ lunar months
MO = [("Chaitra", "Caitra", r"\bCaitra|\bChaitra", r"\bchaitra|\bcaitra"), ("Vaishakha", "Vaiśākha", r"Vaiśākh|Vaishakh", r"\bvaisakh|\bvaishakh|\bbaisakh"),
      ("Jyeshtha_m", "Jyeṣṭha (month)", r"\bJyeṣṭha\b(?!ā)", r"\bjyeshtha (month|maas|masa|shukla|krishna)|\bjeth\b"),
      ("Ashadha", "Āṣāḍha", r"\bĀṣāḍha\b|\bAshadha\b|\bAṣāḍha\b", r"\bashadh(a)?\b(?! nakshatra)"),
      ("Shravana_m", "Śrāvaṇa", r"Śrāvaṇa|Shravan(?:a)? month|Sāvan", r"\bsawan\b|\bsavan\b|shravan (month|maas|mondays|saturdays|somvar)|month of shravan"),
      ("Bhadrapada_m", "Bhādrapada", r"(?<!Pūrva )(?<!Uttara )(?<!P\. )(?<!U\. )\bBhādrapada\b(?!ā)", r"\bbhadrapad(a)? (month|maas|shukla|krishna)|\bbhado\b"),
      ("Ashvina_m", "Āśvina", r"\bĀśvina\b|\bAshwin(?:a)? month", r"\bashwin (month|maas|navratri|shukla|krishna)|\bashvin month|\basvina\b"),
      ("Kartika_m", "Kārtika", r"\bKārtika\b|\bKartik\b", r"\bkartik\b|\bkartika\b"),
      ("Margashirsha", "Mārgaśīrṣa", r"Mārgaśīrṣa|Margashirsha|Mārgaśirṣa", r"\bmargashir|\bmargsh|\bagahan|\baghan\b"),
      ("Pausha", "Pauṣa", r"\bPauṣa\b|\bPausha\b", r"\bpaush|\bpausa\b"),
      ("Magha_m", "Māgha", r"\bMāgha\b", r"\bmagh\b|\bmagha (month|maas|shukla|krishna)"),
      ("Phalguna", "Phālguna", r"\bPhālguna\b|\bPhalguna\b", r"\bphalgun\b|\bphalguna\b|\bfagun"),
      ("Adhika", "Adhika / Mala-māsa", r"(?i:adhika[\s-]?(?:māsa|month|śrāvaṇa|maas)|mala[\s-]?māsa|puruṣottama[\s-]?māsa|\badhika\b)", r"\badhik|mal ?maas|mala ?masa|purushottam")]
for id_, n, nd, tr in MO:
    add("month", id_, n, "lunar month" if id_ != "Adhika" else "the extra month", nd, tr)

# ------------------------------------------------------------------ deities
DE = [("Shiva", "Śiva", "Mahādeva · Rudra · Śaṅkara", r"Śiva|Shiva|Mahādeva|\bRudra|Śaṅkara\b|Mahākāl|Jyotirliṅg|Śivaliṅga", r"\bshiv|\bsiva\b|mahadev|\brudra|jyotirling|mahakal"),
      ("Vishnu", "Viṣṇu", "Nārāyaṇa · Hari · Vāsudeva", r"Viṣṇu|Vishnu|Nārāyaṇa|Narayan|\bHari\b|Vāsudeva|Satyanārāyaṇa|Keśava", r"\bvishnu|\bnarayan|\bhari\b|vasudev|satyanarayan|\bkeshav"),
      ("Ganesha", "Gaṇeśa", "Gaṇapati · Vināyaka", r"Gaṇeś|Ganesh|Gaṇapati|Ganapati|Vināyak|Vinayak|Gaṇādhip", r"\bganesh|\bganapati|\bganpati|\bvinayak|\bganadhip"),
      ("Devi", "Devī / Durgā", "Bhagavatī · Pārvatī · Gaurī", r"Devī\b|Durgā|Durga\b|Bhagavatī|Pārvatī|Gaurī|Caṇḍī|Kātyāyanī|Navarātr|Śaktipīṭh|Ambā", r"\bdevi\b|\bdurga|\bbhagwati|\bparvati|\bgauri|\bchandi\b|katyayani|navratr|shaktipeeth|shakti peeth|\bamba\b"),
      ("Kali", "Kālī / Cāmuṇḍā", "Bhadrakālī · Mahāvidyās", r"Kālī|Kali\b(?![\s-]*Yuga)|Cāmuṇḍ|Bhadrakāl|Mahāvidyā|Pratyaṅgirā|Tārā\b", r"\bkali\b(?! ?yug)|chamund|bhadrakal|mahavidya|pratyangira"),
      ("Lakshmi", "Lakṣmī", "Śrī · Kamalā", r"Lakṣmī|Lakshmi|Śrī Sūkt|Śrī-sūkt|Shri Sukt|Śrī Yantra|Mahālakṣmī", r"\blakshmi|\blaxmi|shri sukt|sri sukt|shri yantra"),
      ("Sarasvati", "Sarasvatī", "Śāradā · Vāṇī", r"Sarasvat|Saraswat", r"\bsaraswat|\bsarasvat"),
      ("Hanuman", "Hanumān", "Āñjaneya · Māruti", r"Hanum|Āñjaney|Anjaney|Māruti|Bajaraṅg", r"\bhanum|anjaney|\bmaruti|bajrang"),
      ("Rama", "Rāma", "Sītā-pati · Raghunātha", r"\bRāma\b|\bRāma's|\bRam\b|Rāmāyaṇ|Sītā|Rāma-navamī|Rāma Rakṣā", r"\bram\b|\brama\b|\bshri ram|ramayan|\bsita\b|ram raksha|ramraksha"),
      ("Krishna", "Kṛṣṇa", "Gopāla · Govinda · Rādhā", r"Kṛṣṇa(?![\s-]*(?:pakṣa|Pratipadā|Dvitīyā|Tṛtīyā|Caturthī|Pañcamī|Ṣaṣṭhī|Saptamī|Aṣṭamī|Navamī|Daśamī|Ekādaśī|Dvādaśī|Trayodaśī|Caturdaśī|Amāvāsyā|half))|Krishna(?![\s-]*paksh)|Gopāla|Govinda|Rādhā|Santāna-gopāla", r"\bkrishna\b(?! paksh)|\bgopal|\bgovind|\bradha\b|santan gopal"),
      ("Bhairava", "Bhairava", "Kāla-bhairava", r"Bhairav", r"\bbhairav"),
      ("Skanda", "Skanda / Kārttikeya", "Subrahmaṇya · Murugan", r"Skanda|Kārttikey|Kartikey|Subrahmaṇy|Murugan|Kumāra", r"\bskanda|kartikey|subrahman|subramany|murugan"),
      ("Narasimha", "Narasiṃha", "", r"Narasiṃh|Narasimh|Nṛsiṃh", r"narasimh|narsimh|narsingh"),
      ("Gayatri", "Gāyatrī", "", r"Gāyatrī|Gayatri", r"\bgayatri"),
      ("Pitrs", "Ancestors (Pitṛs)", "śrāddha · tarpaṇa", r"(?i:ancestor|\bpitṛ|\bpitr\b|śrāddha|shraddha|pitṛ-doṣa)", r"\bancestor|\bpitr|\bshraddh|\bpitru"),
      ("Naga", "Nāgas (serpents)", "sarpa · Manasā", r"(?i:\bnāga|\bnaga\b|serpent|\bsnake|sarpa|manasā)", r"\bnaag|\bnaga\b|serpent|\bsnake|\bsarp")]
for id_, n, alt, nd, tr in DE:
    add("deity", id_, n, alt, nd, tr)

KINDS = [("planet", "Planets"), ("tithi", "Tithis"), ("nakshatra", "Nakṣatras"), ("weekday", "Weekdays"), ("sign", "Signs (rāśi)"),
         ("house", "Houses"), ("month", "Lunar months"), ("deity", "Deities")]

def match_note(text):
    f = fold(text); out = []
    for kind, id_, name, alt, (folded, nd), tr in E:
        if nd.search(f if folded else text): out.append(id_)
    return out

def match_tr(text):
    f = fold(text); out = []
    for kind, id_, name, alt, nd, tr in E:
        if tr is not None and tr.search(f): out.append(id_)
    return out
