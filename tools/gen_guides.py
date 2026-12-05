"""Build the Hebrew guides at hebrew-with-mor.com/guides/ from tools/guides_*.py.

    python3 tools/gen_guides.py

Edit the content files and run this again; never edit the generated HTML by hand.
Every guide shows "Updated <REVIEWED>" at the top. The monthly check reads every
guide, corrects what needs correcting, and sets REVIEWED to the day of the check,
so all guides always show a recent date (Mor, 14 Nov 2026).

Content rules (Mor): natural, everyday spoken Hebrew; spoken-style
transliteration (katavtem, chipasta), with צ written ts (ets, ba'arets); no meat, fish or dairy in examples, and
nothing against the Dhamma (no alcohol, killing, stealing, lying or harsh speech).
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from guides_1 import GUIDES as G1  # noqa: E402
from guides_2 import GUIDES as G2  # noqa: E402
from guides_3 import GUIDES as G3  # noqa: E402
from guides_4 import GUIDES as G4  # noqa: E402
from guides_5 import GUIDES as G5  # noqa: E402

GUIDES = G1 + G2 + G3 + G4 + G5

REVIEWED = "2026-12-05"
PUBLISHED = "2026-11-14"
SITE = "https://www.hebrew-with-mor.com"
APP = "https://practice.hebrew-with-mor.com/?utm_source=guides&utm_medium=guide-card"

GROUPS = [
    ("start", "Getting started"),
    ("read", "Reading and writing"),
    ("grammar", "Grammar, step by step"),
    ("words", "Words and phrases"),
    ("practice", "Practice reading (Hebrew and English)"),
    ("situation", "Hebrew for your situation"),
    ("learn", "How to learn"),
]

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def nice_date(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


# ---------- text helpers ----------
HE = re.compile(r"[֐-׿][֐-׿׳״'\"־]*(?:[  \-־][֐-׿][֐-׿׳״'\"־]*)*")
SHORT = {"a", "an", "the", "to", "of", "in", "on", "at", "by", "or", "as", "is", "I", "if", "so", "and",
         "for", "with", "it", "be", "no", "not", "but", "you", "your", "its", "my", "A", "The", "In", "To",
         "On", "At", "If", "So", "For", "With", "It", "No", "Not", "But", "You", "Your", "My", "And", "Or", "As"}


def glue(t, limit=18):
    """Keep lines from ending on short words, and never leave one word alone on the
    last line, without making any unbreakable chunk longer than `limit` characters."""
    words = t.split(" ")
    if len(words) < 2:
        return t
    groups = [[words[0]]]
    for i in range(1, len(words)):
        g = groups[-1]
        prev = words[i - 1]
        length = sum(len(x) + 1 for x in g) + len(words[i])
        last = i == len(words) - 1
        if (prev in SHORT or last) and length <= limit:
            g.append(words[i])
        elif last and len(g) > 1 and len(g[-1]) + 1 + len(words[i]) <= limit + 8:
            groups.append([g.pop(), words[i]])  # never leave the last word alone
        elif last and len(prev) + 1 + len(words[i]) <= limit + 8:
            g.append(words[i])
        else:
            groups.append([words[i]])
    return " ".join("\u00a0".join(g) for g in groups)


def inline(t, do_glue=True):
    """Plain text -> HTML: *bold*, [link](url), Hebrew runs wrapped for RTL and the Hebrew font."""
    if do_glue:
        t = glue(t)
    links = []

    def keep_link(m):
        links.append((m.group(1), m.group(2)))
        return f"\x00{len(links) - 1}\x00"
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", keep_link, t)
    t = html.escape(t, quote=False)
    t = re.sub(r"\*([^*]+)\*", r"<b>\1</b>", t)
    t = HE.sub(lambda m: f'<span class="he" lang="he" dir="rtl">{m.group(0)}</span>', t)

    def put_link(m):
        txt, url = links[int(m.group(1))]
        ext = url.startswith("http")
        attrs = ' target="_blank" rel="noopener"' if ext and "hebrew-with-mor.com" not in url else ""
        return f'<a href="{html.escape(url)}"{attrs}>{inline(txt, False)}</a>'
    return re.sub(r"\x00(\d+)\x00", put_link, t)


def he_only(t):
    return f'<span class="he" lang="he" dir="rtl">{html.escape(t)}</span>'


def plain(t):
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t).replace("*", "")


# ---------- blocks ----------
def block(b):
    kind = b[0]
    if kind == "h2":
        return f"<h2>{inline(b[1])}</h2>"
    if kind == "p":
        return f"<p>{inline(b[1])}</p>"
    if kind == "tip":
        return f'<p class="tip">{inline(b[1])}</p>'
    if kind in ("ul", "ol"):
        return f"<{kind}>" + "".join(f"<li>{inline(x)}</li>" for x in b[1]) + f"</{kind}>"
    if kind == "words":
        # rows of (hebrew, transliteration, meaning)
        head = b[2] if len(b) > 2 else ("Hebrew", "Say it", "Meaning")
        rows = "".join(
            f'<tr><td class="hw" data-l="{head[0]}">{he_only(glue(h))}</td><td class="tr" data-l="{head[1]}">{html.escape(tr)}</td>'
            f'<td data-l="{head[2]}">{inline(en)}</td></tr>' for h, tr, en in b[1])
        return (f'<table class="words"><thead><tr><th>{head[0]}</th><th>{head[1]}</th><th>{head[2]}</th></tr></thead>'
                f"<tbody>{rows}</tbody></table>")
    if kind == "table":
        head, rows = b[1], b[2]
        th = "".join(f"<th>{inline(h, False)}</th>" for h in head)
        tb = "".join("<tr>" + "".join(f'<td data-l="{html.escape(plain(head[i]))}">{inline(c)}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows)
        return f'<table class="grid"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table>'
    if kind == "story":
        _, title_he, title_en, he, tr, en = b
        return (f'<div class="story"><p class="st-he" dir="rtl">{he_only(title_he)}</p><p class="st-en">{html.escape(title_en)}</p>'
                f'<p class="he-text" lang="he" dir="rtl">{html.escape(he)}</p>'
                f'<details><summary>Transliteration</summary><p class="tr-text">{html.escape(tr)}</p></details>'
                f'<details><summary>English</summary><p>{html.escape(en)}</p></details></div>')
    if kind == "dialog":
        _, title, lines = b
        rows = "".join(
            f'<div class="dl"><p class="he-line" lang="he" dir="rtl"><b>{html.escape(sp)}:</b> {html.escape(he)}</p>'
            f'<p class="tr-line">{html.escape(tr)}</p><p class="en-line">{html.escape(en)}</p></div>' for sp, he, tr, en in lines)
        return f'<div class="dialog"><h3>{inline(title)}</h3>{rows}</div>'
    raise ValueError(kind)


CSS = """
.bk-pop{position:fixed;right:22px;bottom:22px;z-index:50;width:340px;background:var(--cream);color:var(--ink);border:1px solid var(--sand);border-top:4px solid var(--sage);border-radius:16px;padding:18px 20px 16px;box-shadow:0 12px 36px rgba(40,50,40,.18);opacity:0;transform:translateY(16px);transition:opacity .3s,transform .3s}
.bk-pop.on{opacity:1;transform:none}
.bk-pop .bk-t{margin:0 26px 4px 0;font-family:var(--bold);font-size:21px;color:var(--sage-dark)}
.bk-pop .bk-d{margin:0 0 14px;font-size:17px;line-height:1.5}
.bk-pop .bk-a{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.bk-pop .bk-go{background:var(--sage);color:var(--cream);text-decoration:none;border-radius:999px;padding:10px 18px;font-family:var(--bold);font-size:17px}
.bk-pop .bk-no{background:none;border:0;color:var(--ink);opacity:.7;font:inherit;font-size:16px;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
.bk-pop .bk-x{position:absolute;top:8px;right:10px;background:none;border:0;font-size:26px;line-height:1;color:var(--ink);opacity:.55;cursor:pointer;padding:4px 8px}
@media (max-width:600px){.bk-pop{left:10px;right:10px;bottom:10px;width:auto;padding:16px 16px 14px}}
.gp{font-size:19px;line-height:1.6}
.gp .site-header nav{display:flex;gap:22px}
.gp .site-header nav a[aria-current]{text-decoration:none;font-family:var(--bold)}
.gwrap{width:min(780px,100% - 36px);margin:0 auto;padding:30px 0 20px}
.crumb{font-size:15px;color:#6a6f6b;margin:0 0 4px}.crumb a{color:#6a6f6b}
.updated{font-size:15px;color:var(--orange);margin:0 0 14px;letter-spacing:.02em}
.gp h1{font-family:var(--bold);font-size:42px;line-height:1.12;margin:0 0 14px;text-wrap:balance}
.gp h2{font-family:var(--bold);font-size:28px;line-height:1.2;margin:38px 0 10px;text-wrap:balance}
.gp h3{font-family:var(--bold);font-size:22px;margin:0 0 10px}
.gp p,.gp li{margin:0 0 12px;text-wrap:pretty}
.gp .lead{font-size:21px;color:#4b514c;margin:0 0 24px}
.gp ul,.gp ol{padding-left:24px;margin:0 0 14px}
.he{font-family:"Noto Sans Hebrew","Arial Hebrew",Arial,sans-serif;font-size:1.08em;unicode-bidi:isolate}
.tip{background:var(--beige);border-left:4px solid var(--tan);border-radius:8px;padding:14px 18px}
table.words,table.grid{width:100%;border-collapse:separate;border-spacing:0;background:#fff;border:1px solid var(--sand);border-radius:14px;overflow:hidden;margin:6px 0 18px;font-size:17.5px}
table.words th,table.grid th{background:var(--sage);color:var(--cream);font-family:var(--bold);font-weight:400;text-align:left;padding:10px 14px}
table.words td,table.grid td{padding:9px 14px;border-top:1px solid var(--sand);vertical-align:top}
table.words td.hw{font-size:1.25em;text-align:right;white-space:nowrap;width:30%}
table.words td.hw .he{font-size:1em}
table.words td.tr{font-style:italic;color:#4b514c;white-space:nowrap}
.story,.dialog{background:#fff;border:1px solid var(--sand);border-radius:16px;padding:22px 24px;margin:16px 0 22px}
.st-he{font-size:26px;margin:0;text-align:right}.st-en{color:#6a6f6b;margin:0 0 12px}
.he-text{font-family:"Noto Sans Hebrew","Arial Hebrew",Arial,sans-serif;font-size:24px;line-height:1.9;text-align:right;margin:0 0 12px}
.gp details{border-top:1px solid var(--sand);padding:10px 0 2px}
.gp summary{cursor:pointer;font-family:var(--bold);color:var(--sage-dark)}
.tr-text{font-style:italic;color:#4b514c}
.dl{border-top:1px solid var(--sand);padding:10px 0 4px}.dl:first-of-type{border-top:0}
.he-line{font-family:"Noto Sans Hebrew","Arial Hebrew",Arial,sans-serif;font-size:22px;text-align:right;margin:0 0 2px}
.he-line b{font-family:inherit;font-weight:600;color:var(--sage-dark)}
.tr-line{font-style:italic;color:#4b514c;margin:0}.en-line{margin:0 0 4px}
.faq details{background:#fff;border:1px solid var(--sand);border-radius:12px;padding:12px 18px;margin:0 0 10px}
.faq summary{color:var(--ink)}
.faq details p{margin:8px 0 2px}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:36px 0 10px}
.card2{display:block;text-decoration:none;background:var(--sage);color:var(--cream);border-radius:16px;padding:20px 22px}
.card2.alt{background:var(--beige);color:var(--ink);border:1px solid var(--sand)}
.card2 b{display:block;font-size:21px;margin-bottom:4px}.card2 span{display:block;font-size:17px;opacity:.95;text-wrap:pretty}
.card2 em{display:inline-block;margin-top:10px;font-style:normal;text-decoration:underline;text-underline-offset:3px}
.sources{margin:30px 0 0}.sources ul{padding-left:20px}.sources li{font-size:.95em;margin:0 0 6px}.srcnote{font-size:.9em;color:#6b6b6b}
.related{margin:30px 0 0}.related ul{padding-left:20px}
.glist{list-style:none;padding:0 !important}
.glist li{background:#fff;border:1px solid var(--sand);border-radius:14px;padding:14px 18px;margin:0 0 10px}
.glist a{text-decoration:none}.glist b{display:block;font-size:20px;text-decoration:underline;text-underline-offset:3px;text-decoration-color:var(--tan)}
.glist span{color:#4b514c;font-size:17px}
@media (max-width:760px){
 .gp{font-size:18px}
 .gp .site-header{display:flex;justify-content:space-between;padding:0 16px;height:70px}
 .gp .site-header .logo img{height:34px}
 .gp .site-header nav{display:flex;gap:14px}.gp .site-header nav a{font-size:15px}
 .gp h1{font-size:32px}.gp h2{font-size:24px}.gp .lead{font-size:19px}
 .cards{grid-template-columns:1fr}
 table.words thead,table.grid thead{display:none}
 table.words,table.words tbody,table.words tr,table.words td,table.grid,table.grid tbody,table.grid tr,table.grid td{display:block}
 table.words tr,table.grid tr{padding:10px 14px;border-top:1px solid var(--sand)}
 table.words tr:first-child,table.grid tr:first-child{border-top:0}
 table.words td,table.grid td{border:0;padding:1px 0;width:auto !important;white-space:normal}
 table.words tr{display:grid;grid-template-columns:minmax(0,1fr)}
 table.words td.hw{text-align:right;white-space:normal}
 table.words td.tr{white-space:normal}
 table.grid td:empty{display:none}\n table.grid td:first-child .he{font-size:1.45em}
 table.grid td:not(:first-child)::before{content:attr(data-l) ": ";color:#6a6f6b;font-size:15px}
 .story,.dialog{padding:18px 16px}.he-text{font-size:22px}
}
"""

HEAD_TAGS = """<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/assets/favicon.png" type="image/png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/calibri.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Hebrew:wght@400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css?v=9">
<script async src="https://www.googletagmanager.com/gtag/js?id=AW-18437991031"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','AW-18437991031');gtag('config','G-LPGH6W46QG');</script>"""


def header(cur):
    def a(href, label, key, cls=""):
        c = f' class="{cls}"' if cls else ""
        cur_attr = ' aria-current="page"' if key == cur else ""
        return f'<a href="{href}"{c}{cur_attr}>{label}</a>'
    return f"""<header class="site-header">
  <a class="logo" href="/" aria-label="Hebrew With Mor home"><img src="/assets/img/logo.svg" alt="Learn Hebrew with Mor" width="191" height="44"></a>
  <nav aria-label="Site">{a("/", "Lessons", "home")}<a href="{APP}" target="_blank" rel="noopener">Free app</a></nav>
  <span></span>
</header>"""


FOOTER = """<footer class="site-footer">
  <a class="logo" href="/" aria-label="Hebrew With Mor home"><img src="/assets/img/logo.svg" alt="Learn Hebrew with Mor" width="191" height="44"></a>
  <p class="foot-note"><span class="nw">© 2026 Hebrew With Mor · <a href="/guides/">Hebrew guides</a> · <a href="https://practice.hebrew-with-mor.com/" target="_blank" rel="noopener">Daily Hebrew app</a></span><span class="sep"> · </span><span class="nw"><a href="/privacy/">Privacy</a> · Website by <a href="https://resightit.com/" target="_blank" rel="noopener">ReSight·it</a></span></p>
</footer>"""


def cards():
    return f"""<div class="cards">
  <a class="card2" href="{APP}" target="_blank" rel="noopener"><b>Practice with Daily Hebrew</b><span>{inline("A free app with spaced-repetition cards: over 300 verbs, everyday words, phrases and short dialogues, with vowels and transliteration.")}</span><em>Open the free app</em></a>
  <a class="card2 alt" href="/#bookalesson"><b>Learn with Mor</b><span>{inline("Private online lessons with a native Israeli teacher. Start with a free 15-minute introductory meeting, with no obligation.")}</span><em>Book a free meeting</em></a>
</div>"""


def popup():
    """Gentle card that invites readers to a free meeting after about a minute on a guide
    (Mor, 14 Nov 2026). Bottom-right on computers, a bottom strip on phones. Closing it
    hides it for 7 days on that device."""
    t = inline("Try a free 15-minute meeting with Mor, a native Israeli teacher, with no obligation.")
    return f"""<aside class="bk-pop" id="bk-pop" role="dialog" aria-labelledby="bk-pop-t" hidden>
  <button class="bk-x" type="button" aria-label="Close">×</button>
  <p class="bk-t" id="bk-pop-t">{inline("Learning Hebrew?")}</p>
  <p class="bk-d">{t}</p>
  <div class="bk-a"><a class="bk-go" href="/?book=intro#bookalesson">Book a free meeting</a><button class="bk-no" type="button">Not now</button></div>
</aside>
<script>(function(){{var K='hm-pop-closed',d=document.getElementById('bk-pop');if(!d)return;
function seen(){{try{{var v=+localStorage.getItem(K);return v&&Date.now()-v<6048e5}}catch(e){{return false}}}}
function shut(){{d.classList.remove('on');setTimeout(function(){{d.hidden=true}},300);try{{localStorage.setItem(K,Date.now())}}catch(e){{}}}}
if(seen())return;
setTimeout(function(){{if(seen())return;d.hidden=false;requestAnimationFrame(function(){{d.classList.add('on')}});if(window.gtag)gtag('event','guide_popup_shown')}},60000);
d.querySelector('.bk-x').onclick=shut;d.querySelector('.bk-no').onclick=shut;
d.querySelector('.bk-go').addEventListener('click',function(){{try{{localStorage.setItem(K,Date.now())}}catch(e){{}}if(window.gtag)gtag('event','guide_popup_click')}});
}})();</script>"""


# Sources shown at the end of every guide (Mor, 18 Nov 2026). Each link was
# checked on 18 Nov 2026; the monthly check re-checks them and fixes any that break.
_W = "https://en.wikipedia.org/wiki/"
S_FSI = ("US Department of State, Foreign Service Institute: Foreign language training", "https://www.state.gov/key-topics-foreign-service-institute/foreign-language-training/")
S_FSI_OLD = ("US Department of State (2021–2025 archive): FSI language learning timelines", "https://2021-2025.state.gov/foreign-language-training/")
S_SPACED = ("Wikipedia: Spaced repetition", _W + "Spaced_repetition")
S_FORGET = ("Wikipedia: Forgetting curve (Ebbinghaus)", _W + "Forgetting_curve")
S_SPACING = ("Wikipedia: Spacing effect", _W + "Spacing_effect")
S_ALPHA = ("Wikipedia: Hebrew alphabet", _W + "Hebrew_alphabet")
S_NIQ = ("Wikipedia: Niqqud", _W + "Niqqud")
S_DIAC = ("Wikipedia: Hebrew diacritics", _W + "Hebrew_diacritics")
S_SPELL = ("Wikipedia: Hebrew spelling (full and vowelled spelling)", _W + "Hebrew_orthography")
S_MODERN = ("Wikipedia: Modern Hebrew", _W + "Modern_Hebrew")
S_HEBREW = ("Wikipedia: Hebrew language (phonology)", _W + "Hebrew")
S_GRAMMAR = ("Wikipedia: Modern Hebrew grammar", _W + "Modern_Hebrew_grammar")
S_VERBS = ("Wikipedia: Modern Hebrew verbs", _W + "Modern_Hebrew_verbs")
S_PEALIM = ("Pealim: Hebrew verb tables with modern Israeli pronunciation", "https://pealim.com/about")
S_NUM = ("Wikipedia: Hebrew numerals", _W + "Hebrew_numbers")
S_CAL = ("Wikipedia: Hebrew calendar", _W + "Hebrew_calendar")
S_KEYB = ("Wikipedia: Hebrew keyboard (the standard SI-1452 layout)", _W + "Hebrew_keyboard")
S_APPLE = ("Apple Support: Add or change keyboards on iPhone", "https://support.apple.com/guide/iphone/add-or-change-keyboards-iph73b71eb/ios")
S_MAC = ("Apple Support: Write in another language on Mac", "https://support.apple.com/guide/mac-help/write-in-another-language-on-mac-mchlp1406/mac")
S_GBOARD = ("Gboard Help: Type in a different language", "https://support.google.com/gboard/answer/7068494?hl=en&co=GENIE.Platform%3DAndroid")
S_WIN = ("Microsoft Support: Manage the language and keyboard settings in Windows", "https://support.microsoft.com/en-us/windows/hardware/input-devices/manage-the-language-and-keyboard-input-layout-settings-in-windows")
S_REVIVAL = ("Wikipedia: Revival of the Hebrew language", _W + "Revival_of_the_Hebrew_language")
S_BY = ("Jewish Virtual Library: Eliezer Ben-Yehuda and the revival of Hebrew", "https://www.jewishvirtuallibrary.org/eliezer-ben-yehuda-and-the-revival-of-hebrew")
S_ACAD = ("The Academy of the Hebrew Language: Foundation of the Academy", "https://en.hebrew-academy.org.il/?p=21")
S_ENGLISH = ("Wikipedia: List of English words of Hebrew origin", _W + "List_of_English_words_of_Hebrew_origin")
S_HISTGRAM = ("Wikipedia: History of Hebrew grammar (Biblical and Modern word order)", _W + "History_of_Hebrew_grammar")
S_BIBLICAL = ("Wikipedia: Biblical Hebrew", _W + "Biblical_Hebrew_language")
S_HEALTH = ("Wikipedia: Healthcare in Israel (the health funds, kupot cholim)", _W + "Healthcare_in_Israel")
S_ULPAN_TLV = ("Tel Aviv-Yafo Municipality: Learning Hebrew (ulpan) for new residents", "https://www.tel-aviv.gov.il/en/Live/NewResidents/Pages/LearningHebrew.aspx")
S_SHABBAT = ("Wikipedia: Shabbat", _W + "Shabbat")
S_HOLIDAYS = ("Wikipedia: Jewish holidays", _W + "Jewish_holidays")
S_GERESH = ("Wikipedia: Geresh", _W + "Geresh")
S_GERSH = ("Wikipedia: Gershayim", _W + "Gershayim")
S_DUO = ("Duolingo: Hebrew course for English speakers", "https://www.duolingo.com/course/he/en/Learn-Hebrew")
SOURCES = {
 "how-long-to-learn-hebrew": [S_FSI, S_FSI_OLD, S_SPACED],
 "is-hebrew-hard": [S_FSI, S_ALPHA, S_NIQ, S_GRAMMAR],
 "how-to-learn-hebrew": [S_SPACED, S_SPACING, S_ALPHA],
 "hebrew-alphabet": [S_ALPHA, S_MODERN, S_HEBREW],
 "hebrew-vowels-nikud": [S_NIQ, S_DIAC, S_SPELL],
 "hebrew-pronunciation": [S_HEBREW, S_MODERN, S_NIQ],
 "hebrew-transliteration": [S_MODERN, S_HEBREW, S_PEALIM],
 "type-in-hebrew": [S_APPLE, S_GBOARD, S_WIN, S_MAC, S_KEYB],
 "hebrew-language-facts": [S_REVIVAL, S_BY, S_ACAD, S_MODERN, S_ENGLISH, S_NUM],
 "modern-vs-biblical-hebrew": [S_HISTGRAM, S_GRAMMAR, S_BIBLICAL, S_MODERN],
 "hebrew-roots": [S_GRAMMAR, S_VERBS, S_PEALIM],
 "hebrew-binyanim": [S_VERBS, S_GRAMMAR, S_PEALIM],
 "hebrew-present-tense": [S_VERBS, S_GRAMMAR, S_PEALIM],
 "hebrew-past-tense": [S_VERBS, S_PEALIM],
 "hebrew-future-tense": [S_VERBS, S_PEALIM],
 "hebrew-gender": [S_GRAMMAR],
 "hebrew-possessives": [S_GRAMMAR, S_HISTGRAM],
 "hebrew-prepositions-pronouns": [S_GRAMMAR],
 "basic-hebrew-phrases": [S_MODERN],
 "hebrew-slang": [S_MODERN],
 "hebrew-numbers": [S_NUM, S_GRAMMAR],
 "hebrew-question-words": [S_GRAMMAR],
 "hebrew-days-months": [S_CAL, S_NUM],
 "hebrew-colors": [S_GRAMMAR, S_SPELL],
 "easy-hebrew-reading": [S_NIQ, S_SPACED],
 "everyday-hebrew-dialogues": [S_MODERN, S_GRAMMAR],
 "spaced-repetition-hebrew": [S_SPACED, S_FORGET, S_SPACING],
 "hebrew-lessons-ulpan-or-app": [S_ULPAN_TLV, S_DUO, S_SPACED],
 "hebrew-before-moving-to-israel": [S_ULPAN_TLV, S_HEALTH, S_SPELL],
 "hebrew-for-israeli-partner": [S_GRAMMAR, S_MODERN],
 "hebrew-for-work": [S_MODERN, S_GRAMMAR],
 "hebrew-commands-go-come": [S_VERBS, S_PEALIM, S_GRAMMAR],
 "hebrew-shabbat-holiday-greetings": [S_SHABBAT, S_HOLIDAYS, S_CAL],
 "read-hebrew-signs-forms": [S_SPELL, S_NIQ, S_GERESH, S_GERSH],
}
_missing = [g["slug"] for g in GUIDES if g["slug"] not in SOURCES]
assert not _missing, _missing
for _g in GUIDES:
    _g["sources"] = SOURCES[_g["slug"]]


def sources_html(g):
    items = "".join(f'<li><a href="{html.escape(u)}" target="_blank" rel="noopener">{html.escape(glue(t))}</a></li>' for t, u in g.get("sources", []))
    if not items:
        return ""
    return ('<section class="sources"><h2>Sources</h2><ul>' + items + "</ul>"
            f'<p class="srcnote">Checked {nice_date(REVIEWED).replace(chr(160), " ")}.</p></section>')


def faq_html(faqs):
    if not faqs:
        return ""
    return '<section class="faq"><h2>Questions</h2>' + "".join(
        f"<details><summary>{inline(q)}</summary><p>{inline(a)}</p></details>" for q, a in faqs) + "</section>"


def related(g):
    same = [x for x in GUIDES if x["group"] == g["group"] and x["slug"] != g["slug"]]
    other = [x for x in GUIDES if x["group"] != g["group"] and x["slug"] in g.get("see", [])]
    pick = (other + same)[:5]
    if not pick:
        return ""
    return '<nav class="related" aria-label="Related guides"><h2>Related guides</h2><ul>' + "".join(
        f'<li><a href="/guides/{x["slug"]}/">{inline(x["h1"], False)}</a></li>' for x in pick) + '</ul><p><a href="/guides/">All Hebrew guides</a></p></nav>'


def ld_for(g, url):
    graph = [
        {"@type": "Article", "@id": url + "#article", "headline": g["h1"], "description": g["meta"], "url": url,
         "inLanguage": g.get("lang", "en"), "datePublished": PUBLISHED, "dateModified": REVIEWED,
         "author": {"@type": "Person", "@id": f"{SITE}/#mor", "name": "Mor Ifrah", "jobTitle": "Hebrew teacher",
                    "description": "Native Israeli Hebrew speaker teaching Modern Hebrew to adults online since 2022.",
                    "url": f"{SITE}/"},
         "publisher": {"@id": f"{SITE}/#business"},
         "image": f"{SITE}/assets/img/share.jpg", "mainEntityOfPage": url,
         "about": {"@type": "Language", "name": "Hebrew", "alternateName": "he"},
         "isPartOf": {"@id": f"{SITE}/guides/#list"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Hebrew With Mor", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Hebrew guides", "item": f"{SITE}/guides/"},
            {"@type": "ListItem", "position": 3, "name": g["crumb"], "item": url}]},
    ]
    if g.get("faqs"):
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in g["faqs"]]})
    return {"@context": "https://schema.org", "@graph": graph}


def page(title, desc, url, body, ld, cur, og_type="article"):
    return f"""<!doctype html>
<html lang="en">
<head>
{HEAD_TAGS}
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="Hebrew With Mor">
<meta property="og:type" content="{og_type}">
<meta property="og:image" content="{SITE}/assets/img/share.jpg">
<meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body class="gp">
<a class="skip" href="#main">Skip to content</a>
{header(cur)}
<main id="main"><div class="gwrap">
{body}
</div></main>
{FOOTER}
{popup()}
<script defer src="/assets/count.js?v=2"></script><!-- private visitor counter, no cookies -->
</body>
</html>
"""


def build(g):
    url = f"{SITE}/guides/{g['slug']}/"
    body = (f'<p class="crumb"><a href="/">Hebrew With Mor</a> › <a href="/guides/">Guides</a> › {html.escape(g["crumb"])}</p>\n'
            f'<p class="updated">Updated <time datetime="{REVIEWED}">{nice_date(REVIEWED)}</time> · by Mor, a native Israeli Hebrew teacher</p>\n'
            f'<article><h1>{inline(g["h1"])}</h1>\n<p class="lead">{inline(g["lead"])}</p>\n'
            + "\n".join(block(b) for b in g["body"]) + "\n" + faq_html(g.get("faqs")) + sources_html(g) + "</article>\n"
            + cards() + related(g))
    return page(g["title"] + " | Hebrew With Mor", g["meta"], url, body, ld_for(g, url), "guides")


def build_index():
    url = f"{SITE}/guides/"
    parts = []
    for key, name in GROUPS:
        items = [g for g in GUIDES if g["group"] == key]
        if not items:
            continue
        parts.append(f"<h2>{inline(name)}</h2><ul class=\"glist\">" + "".join(
            f'<li><a href="/guides/{g["slug"]}/"><b>{inline(g["h1"])}</b></a><span>{inline(g["meta"])}</span></li>' for g in items) + "</ul>")
    body = ('<p class="crumb"><a href="/">Hebrew With Mor</a> › Guides</p>\n'
            f'<p class="updated">All guides updated <time datetime="{REVIEWED}">{nice_date(REVIEWED)}</time></p>\n'
            f'<h1>{inline("Hebrew guides for learners")}</h1>\n'
            f'<p class="lead">{inline("Free, plain guides to Modern Hebrew by Mor, a native Israeli teacher: the alphabet and vowels, verbs and tenses, everyday words and phrases, short texts to read, and how to learn well.")}</p>\n'
            + "\n".join(parts) + cards())
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "@id": url + "#page", "url": url, "name": "Hebrew guides for learners",
         "inLanguage": "en", "dateModified": REVIEWED, "mainEntity": {"@id": url + "#list"},
         "publisher": {"@id": f"{SITE}/#business"}},
        {"@type": "ItemList", "@id": url + "#list", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{SITE}/guides/{g['slug']}/", "name": g["h1"]} for i, g in enumerate(GUIDES)]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Hebrew With Mor", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Hebrew guides", "item": url}]}]}
    return page("Hebrew guides for learners: alphabet, grammar, phrases | Hebrew With Mor",
                "Free guides to learning Modern Hebrew by a native Israeli teacher: the alphabet, vowels, verbs and tenses, everyday phrases, easy reading and how to learn well.",
                url, body, ld, "guides", "website")


def write_sitemap():
    urls = [(f"{SITE}/", None), (f"{SITE}/guides/", REVIEWED)] + [(f"{SITE}/guides/{g['slug']}/", REVIEWED) for g in GUIDES] + [(f"{SITE}/privacy/", "2026-12-01")]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, d in urls:
        lines.append(f"  <url><loc>{u}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>")
    lines.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_llms():
    p = ROOT / "llms.txt"
    s = p.read_text(encoding="utf-8")
    s = s.split("\n## Guides")[0].rstrip() + "\n"
    s += f"\n## Guides\n\nFree guides to Modern Hebrew by Mor, updated {nice_date(REVIEWED).replace(chr(160), ' ')}. All guides: {SITE}/guides/\n\n"
    for key, name in GROUPS:
        items = [g for g in GUIDES if g["group"] == key]
        if items:
            s += f"### {name}\n\n" + "".join(f"- [{g['h1']}]({SITE}/guides/{g['slug']}/): {g['meta']}\n" for g in items) + "\n"
    p.write_text(s, encoding="utf-8")


def main():
    slugs = [g["slug"] for g in GUIDES]
    assert len(slugs) == len(set(slugs)), "duplicate slug"
    for g in GUIDES:
        out = ROOT / "guides" / g["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(build(g), encoding="utf-8")
    (ROOT / "guides" / "index.html").write_text(build_index(), encoding="utf-8")
    write_sitemap()
    write_llms()
    print(f"wrote {len(GUIDES)} guides, guides/index.html, sitemap.xml, llms.txt")


if __name__ == "__main__":
    main()
