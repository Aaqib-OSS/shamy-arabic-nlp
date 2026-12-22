"""Arabizi (Latin-script chat Arabic) to Arabic script.

Rule based, tuned for Egyptian/Levantine/Gulf chat. It is a baseline: Arabizi is
ambiguous (short vowels are not written), so a small lexicon of very common words
is applied first, then letter rules.
"""
import re

from .dialect import _has_arabic_letter
from .normalize import _check_text

# Digits used as letters
_DIGIT_MAP = {"2": "ء", "3": "ع", "4": "ش", "5": "خ", "6": "ط", "7": "ح", "8": "غ", "9": "ق"}
_DIGRAPHS = [  # longest first
    ("sh", "ش"), ("kh", "خ"), ("gh", "غ"), ("th", "ث"), ("dh", "ذ"), ("ch", "تش"),
    ("ee", "ي"), ("oo", "و"), ("aa", "ا"), ("ou", "و"), ("ei", "ي"), ("ai", "ي"), ("ay", "ي"),
    ("3'", "غ"), ("7'", "خ"), ("6'", "ظ"), ("9'", "ض"), ("2'", "ء"),
]
_LETTERS = {
    "b": "ب", "t": "ت", "g": "ج", "j": "ج", "d": "د", "r": "ر", "z": "ز", "s": "س",
    "f": "ف", "q": "ق", "k": "ك", "l": "ل", "m": "م", "n": "ن", "h": "ه", "w": "و",
    "y": "ي", "p": "ب", "v": "ف", "x": "خ", "c": "ك",
}
_VOWELS_INITIAL = {"a": "ا", "e": "ا", "i": "ا", "o": "ا", "u": "ا"}
_VOWELS_FINAL = {"a": "ا", "e": "ه", "i": "ي", "o": "و", "u": "و"}

LEXICON = {
    "ana": "انا",
    # Issue #439: apostrophe spellings where it stands for ayn, or initial hamza,
    # which the hamza letter rule below would get wrong. Source: the expected
    # spellings given in the issue (مع with, عرب Arab, أنا I, مؤمن believer).
    "ma'a": "مع", "'arab": "عرب", "'ana": "أنا", "mu'min": "مؤمن",
    # Issue #442: "2asl" is أصل (origin). The letter rules read s as س, and the emphatic ص
    # cannot be told from س by spelling alone. Source: the expected spelling given in the issue.
    "2asl": "أصل", "enta": "انت", "enty": "انتي", "inta": "انت", "inti": "انتي", "ya": "يا",
    "ahlan": "اهلا", "ahla": "اهلا", "marhaba": "مرحبا", "salam": "سلام", "shukran": "شكرا",
    "shokran": "شكرا", "habibi": "حبيبي", "habibti": "حبيبتي", "inshallah": "ان شاء الله",
    "insha2allah": "ان شاء الله", "inshaallah": "ان شاء الله", "mashallah": "ما شاء الله",
    "alhamdulillah": "الحمد لله", "el7amdulillah": "الحمد لله", "al7amdulillah": "الحمد لله",
    "el7amdulellah": "الحمد لله", "hamdella": "الحمد لله", "wallah": "والله", "wallahi": "والله", "yalla": "يلا",
    # Issue #363: "aiwa" is a spelling of Egyptian "aywa" (ايوه, "yes"). Source for the meaning:
    # Talk in Arabic, "How To Say Yes In Arabic (Egyptian Dialect)" (talkinarabic.com/egyptian/phrases/yes),
    # which gives aywa (أيوة) as the everyday Egyptian "yes". That page does not discuss the spelling "aiwa".
    "yala": "يلا", "ezayak": "ازيك", "ezzayak": "ازيك", "ezayek": "ازيك", "kifak": "كيفك",
    "kifek": "كيفك", "shlonak": "شلونك", "shlonek": "شلونك", "eh": "ايه", "ayh": "ايه", "saad": "سعد",
    "leh": "ليه", "ezay": "ازاي", "feen": "فين", "fen": "فين", "emta": "امتى", "ma3lesh": "معلش",
    "maaleesh": "معلش", "la2": "لا", "aywa": "ايوه", "aiwa": "ايوه", "tab3an": "طبعا",
    "kteer": "كتير", "kter": "كتير", "awi": "اوي", "awy": "اوي", "awiy": "اوي", "gedan": "جدا", "gdn": "جدا",
    "el": "ال", "fi": "في", "fe": "في", "min": "من", "ma3": "مع", "ala": "على", "3ala": "على", "wa": "و", "soad": "سعاد",
    "da": "ده", "dah": "ده", "di": "دي", "dy": "دي", "mesh": "مش", "msh": "مش", "bas": "بس",
    "kda": "كده", "keda": "كده", "ya3ni": "يعني", "ba2a": "بقى", "baa": "بقى",
    # Issue #385: Lexicon batch 6 — six everyday Egyptian words whose long vowels or emphatic
    # letters are mangled by the letter rules. Source: the standard Egyptian Arabic spellings
    # given in the issue (معلش, هي, انسى, صعبان, رخيص, فتة).
    "maalesh": "معلش", "hya": "هي", "ensa": "انسى", "so3ban": "صعبان", "rekhis": "رخيص", "fatta": "فتة",
    "kitab": "كتاب", "7abibi": "حبيبي", "7abibti": "حبيبتي", "7abeby": "حبيبي", "kebir": "كبير", "kabir": "كبير", "salah": "صلاح", "mohamed": "محمد", "muhammad": "محمد",
    # Issue #465: "mohammed" is the doubled-m variant of "mohamed"/"muhammad" (محمد); letter rules write موهمد (o -> و, h -> ه). Source: expected spelling in issue #465.
    "mohammed": "محمد",
    # Issue #298: lexicon batch 12 — six everyday Egyptian words. "tarabeza" keeps a long
    # vowel the letter rules drop, "shebbak" and "7ammam" lose their long a,
    # "mohandes" keeps the o the rules write as و, and "mostashfa" ends in ى that
    # no rule can choose. Source: the standard Egyptian spellings given in the issue
    # (ترابيزة, شباك, سلة, حمام, مهندس, مستشفى).
    "tarabeza": "ترابيزة", "shebbak": "شباك",
    "7ammam": "حمام", "mohandes": "مهندس", "mostashfa": "مستشفى",
    "ahmed": "احمد", "omar": "عمر", "ali": "علي",
    "allah": "الله", "rabbena": "ربنا", "sah": "صح", "sa7": "صح", "tamam": "تمام",
    # Issue #399: six everyday Egyptian words the letter rules misspell. Source: standard
    # Arabic/Egyptian spellings given in the issue (تعبان tired, جاية coming [f.],
    # مطعم restaurant, بتاع of/belonging to, تمام fine/ok, اخبار news).
    "t3ban": "تعبان", "gaya": "جاية", "mat3am": "مطعم", "bat3a": "بتاع", "tmam": "تمام", "a5bar": "اخبار",
    "mabrouk": "مبروك", "mabrook": "مبروك", "sabah": "صباح", "masa": "مساء", "masaa": "مساء", "el5eer": "الخير",
    "elkheir": "الخير", "elkhair": "الخير", "nour": "نور", "bokra": "بكرة", "bukra": "بكرة",
    "enharda": "النهاردة", "inaharda": "النهاردة", "lesa": "لسه", "ta3ala": "تعالى", "ta3al": "تعال","ta5asous": "تخصص",
    # Issue #357: Lexicon batch 32 — five everyday Arabic/Egyptian words whose qaf (2),
    # emphatic sad (s), or long vowels are mangled by the letter rules. Source: the
    # standard Arabic spellings given in the issue (قريب, ورقة, مقفول, عصير, تفاح).
    "2areb": "قريب", "wara2a": "ورقة", "ma2fool": "مقفول", "3asir": "عصير", "tofa7": "تفاح",
    # Issue #356: Lexicon batch 31 — six everyday Egyptian/MSA words whose doubled letters,
    # emphatic ta, qaf (2), or long vowels are mangled by the letter rules. Source: the
    # standard spellings given in the issue (سيارة car, شباك window, كرسي chair,
    # ترابيزة table, شنطة bag, قلم pen).
    "sayyara": "سيارة", "shebak": "شباك", "korsy": "كرسي", "trabeza": "ترابيزة",
    "shanta": "شنطة", "2alam": "قلم",

    # Egyptian words the letter rules get wrong: 2 for qaf, and nouns ending in -a
    # that are written with ta marbuta.
    "3ayez": "عايز", "3ayza": "عايزة", "3ayz": "عايز", "3ayzin": "عايزين", "3ayezin": "عايزين",
    "3awez": "عاوز", "3awza": "عاوزة", "3awzin": "عاوزين",
    # Issue #372: six everyday Egyptian words. Spellings are the standard Arabic forms of the
    # Egyptian words (ممكن, لازم, لسه, جامد, صحبة, زهقان); the letter rules cannot tell the
    # long alef, the qaf written as 2, or the ta marbuta apart.
    "mumkin": "ممكن", "lezim": "لازم", "lessa": "لسه", "gamed": "جامد", "so7ba": "صحبة", "zah2an": "زهقان",
    "a2ol": "اقول", "a2olak": "اقولك", "a2olk": "اقولك", "a2olo": "اقوله", "a2olha": "اقولها",
    "7aga": "حاجة", "7agat": "حاجات", "7agteen": "حاجتين",
    "3ashan": "عشان", "3ala4an": "عشان", "ma3a": "مع", "ma3aya": "معايا", "ma3ak": "معاك", "estethmar": "استثمار", "ta3weed": "تعويض",
    "hona": "هنا", "hena": "هنا", "hayda": "هيدا", "bara": "برا", "gowa": "جوه",
    # Issue #386: Lexicon batch 7 — six everyday Egyptian words whose long vowels or emphatic
    # letters are dropped by the letter rules. Source: the standard Egyptian Arabic spellings
    # given in the issue (داخل, تعبان, شمال, صعب, ساخن, قدام).
    "dakhel": "داخل", "ta3ban": "تعبان", "shemal": "شمال", "sa3b": "صعب", "sakhn": "ساخن", "qaddam": "قدام",
    "awwy": "اوي", "khales": "خالص",
    # Issue #387: Lexicon batch 8 — four everyday Egyptian words whose glottal stop or long
    # alef is mangled by the letter rules. Source: the standard Egyptian Arabic spellings
    # given in the issue (انا, جاي, جامدة, هناك).
    "2ana": "انا", "gai": "جاي", "gamda": "جامدة", "hnak": "هناك",
    # pronouns, common verbs and nouns the letter rules mangle
    "howa": "هو", "howwa": "هو", "heya": "هي", "heia": "هي", "homa": "هم", "hom": "هم",
    # Issue #376: Cairo, and the common words fahem (understands), rayeh (going) and shoghl
    # (work). Source: the expected spellings given in the issue (القاهرة, فاهم, رايح, شغل).
    # The letter rules turned the q into ق with no alef, the h into ه, and the gh into غ.
    "qahera": "القاهرة", "el qahera": "القاهرة", "fahem": "فاهم", "rayeh": "رايح",
    "shoghl": "شغل",
    "e7na": "احنا", "ehna": "احنا", "2ahwa": "قهوة", "2alb": "قلب", "2alby": "قلبي",
    "raye7": "رايح", "ray7": "رايح", "rayha": "رايحة", "gay": "جاي", "gayya": "جاية",
    "y2ol": "يقول", "t2ol": "تقول", "n2ol": "نقول", "2ol": "قول", "2olt": "قلت",
    "by2ol": "بيقول", "bet2ol": "بتقول",
    "7ob": "حب", "7obi": "حبي", "7obak": "حبك",
    # Issue #401: six everyday Egyptian words the letter rules misspell. Source: standard
    # Arabic/Egyptian spellings given in the issue (فاضي free/empty, احساس feeling,
    # ناقص missing, حلاوة sweetness, ساعد help, نظرة glance).
    "fadi": "فاضي", "e7sas": "احساس", "na2es": "ناقص", "7alawa": "حلاوة", "sa3ed": "ساعد", "nazra": "نظرة",
    # Lexicon batch 23
    "7ara": "حارة", "gayy": "جاي", "fahma": "فاهمة", "ma3akom": "معاكم",
    "sagheer": "صغير", "batal": "بطل",
    # Lexicon batch 24
    "sa2l": "سأل", "el3esha": "العشا", "sa3edny": "ساعدني", "elqahera": "القاهرة",
    "so2al": "سؤال", "3esha": "عشا",
    # Lexicon batch 21
    "ma3ana": "معانا", "3arfa": "عارفة", "kalam": "كلام", "7asel": "حاصل",
    "nayem": "نايم", "rayi7": "رايح",
    # Lexicon batch 22
    "7ader": "حاضر", "ze3lan": "زعلان", "gam3a": "جامعة", "shar3": "شارع",
    "3ayzeen": "عايزين",
    # 4 is sh (see _DIGIT_MAP); these need the long vowel or tanwin the letter rules omit
    "m4": "مش", "4ams": "شمس", "4okran": "شكراً", "4ab": "شاب",
    # Everyday Egyptian/MSA Arabizi spellings (issue #374; 2 -> ق, 3 -> ع, vowel elision)
    "2areeb": "قريب", "2awi": "قوي", "mo3allem": "معلم", "3afwan": "عفوا", "3azeem": "عظيم",
    "4waya": "شوية", "4wayya": "شوية",
    # Lexicon batch 27
    "mo7tram": "محترم", "kebdet": "كبدة", "el7amdolellah": "الحمدلله", "3a4an": "عشان",
    "2a7mar": "أحمر", "fo2": "فوق",
    # Lexicon batch 26
    "beta3t": "بتاعت", "ma4oftsh": "ماشفتش", "fo2eer": "فقير", "tab2a": "طبقة", "ta2reban": "تقريبا", "ba2olak": "بقولك",
    "iskandariya": "اسكندرية",
    "gay3an": "جعان", "wi7sha": "وحشة",
    # Issue #245: Egyptian qaf-word corrections.
    # Source: Egyptian Arabic dictionary spelling for قديم (old).
    "2adeem": "قديم",
    # Source: Egyptian Arabic dictionary spelling for وقت (time).
    "wa2t": "وقت",
    # Source: Loai's published "Ah ya sho2" transliteration uses sho2 for شوق.
    "sho2": "شوق",
    # Source: Learn Egyptian, Lesson 44 lists قوي as 2awy (very).
    "2awy": "قوي",
    # Source: Spiro dictionary gives qadar (قدر); 2 follows the issue's qaf convention.
    "2adar": "قدر",
    # Source: Learn Egyptian, Lesson 47 lists قبل as 2abl (before).
    "2abl": "قبل",

    # Issue #246: Common Egyptian Arabizi words.
    # Source: Expected Arabic spellings provided in issue #246.
    "3arf": "عارف",
    "3aref": "عارف",
    "saba7": "صباح",
    "3amel": "عامل",

    # Issue #258: Egyptian "also". Source: Talk in Arabic, "How to say also and too in
    # Egyptian Arabic" (talkinarabic.com/egyptian/grammar/also/), which uses برضو.
    "bardo": "برضو",
    # Issue #394: everyday Egyptian number words and currency ("pound"). Source: standard
    # Egyptian Arabic spellings given in the issue (تلاتة three, ستة six, تمانية eight,
    # مية hundred, جنيه Egyptian pound).
    "talata": "تلاتة",
    "setta": "ستة",
    "tamanya": "تمانية",
    "miyya": "مية",
    "gineh": "جنيه",
    # Issue #462: Lexicon batch 42 — money and shopping words.
    "geneh": "جنيه",
    "5asm": "خصم",
    "mizan": "ميزان",
    "bae3": "بائع",
    "tagara": "تجارة",
    "fatora": "فاتورة",
    # Issue #373: Lexicon batch 4 — everyday Egyptian/MSA words whose long vowels or hamza
    # are dropped by the letter rules. Source: the standard Arabic and Egyptian spellings
    # given in the issue (احلى, رائع, ساعة, واحد, دلوقتي).
    "a7la": "احلى", "ra2i3": "رائع", "sa3a": "ساعة", "wa7ed": "واحد", "delwa2ty": "دلوقتي",
    # Issue #297: everyday feeling words. The letter rules drop the long alef of -an endings.
    # Spellings are the standard Arabic forms of these words (za3lan = angry, farhan = happy,
    # 3atshan = thirsty, ga3an = hungry, na3san = sleepy, mabsoot = happy/glad).
    "za3lan": "زعلان", "farhan": "فرحان", "3atshan": "عطشان",
    "ga3an": "جعان", "na3san": "نعسان", "mabsoot": "مبسوط",
    # Issue #404: Lexicon batch 33 — household and travel words. The letter rules spell them one
    # letter at a time, which loses the doubled consonant and the long vowel these words carry
    # (matba5 gives متبخ, not مطبخ). Source: native Egyptian usage. Written form and meaning:
    # مطبخ kitchen, تلاجة fridge, غسالة washing machine, محطة station, تذكرة ticket, فستان dress.
    # Two sentences as they are said: «اشتريت تذكرة القطر من المحطة» (I bought the train ticket
    # from the station) and «الفستان في الدولاب، والأكل في المطبخ» (the dress is in the wardrobe,
    # and the food is in the kitchen).
    "matba5": "مطبخ", "talaga": "تلاجة", "ghassala": "غسالة",
    "mahatta": "محطة", "tazkara": "تذكرة", "fostan": "فستان",
    # Issue #288: common Arabizi spellings of religious phrases. The letter rules turn the
    # doubled l and the 2 in these words into broken letters. Spellings and expected forms
    # are the standard Arabic ones given in the issue.
    "inshalla": "ان شاء الله", "enshalla": "ان شاء الله", "enshallah": "ان شاء الله",
    "mashalla": "ما شاء الله", "masha2allah": "ما شاء الله", "subhanallah": "سبحان الله",
    "walahi": "والله", "wallahy": "والله", "yarab": "يا رب", "elhamdulella": "الحمد لله",
    # Issue #364: the same formula written with 7 for ح, and with the two words apart. The
    # joined spelling "subhanallah" came in with #288. Source: the standard written form
    # سبحان الله, the spelling the issue gives for the phrase.
    "sub7anallah": "سبحان الله", "sub7an allah": "سبحان الله", "subhan allah": "سبحان الله",
    # Issue #239: "bismillah". Source: the standard written form of the formula بسم الله
    # (the basmala that opens the Quran), which is the spelling used for this phrase.
    "bismillah": "بسم الله",
    # Issue #366: the title of address (professor, or Mr. before a name). Source: the standard
    # Arabic spelling أستاذ, written here without the hamza as in the other entries. The
    # letter rules turn the final -az into ز, so these need entries.
    "ustaz": "استاذ", "ostaz": "استاذ",
    # Lexicon batch 3
    "3shan": "عشان", "khalas": "خلاص", "ezzay": "ازاي", "ta7iya": "تحية", "salama": "سلامة", "sha3er": "شاعر",
    # Issue #290: holiday and wish words. Source: the standard Arabic spellings of these
    # greetings (كل سنة وانت طيب, رمضان كريم, حمدلله على السلامة, تحياتي), as given in the issue.
    # Phrase keys (with a space) are matched as whole phrases before word conversion.
    "kol": "كل", "sana": "سنة", "tayeb": "طيب", "ramadan": "رمضان", "ta7iyati": "تحياتي",
    "ramadan kareem": "رمضان كريم", "el salama": "السلامة",
    # Issue #257: Egyptian "how". Source: the same word as the existing ezay and ezzay
    # entries (ازاي), which the issue gives as the expected spelling of this variant.
    "azay": "ازاي",
    # Issue #235: the accusative (-an) forms of two greeting/thanks words. Source: the standard
    # Arabic phrases أهلاً وسهلاً and شكراً جزيلاً, where these words take the ا ending. The letter
    # rules write the final -an as ن, which is wrong here. Do not generalise to a -an rule.
    "sahlan": "سهلا", "jazilan": "جزيلا",
    # Issue #375: everyday greeting phrases. Source: the standard Arabic greetings صباح الخير,
    # مساء الخير and تصبح على خير, as given in the issue. The letter rules split the el article
    # and turn the 2 and 5 digits into broken letters.
    "sabah el kheir": "صباح الخير", "masa2 el kheir": "مساء الخير",
    "tesbah 3ala 5er": "تصبح على خير",
    # Issue #243: "3arabiyya" and "3arabiya" mean عربية (Arabic). Source: the expected
    # spelling given in the issue. The letter rules turned the doubled yy and final a into
    # extra ي and ي-ة letters.
    "3arabiyya": "عربية", "3arabiya": "عربية",
    # Issue #354: common food and animal words. Source: the standard Arabic spellings given
    # in the issue (رز rice, سكر sugar, قطة cat, سمك fish, سلطة salad, برتقال orange).
    "roz": "رز", "sokkar": "سكر", "qotta": "قطة", "sammak": "سمك", "salata": "سلطة",
    "borto2al": "برتقال",
    # Lexicon batch 30: everyday feeling and state words. Source: the expected spellings
    # given in issue #355 (standard Arabic forms: تعبانة, جعان, كسلان, مبسوط, زعلان, ممكن).
    # The letter rules drop the long alef of -an endings and turn the 3 and the ma- prefix
    # into broken letters.
    "ta3bana": "تعبانة", "ge3an": "جعان", "kasalan": "كسلان", "mabsout": "مبسوط",
    "z3lan": "زعلان", "momken": "ممكن",
    # Issue #367: "kitaab" (book) and "fatoora" (invoice) spell a long vowel by doubling
    # it. Source: the expected spellings given in the issue (كتاب, فاتورة). The letter
    # rules read the i and the oo as ي and و, so the long alef these two words carry is
    # lost.
    "kitaab": "كتاب", "fatoora": "فاتورة",
    # Issue #410 (Lexicon batch 35): everyday words the letter rules get wrong. Source: the
    # standard Arabic spellings given in the issue (باب door, دولاب wardrobe, طفل child,
    # وزارة ministry, مهندس engineer, كويس good). mohandis is a second spelling of mohandes.
    "bab": "باب", "dolab": "دولاب", "tefl": "طفل", "wezara": "وزارة",
    "mohandis": "مهندس", "kwayyes": "كويس",
    # Issue #365: the country name Egypt. Source: the standard Arabic spelling مصر, as given
    # in the issue. The letter rules write s as س, so the spellings without a 9 marker
    # gave مسر and ميسر.
    "masr": "مصر", "misr": "مصر",
    # Issue #395: everyday Egyptian words the letter rules get wrong. Source: the standard
    # Arabic spellings given in the issue (صحيح, ساعات, شوكولاتة, مخ, كوباية). The letter
    # rules mis-spell the doubled vowels and the final -a of these words, and the ee of sa7eeh.
    "sa7eeh": "صحيح", "sa3at": "ساعات", "shokolata": "شوكولاتة", "mo5": "مخ",
    # Issue #444: x is the common chat spelling of خ, and the letter rules cannot spell the
    # long alif in خلاص or the final مخ, so these two carry the spelling a reader expects.
    "xalas": "خلاص", "mux": "مخ",
    "kobbaya": "كوباية",
    # Issue #402 (Lexicon batch 9): Egyptian place names and "streets". Source: the standard
    # Arabic spellings given in the issue (أسوان Aswan, أسيوط Asyut, طنطا Tanta,
    # المنصورة Mansoura, الإسكندرية Alexandria, شوارع streets).
    "aswan": "أسوان", "asyut": "أسيوط", "tanta": "طنطا", "mansoura": "المنصورة",
    "alexandria": "الإسكندرية", "shaware3": "شوارع",
    # Issue #409 (Lexicon batch 34): everyday places and things. Source: the Arabic
    # spellings are entries in Hans Wehr, A Dictionary of Modern Written Arabic (برتقال,
    # مطبخ, معرض, صيدلية, طريق, شارع). The 2 is ق in taree2 and the 3 is ع in share3;
    # the letter rules mis-read both.
    "bortogal": "برتقال", "matbakh": "مطبخ", "ma3rad": "معرض",
    "saydaliya": "صيدلية", "taree2": "طريق", "share3": "شارع",
    # Issue #413: a word-initial 2 reads as hamza by default, so these six words are listed
    # with their qaf reading. Source: the standard Arabic spellings given in the issue
    # (قال said, قصر palace, قانون law, قرض loan, قلبك your heart, قديم old).
    "2al": "قال", "2asr": "قصر", "2anon": "قانون", "2erd": "قرض",
    "2albak": "قلبك", "2adim": "قديم",
    # Issue #448 (Lexicon batch 36): time and study words whose qaf, long alef or
    # taa marbuta the letter rules mangle. Source: the standard Arabic spellings given
    # in the issue (مستقبل future, عصر age, أجازة holiday, تربية upbringing,
    # مشكلة problem, مراكز centres).
    "mosta2bal": "مستقبل", "3asr": "عصر", "agaza": "أجازة",
    "tarbiya": "تربية", "moshkela": "مشكلة", "marakiz": "مراكز",
    # Issue #450 (Lexicon batch 37): everyday words whose qaf (2), long alef, emphatic
    # sad, or interdental letters are mangled by the letter rules. Source: the standard
    # Arabic spellings given in the issue (دقيقة minute, حادثة accident, حزام belt,
    # تلامذة pupils, مصنع factory, ذوق taste).
    "da2i2a": "دقيقة", "7adsa": "حادثة", "7ezam": "حزام",
    "talamza": "تلامذة", "masna3": "مصنع", "do2": "ذوق",
    # Issue #451 (Lexicon batch 38): everyday food and eating words whose emphatic ta,
    # long alef, final alef, or short vowel are mangled by the letter rules. Source: the
    # standard Egyptian/Arabic spellings (فطير pie/pastry, طعمية falafel, فطار breakfast,
    # عشا dinner, غدا lunch, خبز bread).
    "feteer": "فطير", "ta3meya": "طعمية", "fetar": "فطار",
    "3asha": "عشا", "ghada": "غدا", "5obz": "خبز",
    # Common words (#108)
    "ketab": "كتاب", "mashi": "ماشي", "kaman": "كمان", "shabab": "شباب",
    # Lexicon batch 25
    "7amam": "حمام", "3am": "عام", "m3ak": "معاك", "el7ob": "الحب", "sa7ba": "صحبة", "elsa3a": "الساعة",
    # Lexicon batch 18
    "odam": "قدام", "fasolia": "فاصوليا", "ba3den": "بعدين",
    "lazem": "لازم", "dilwa2ty": "دلوقتي",
    # Lexicon batch 19
    "beta3": "بتاع", "noss": "نص", "ma3ya": "معايا",
    "tany": "تاني", "kolo": "كله", "shay": "شاي",
    # Lexicon batch 20
    "sa7be": "صاحبي", "mashy": "ماشي", "tele3": "طلع",
    "nazel": "نازل", "5od": "خد", "ghaly": "غالي",
    # Lexicon batch 13
     "mama": "ماما", "baba": "بابا", "3ammo": "عمو", "teta": "تيتة",
     "mo3alem": "معلم",
    # Lexicon batch 14
     "shari3": "شارع", "midan": "ميدان", "meshwar": "مشوار", "matar": "مطار", "ghorfa": "غرفة",
     "barra": "برة",
    # Lexicon batch 15
     "cinema": "سينما", "sha3'al": "شغال", "a2al": "أقل", "nadeef": "نظيف",
     "so3'ayar": "صغير",
    # Lexicon batch 16
     "tawil": "طويل", "rakhees": "رخيص", "ghali": "غالي", "bared": "بارد", "henak": "هناك",
     "ta2reeban": "تقريبا",
    # Lexicon batch 17
     "mish": "مش", "izzay": "ازاي", "eih": "ايه", "ro7t": "رحت", "shoft": "شفت",
     "batates": "بطاطس",
    # README converter examples (issue #430). Source: Hans Wehr, A Dictionary of Modern Written
    # Arabic, entries خلص ("to finish") and غالٍ ("expensive"). The letter rules get these wrong
    # (5 -> خ then "alas" -> لس; 8 -> غ then "ali" -> لي with no long vowel).
    "5alas": "خلص", "8ali": "غالي",
    # Lexicon batch 41 (issue #435). Source: standard MSA spellings as listed in Hans Wehr,
    # A Dictionary of Modern Written Arabic (دماغ "brain", سنان "spearhead/tooth", رقبة "neck",
    # بطن "belly", طبيب "doctor", حمى "fever").
    # The letter rules get these wrong (e.g. 7 -> ح then "omma" -> وممة; 2 -> ء not ق).
    "demagh": "دماغ", "senan": "سنان", "ra2aba": "رقبة",
    "batn": "بطن", "tabeeb": "طبيب", "7omma": "حمى",
    # Lexicon batch 40 (issue #453). Source: standard MSA spellings as listed in Hans Wehr,
    # A Dictionary of Modern Written Arabic (جامعة "university", طالب "student", امتحان "exam",
    # شغل "work", موظف "employee", رئيس "boss/head"). The letter rules get these wrong
    # (e.g. jama3a -> جمعة, shughl -> شوغل, rayes -> ريس).
    "jama3a": "جامعة", "talib": "طالب", "emte7an": "امتحان",
    "shughl": "شغل", "muwazzaf": "موظف", "rayes": "رئيس",
    # Lexicon batch 43 (issue #454). Source: the expected spellings given in the issue
    # (دكتور doctor, تليفون telephone, موبايل mobile, مدير manager, حساب account,
    # امبارح yesterday). The letter rules drop the long vowels (doktor -> دوكتور,
    # 7esab -> حسب) and read the 7 of embare7 as ح without the alef.
    "doktor": "دكتور", "telefon": "تليفون", "mobile": "موبايل",
    "modeer": "مدير", "7esab": "حساب", "embare7": "امبارح",
    # Issue #353 (Lexicon batch 28): everyday words whose long alef, emphatic sad, or doubled
    # letters the letter rules drop (mesafer -> مسفر, 3asfour -> عسفور, bahr -> بهر). Source: the
    # standard Arabic spellings given in the issue (مسافر traveller, عصفور bird, شغال working,
    # بحر sea, راجل man, شاطر clever).
    "mesafer": "مسافر", "3asfour": "عصفور", "shaghal": "شغال",
    "bahr": "بحر", "rageel": "راجل", "shater": "شاطر",
}

# Multi-word LEXICON keys. They are replaced before the text is split into tokens, so the
# word rules cannot change them first. A phrase is not matched inside a URL, handle or
# email address, or inside a longer word.
_PHRASE_RE = re.compile(
    r"(?<![A-Za-z0-9'@#_./:-])("
    + "|".join(re.escape(p) for p in sorted((k for k in LEXICON if " " in k), key=len, reverse=True))
    + r")(?![A-Za-z0-9'_/])",
    re.I,
)

# A standalone el or al followed by a word with a letter in it ("el bent", "el 2alb").
# The space is removed so the letter rules read the article as the ال prefix of the word.
# A number, URL, handle or email after the article is left alone.
_ARTICLE_SPACE_RE = re.compile(
    r"(?<![A-Za-z0-9'@#_./:-])((?:el|al)(?:[ \t]+|-))"
    r"(?=[A-Za-z0-9']*[A-Za-z][A-Za-z0-9']*(?![A-Za-z0-9'_@/]|\.[A-Za-z0-9]|:/))",
    re.I,
)

# Words ending in -a that keep a plain alef (adverbs and particles, not nouns).
_KEEP_FINAL_A = {"hona", "hena", "bara", "gowa", "wara", "fo2", "ta7t"}

_TOKEN = re.compile(r"[A-Za-z0-9']+")
# Tokens starting with @ or # are usernames or hashtags. They must pass through
# unchanged: converting their letters would break the mention or tag where the text
# was typed.
_HANDLE = r"[@#][A-Za-z0-9_]+"
_TOKEN_OR_HANDLE = re.compile(_HANDLE + "|[A-Za-z0-9']+")
# Match links and common email addresses before words, handles or punctuation.
# URL queries and fragments may contain literal commas and question marks.
_URL = r'(?i:https?://|www\.)[^\s<>"،؟]+'
_EMAIL = (
    r"(?<![A-Za-z0-9_.%+'@-])"
    r"[A-Za-z0-9_%+'-]+(?:\.[A-Za-z0-9_%+'-]+)*@"
    r"(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+"
    r"[A-Za-z]{2,}(?![A-Za-z0-9_-])"
)
_CONVERSION_TOKEN = re.compile(
    r"(?P<url>" + _URL + r")|(?P<email>" + _EMAIL + r")|"
    + _HANDLE + r"|[A-Za-z0-9']+|[?,]"
)
_PREFIX_AL = re.compile(r"^(el|al)(?=[a-z0-9']{2,})", re.I)
# Spellings that Arabizi does not use but ordinary English does: "ph", "ck", and vowel pairs
# other than the ones in _DIGRAPHS (ee oo aa ou ei ai ay). If the part after el/al contains
# one, the word is treated as English and the article is not split off. This is a spelling
# heuristic, not a word list, so some English words (e.g. "alert") are still read as Arabizi.
_ARABIZI_VOWEL_PAIRS = {"ee", "oo", "aa", "ou", "ei", "ai", "ay"}


# Issue #21: whole words that are ordinary English, not Arabizi. The letter rules read an
# initial vowel as alef and a following l as lam, so "elephant" comes out as "البهنت" even
# when the article is not split off. These words are left as typed instead. A spelling
# heuristic cannot do this, because the English output is identical to the converted one.
_ENGLISH_WORDS = frozenset("""
    alarm alert alcohol algebra alien almost already also alternative always
    album almond alphabet election electric elegance element elephant eleven else
    box boxes text texts next max mix six fix exit extra example exact exactly
    complex index xbox taxi tax linux proxy xml express export
""".split())
# Issue #473: with x mapped to خ, English words carrying an x came out Arabic (text -> تخت,
# next -> نخت). They are ordinary English, so they are left as typed like the words above;
# an Arabizi word with an x still converts, because the letter rule runs before this check.


def _looks_english(rest: str) -> bool:
    if "ph" in rest or "ck" in rest:
        return True
    # overlapping lookahead: findall alone would skip "ua" inside "oua"
    for pair in re.findall(r"(?=([aeiou]{2}))", rest):
        if pair not in _ARABIZI_VOWEL_PAIRS:
            return True
    return False


def _convert_word(w: str) -> str:
    lw = w.lower()
    if lw in LEXICON:
        return LEXICON[lw]
    # Issue #21: a common English word keeps its spelling; converting it would only look
    # like an Arabic word that starts with the article.
    if lw in _ENGLISH_WORDS:
        return w
    # definite article
    m = _PREFIX_AL.match(lw)
    if m and not _looks_english(lw[m.end():]):
        rest = lw[m.end():]
        return "ال" + _convert_word(rest)
    out = []
    i, n = 0, len(lw)
    while i < n:
        for dg, ar in _DIGRAPHS:
            if lw.startswith(dg, i):
                out.append(ar); i += len(dg); break
        else:
            c = lw[i]
            if c in _DIGIT_MAP:
                if c == "2" and i == 0:
                    # Issue #442: a bare hamza cannot begin an Arabic word, so a
                    # word-initial 2 takes the alef seat (2akl -> أكل). Words where
                    # it stands for qaf are LEXICON entries (issue #413).
                    out.append("أ")
                else:
                    out.append(_DIGIT_MAP[c])
            elif c in _LETTERS:
                # Issue #465: a doubled Latin consonant represents Arabic shadda
                # gemination and writes one Arabic letter (sekka -> سكة, 7agg -> حج),
                # except the two-lam divine suffix -llah (7amdellah -> حمدلله).
                keep_llah = (
                    c == "l"
                    and i > 0
                    and lw[i - 1] == "l"
                    and i == n - 3
                    and lw.endswith(("allah", "ellah", "illah", "ollah", "ullah"))
                )
                if i > 0 and lw[i - 1] == c and not keep_llah:
                    i += 1
                    continue
                out.append(_LETTERS[c])
            elif c in "aeiou":
                if i == 0:
                    out.append(_VOWELS_INITIAL[c])
                elif i == n - 1:
                    if c == "a" and n >= 4 and lw not in _KEEP_FINAL_A:
                        out.append("ة")  # word-final -a is usually ta marbuta (madrasa -> مدرسة)
                    else:
                        out.append(_VOWELS_FINAL[c])
                elif c in "ou" and out and out[-1] != "و":
                    out.append("و")      # long o/u is usually written
                elif c == "i" and i + 1 < n and out and out[-1] != "ي":
                    out.append("ي")      # medial i is often a long vowel in chat spelling
                # short a/e inside a word: omitted (not written in Arabic)
            elif c == "'":
                # Issue #439 / #464: an apostrophe is a hamza. Consecutive
                # apostrophes collapse to one hamza. When preceded by a vowel,
                # that vowel sets the seat (a -> أ, u/o -> ؤ, i/e -> ئ) so
                # opposing vowels around it resolve to the preceding vowel.
                # After a consonant, a medial apostrophe uses the following vowel
                # (or defaults to أ between two consonants, never a bare ء inside
                # a word); only word-final after a consonant stands alone (شيء).
                if i > 0 and lw[i - 1] == "'":
                    i += 1
                    continue
                prev = lw[i - 1] if i > 0 else ""
                k = i + 1
                while k < n and lw[k] == "'":
                    k += 1
                nxt = lw[k] if k < n else ""
                if not prev:
                    if nxt in ("a", "e", "i", "o", "u"):
                        out.append("أ")
                    # a lone apostrophe, or one before a consonant, is dropped
                elif prev in ("u", "o"):
                    if out and out[-1] == "و":
                        out.pop()
                    out.append("ؤ")
                elif prev in ("i", "e"):
                    if out and out[-1] == "ي":
                        out.pop()
                    out.append("ئ")
                elif prev == "a":
                    out.append("أ")
                elif nxt:
                    if nxt in ("u", "o"):
                        out.append("ؤ")
                    elif nxt in ("i", "e"):
                        out.append("ئ")
                    else:
                        out.append("أ")
                else:
                    out.append("ء")
            i += 1
    return "".join(out)


def is_arabizi(text: str) -> bool:
    """True if at least one in four tokens looks like Latin-script Arabic.

    A token counts when it is a known lexicon word, or has at least three
    letters and an Arabizi digit next to a letter. A digit with an apostrophe
    before the letter (``3'areeb``, ``6'ahr``, ``9'aif``) also counts, since
    3', 6', 9' and 7' are the letters غ ظ ض خ. Empty text and any text
    containing Arabic-script letters return ``False``.
    """
    _check_text(text, "is_arabizi")
    toks = [t.lower() for t in _TOKEN.findall(text)]
    if not toks or _has_arabic_letter(text):
        return False
    hits = sum(
        1
        for t in toks
        if t in LEXICON
        or (
            sum(c.isalpha() for c in t) >= 3
            and re.search(r"[a-z][2356789]|[2356789]'?[a-z]", t)
        )
    )
    return hits / len(toks) >= 0.25


def arabizi_to_arabic(text: str) -> str:
    """Convert Arabizi words to Arabic script, preserving spaces and Arabic text.

    Numbers, mentions, hashtags, HTTP(S)/www links and common email addresses
    stay unchanged. Outside links, commas and question marks become Arabic
    punctuation. A trailing comma or question mark on a URL without a query
    or fragment is treated as sentence punctuation.
    """
    _check_text(text, "arabizi_to_arabic")
    text = _PHRASE_RE.sub(lambda m: LEXICON[m.group(1).lower()], text)
    text = _ARTICLE_SPACE_RE.sub(lambda m: m.group(1).rstrip(" \t-"), text)
    if not _TOKEN_OR_HANDLE.search(text):
        return text

    def repl(m):
        tok = m.group(0)
        if m.lastgroup == "url":
            bare = tok.rstrip(",?")
            if "?" not in bare and "#" not in bare:
                return bare + tok[len(bare):].replace("?", "؟").replace(",", "،")
            return tok
        if m.lastgroup == "email" or tok[0] in "@#" or tok.isdigit():
            return tok
        if tok == "?":
            return "؟"
        if tok == ",":
            before = text[m.start() - 1 : m.start()]
            after = text[m.end() : m.end() + 1]
            if before.isdigit() and after.isdigit():
                return ","
            return "،"
        return _convert_word(tok)

    return _CONVERSION_TOKEN.sub(repl, text)
