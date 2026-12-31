#!/usr/bin/env python3
"""
Website generator for Frontier 3D & Robotics Survey (MIT CSAIL CDFG):
1. Native academic English layout matching SIGGRAPH / ACM publication standards.
2. Direct embedding of LaTeX paper sections, figures, and benchmark comparisons.
3. Multi-view interface: Full Survey Reader, Empirical Benchmarks, and Visual Case Archive.
4. Interactive evidence filtering by 3-tier empirical verification protocols.
"""

import collections
import os
import re
import glob
import hashlib
import json
import subprocess
import time
import unicodedata
import urllib.parse
import urllib.request
from html import escape as html_escape

WEBSITE_DIR = os.path.dirname(os.path.abspath(__file__))
# Auto-detect astra-paper workspace root
if os.path.exists(os.path.join(WEBSITE_DIR, "posts.bib")):
    WORKSPACE = WEBSITE_DIR
elif os.path.exists(os.path.join(os.path.dirname(WEBSITE_DIR), "posts.bib")):
    WORKSPACE = os.path.dirname(WEBSITE_DIR)
elif os.path.exists(os.path.join(os.path.dirname(WEBSITE_DIR), "astra-paper", "posts.bib")):
    WORKSPACE = os.path.join(os.path.dirname(WEBSITE_DIR), "astra-paper")
else:
    WORKSPACE = os.path.dirname(WEBSITE_DIR)

# Feature flag: Enable PDF download, inline viewer, and Google Scholar landing page
ENABLE_PDF_DOWNLOAD = True

SITE_URL = "https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/"
PDF_FILENAME = "paper.pdf"
PDF_DOWNLOAD_NAME = "Survey_AI_for_3D_Modeling_Robotics_MIT_CDFG.pdf"
PDF_URL = SITE_URL + PDF_FILENAME
PAPER_LANDING_FILENAME = "paper.html"
PAPER_LANDING_URL = SITE_URL + PAPER_LANDING_FILENAME
SURVEY_GITHUB_URL = "https://github.com/MIT-CDFG/Survey-AI-for-3D-modeling-Robotics"
ARCHIVE_GITHUB_URL = "https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics"
PAPER_TITLE = "On the Opportunities and Risks of Frontier Models for 3D Modeling, Computational Design and Robotics"
PAPER_AUTHORS = [
    ("Dou, Zhiyang", "Zhiyang Dou"),
    ("Meindl, Jamison", "Jamison Meindl"),
    ("Watanabe, Akihisa", "Akihisa Watanabe"),
    ("Deng, Anna", "Anna Deng"),
    ("Huang, Tianyu", "Tianyu Huang"),
    ("Sadalski, Igor", "Igor Sadalski"),
    ("Liang, Harrison", "Harrison Liang"),
    ("Guo, Minghao", "Minghao Guo"),
    ("Jones, Benjamin Tod", "Benjamin Tod Jones"),
    ("Matusik, Wojciech", "Wojciech Matusik"),
]
PAPER_PUB_DATE = "2026/09/22"
PAPER_PUB_DATE_ISO = "2026-09-22"

# Formal monochrome academic SVG line icons (Feather / Lucide line design)
ICON_PAPER = '<svg class="btn-icon-svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>'
ICON_STATS = '<svg class="btn-icon-svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>'
ICON_GALLERY = '<svg class="btn-icon-svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg>'
ICON_PDF = '<svg class="btn-icon-svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>'
ICON_DOWNLOAD = '<svg class="btn-icon-svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>'
ICON_BIBTEX = '<svg class="btn-icon-svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"></path><rect x="8" y="2" width="8" height="4" rx="1" ry="1"></rect></svg>'


def read_corpus_counts():
    """Corpus size from the paper's preamble (\numposts, \numgroups) so the site
    never drifts from the paper when the archive grows."""
    counts = {"posts": "328", "groups": "232"}
    path = os.path.join(WORKSPACE, "preamble.tex")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for key, macro in (("posts", "numposts"), ("groups", "numgroups")):
            m = re.search(r'\\newcommand\{\\' + macro + r'\}\{(\d+)', text)
            if m:
                counts[key] = m.group(1)
    return counts


CORPUS = read_corpus_counts()


_LATEX_ACCENTS = {"'": "\u0301", "`": "\u0300", "^": "\u0302", '"': "\u0308", "~": "\u0303",
                  "=": "\u0304", ".": "\u0307", "u": "\u0306", "v": "\u030C", "H": "\u030B",
                  "c": "\u0327", "k": "\u0328", "r": "\u030A"}


def latex_to_unicode(text):
    r"""Decode the LaTeX accent and symbol macros used in author names
    (Mu{\v{s}}i{\'c} -> Mušić, Elmal{\i} -> Elmalı, \textbar -> |)."""
    if not text or "\\" not in text:
        return text
    text = re.sub(r"\$\\pi_\{([^{}$]*)\}\$", "π\\1", text)  # $\pi_{0.5}$ -> π0.5
    text = text.replace("$\\pi$", "π")  # $\pi$0.5 -> π0.5
    text = re.sub(r"\\textbar\\?\s?", "| ", text)
    text = re.sub(r"\{\\i\}|\\i\b", "ı", text)
    def accent(m):
        letter = m.group(2) or m.group(3)
        return unicodedata.normalize("NFC", letter + _LATEX_ACCENTS[m.group(1)])
    text = re.sub(r"""\\([\'`^"~=.uvHckr])(?:\{\s*([A-Za-zı])\s*\}|\s*([A-Za-zı]))""", accent, text)
    text = re.sub(r"\{([^{}\\]*)\}", r"\1", text)
    return text


# Figures the website keeps even where the paper comments out their \input
# (none: the site follows the paper's figure list).
WEBSITE_KEEP_FIGURES = ()


def keep_website_figures(text):
    for name in WEBSITE_KEEP_FIGURES:
        text = re.sub(r'(?m)^[ \t]*%[ \t]*(\\input\{figures/' + re.escape(name) + r'\})', r'\1', text)
    return text


def active_latex(text):
    """LaTeX source with comments removed (an unescaped % comments out the rest of the line)."""
    return "\n".join(re.sub(r'(?<!\\)%.*', '', line) for line in text.split("\n"))


def _read_workspace_tex(rel):
    path = os.path.join(WORKSPACE, rel if rel.endswith(".tex") else rel + ".tex")
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def compute_label_numbers():
    """Number figures, tables, sections and appendices the way LaTeX does, walking the
    paper's active sources from main.tex. Commented-out figures or sections drop out and
    everything after them renumbers, so the site always matches the compiled paper."""
    numbers = {}
    state = {"fig": 0, "tab": 0, "sec": 0, "sub": 0, "appendix": False, "ctx": None}
    token = re.compile(r'\\(beginappendix)\b|\\input\{([^}]+)\}|\\(section|subsection)(\*?)\{'
                       r'|\\begin\{(figure|table|longtable)\*?\}|\\end\{(figure|table|longtable)\*?\}'
                       r'|\\caption\{|\\label\{([^}]+)\}')

    def walk(text):
        env = []  # [kind, caption context]
        for m in token.finditer(active_latex(keep_website_figures(text))):
            if m.group(1):
                state["appendix"], state["sec"], state["sub"] = True, 0, 0
            elif m.group(2):
                if m.group(2).startswith(("sec/", "figures/")):
                    walk(_read_workspace_tex(m.group(2)))
            elif m.group(3):
                if m.group(4):
                    if m.group(3) == "section":
                        state["ctx"] = None
                    continue
                if m.group(3) == "section":
                    state["sec"] += 1
                    state["sub"] = 0
                    num = chr(64 + state["sec"]) if state["appendix"] else str(state["sec"])
                else:
                    state["sub"] += 1
                    base = chr(64 + state["sec"]) if state["appendix"] else str(state["sec"])
                    num = f"{base}.{state['sub']}"
                state["ctx"] = ("Appendix" if state["appendix"] and m.group(3) == "section" else "Section", num)
            elif m.group(5):
                env.append([m.group(5), None])
            elif m.group(6):
                if env:
                    env.pop()
            elif m.group(0).startswith("\\caption"):
                if env:
                    if env[-1][0] == "figure":
                        state["fig"] += 1
                        env[-1][1] = ("Figure", str(state["fig"]))
                    else:
                        state["tab"] += 1
                        env[-1][1] = ("Table", str(state["tab"]))
            elif m.group(7):
                ctx = env[-1][1] if env and env[-1][1] else state["ctx"]
                if ctx:
                    numbers[m.group(7)] = ctx

    walk(_read_workspace_tex("main.tex"))
    return numbers


def latex_caption(rel):
    r"""The \caption{...} argument of a figure/table file, comments and \label removed."""
    text = active_latex(_read_workspace_tex(rel))
    i = text.find("\\caption{")
    if i < 0:
        return ""
    i += len("\\caption{")
    depth, j = 1, i
    while j < len(text) and depth:
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        j += 1
    return re.sub(r"\\label\{[^}]*\}", "", text[i:j - 1]).strip()


def caption_title_split(caption_html):
    """Split a rendered caption into its lead phrase (shown in bold after 'Figure N:')
    and the rest: up to the first colon or sentence end, stopping before a citation."""
    depth = 0
    i = 0
    n = len(caption_html)
    while i < n:
        ch = caption_html[i]
        if ch == "<":
            if caption_html.startswith('<span class="citation"', i) or caption_html.startswith('<a ', i) and 'citation' in caption_html[i:i + 80]:
                return caption_html[:i].rstrip(), caption_html[i:]
            i = caption_html.find(">", i) + 1 or n
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif depth == 0 and ch in ".:" and (i + 1 == n or caption_html[i + 1] in " \n"):
            return caption_html[:i + 1], caption_html[i + 1:].lstrip()
        i += 1
    return caption_html, ""


def clean_desc_text(text):
    if not text:
        return ""
    text = text.replace(r"\astra{}", "Astra").replace(r"\astra", "Astra")
    text = text.replace(r"\_", "_")
    text = text.strip()
    if text.startswith("["):
        m = re.match(r"^\[(.*?)\](.*)$", text)
        if m:
            text = m.group(1).strip() + m.group(2)
        else:
            text = text.lstrip("[").rstrip("]")
    text = text.replace("]", "").replace("[", "")
    return tex_plain(latex_to_unicode(text.strip()))


def tex_plain(text):
    r"""Escaped symbols and TeX quotes as plain text for the page (\% -> %, ``x'' -> “x”)."""
    for a, b in ((r"\%", "%"), (r"\$", "$"), (r"\#", "#"), (r"\&", "&"), (r"\_", "_")):
        text = text.replace(a, b)
    text = text.replace("``", "“").replace("''", "”")
    return html_escape(text, quote=False)

def parse_bib_urls():
    bib_urls = {}
    current_key = None
    bib_path = os.path.join(WORKSPACE, "posts.bib")
    if os.path.exists(bib_path):
        with open(bib_path, encoding="utf-8") as f:
            for line in f:
                m = re.match(r"@\w+\{([^,]+),", line)
                if m:
                    current_key = m.group(1).strip()
                if current_key:
                    um = re.search(r"url\s*=\s*\{([^}]+)\}", line)
                    if um:
                        bib_urls[current_key] = um.group(1).strip()
    return bib_urls

def parse_case_index(bib_urls=None):
    if bib_urls is None:
        bib_urls = parse_bib_urls()

    # Parse tiles.json for key mappings
    tiles = {}
    tiles_path = os.path.join(WORKSPACE, "figures/gallery/tiles.json")
    if os.path.exists(tiles_path):
        with open(tiles_path, encoding="utf-8") as f:
            tiles = json.load(f)

    extra_code_urls = {
        "M28": "https://github.com/emollick/abyssal-living-deep",
        "M42": "https://github.com/per-simmons/blender-production",
        "M48": "https://github.com/openretriever/retriever",
        "M110": "https://github.com/dgreenheck/tidewater",
        "I26": "https://github.com/Sunwood-ai-labs/aurora-a1-freecad",
        "R01": "https://github.com/robocurve/inspect-robots",
        "R03": "https://github.com/NVlabs/ENPIRE",
        "R04": "https://github.com/robocurve/stationerybench",
        "R07": "https://github.com/RoboDojo-Benchmark/RoboDojo",
        "R08": "https://github.com/huggingface/lerobot",
        "R13": "https://github.com/robocurve/roboharm",
        "R14": "https://github.com/allenai/molmoact2/tree/main/sim_eval",
        "R18": "https://github.com/Hu-xiao-max/dexgpt",
        "R29": "https://github.com/anonymous-report-421/GPT-as-Policy",
        "R30": "https://github.com/nftechie/misalignment/tree/main/experiments/001",
        "R42": "https://github.com/botrail/botrail/tree/main/examples/palletizing",
        "R43": "https://github.com/botrail/botrail/tree/main/examples/assembly",
        "R45": "https://github.com/showlab/Show-Harness",
        "R46": "https://github.com/cheng-haha/GPT-Policy",
        "R47": "https://github.com/bingaochen/Astra-on-RoboMME",
        "A24": "https://github.com/SafaElmali/dualsense-studio",
    }

    # Parse sec/a_case_index.tex
    cases = {}
    index_path = os.path.join(WORKSPACE, "sec/a_case_index.tex")
    if os.path.exists(index_path):
        with open(index_path, encoding="utf-8") as f:
            for line in f:
                line = line.replace('\\&', '\ue000')  # an escaped ampersand in a title is not a column separator
                m = re.match(r'^\s*([MIRX\w]+)\s*&\s*(.*?)\s*&\s*([CFSR])\s*&\s*([^&]+)\s*&\s*([^&]+)\s*&\s*([^&]+)\s*&\s*([^&]+)\s*&\s*\\citep\{([^}]+)\}\s*&\s*(.*?)\s*(?:\\\\|$)', line)
                if m:
                    gid, rank_raw, ptype, desc, author, platform, date, key, code_col = (g.replace('\ue000', '\\&') for g in m.groups())
                    gid = gid.strip()
                    key = key.strip()
                    if gid not in cases:
                        url = bib_urls.get(key) or bib_urls.get(tiles.get(gid, {}).get("key")) or "#"
                        code_m = re.search(r"\\href\{([^}]+)\}\{([^}]+)\}", code_col)
                        code_url = code_m.group(1) if code_m else extra_code_urls.get(gid, "")
                        cases[gid] = {
                            "id": gid,
                            "key": key,
                            "rank_raw": rank_raw.strip(),
                            "desc": clean_desc_text(desc),
                            "author": latex_to_unicode(author.strip().replace(r"\_", "_")),
                            "platform": platform.strip(),
                            "date": date.strip(),
                            "url": url,
                            "code_url": code_url
                        }
                        
    # Fallback for any tile from tiles.json not in case_index
    for gid, tinfo in tiles.items():
        if gid not in cases:
            key = tinfo.get("key")
            url = bib_urls.get(key, "#")
            cases[gid] = {
                "id": gid,
                "key": key,
                "desc": f"Case study {gid}",
                "author": "Community Contributor",
                "platform": "Showcase",
                "date": "2026",
                "url": url,
                "code_url": extra_code_urls.get(gid, "")
            }
            
    # For any cases in cases that still don't have url, try tiles key
    for gid, c in cases.items():
        if not c.get("url") or c.get("url") == "#":
            key = tiles.get(gid, {}).get("key")
            if key and key in bib_urls:
                c["url"] = bib_urls[key]
        if not c.get("code_url") and gid in extra_code_urls:
            c["code_url"] = extra_code_urls[gid]
                
    return cases


# Ground-truth mapping extracted directly from main.aux
LABEL_DATA = {
    # Figures
    "fig:roadmap": ("Figure", "1"),
    "fig:loop": ("Figure", "2"),
    "fig:gallery-3d": ("Figure", "3"),
    "fig:gallery-3d-b": ("Figure", "4"),
    "fig:detail-3d": ("Figure", "5"),
    "fig:gallery-cad": ("Figure", "6"),
    "fig:detail-cad": ("Figure", "7"),
    "fig:gallery-robot": ("Figure", "8"),
    "fig:detail-robot": ("Figure", "9"),
    
    # Tables
    "tab:agentic-tools": ("Table", "1"),
    "tab:workflow-comparison": ("Table", "2"),
    "tab:eval-3d": ("Table", "3"),
    "tab:eval-robot": ("Table", "4"),
    "tab:eval-av": ("Table", "5"),
    "tab:speed": ("Table", "5"),
    "tab:eval-protocols": ("Table", "6"),
    "tab:index": ("Table", "7"),
    
    # Sections
    "sec:summary": ("Executive Summary", ""),
    "sec:intro": ("Section", "1"),
    "sec:intro-observation": ("Section", "1"),
    "sec:intro-overview": ("Section", "1"),
    "sec:related": ("Section", "2"),
    "sec:intro-related": ("Section", "2"),
    "sec:related-3d": ("Section", "2.1"),
    "sec:related-cad": ("Section", "2.2"),
    "sec:related-sim": ("Section", "2.3"),
    "sec:related-anim": ("Section", "2.4"),
    "sec:related-robot-planning": ("Section", "2.5"),
    "sec:related-robot-learning": ("Section", "2.6"),
    "sec:related-foundations": ("Section", "2.7"),
    "sec:technology": ("Section", "3"),
    "sec:tech-applications": ("Section", "3.1"),
    "sec:tech-computer-use": ("Section", "3.1"),
    "sec:tech-robot-interfaces": ("Section", "3.2"),
    "sec:tech-icl": ("Section", "3.3"),
    "sec:tech-regimes": ("Section", "3.4"),
    "sec:capabilities": ("Section", "4"),
    "sec:cap-3d": ("Section", "4.1"),
    "sec:cap-cad": ("Section", "4.2"),
    "sec:cap-robot": ("Section", "4.3"),
    "sec:cap-animation": ("Section", "4.4"),
    "sec:evaluation": ("Section", "5"),
    "sec:eval-3d": ("Section", "5.1"),
    "sec:eval-robot": ("Section", "5.2"),
    "sec:eval-av": ("Section", "5.3"),
    "sec:eval-demonstrations": ("Section", "5.3"),
    "sec:eval-generations": ("Section", "5.4"),
    "sec:eval-field": ("Section", "5.5"),
    "sec:eval-attribution": ("Section", "5.6"),
    "sec:opportunities": ("Section", "6"),
    "sec:opp-artifacts": ("Section", "6.1"),
    "sec:opp-realtosim": ("Section", "6.2"),
    "sec:opp-offline": ("Section", "6.3"),
    "sec:opp-evaluation": ("Section", "6.4"),
    "sec:opp-access": ("Section", "6.5"),
    "sec:risks": ("Section", "7"),
    "sec:risk-reliability": ("Section", "7.1"),
    "sec:risk-speed": ("Section", "7.2"),
    "sec:risk-engineering": ("Section", "7.3"),
    "sec:risk-safety": ("Section", "7.4"),
    "sec:risk-provenance": ("Section", "7.5"),
    "sec:risk-ethics": ("Section", "7.6"),
    "sec:risk-assessment": ("Section", "7.7"),
    "sec:recommendations": ("Section", "8"),
    "sec:conclusion": ("Section", "9"),
    "sec:intro-scope": ("Section", "10"),
    "sec:intro-methods": ("Section", "10"),
    
    # Appendices
    "app:eval-protocols": ("Appendix", "A"),
    "app:archive-notes": ("Appendix", "B"),
    "app:cases": ("Appendix", "C"),
}

PLURAL_NOUNS = {
    "Figure": "Figures",
    "Table": "Tables",
    "Section": "Sections",
    "Appendix": "Appendices",
}

def format_refs(keys_str, preceding_text=""):
    keys = [k.strip() for k in keys_str.split(",") if k.strip()]
    if not keys:
        return ""
    clean_prec = re.sub(r"[\s\u00a0]+", " ", preceding_text).strip()
    has_preceding_noun = False
    for noun in ["Figure", "Table", "Section", "Appendix"]:
        if re.search(r"\b" + noun + r"s?$", clean_prec, re.IGNORECASE):
            has_preceding_noun = True
            break
            
    by_noun = []
    curr_noun = None
    curr_items = []
    for k in keys:
        info = LABEL_DATA.get(k)
        if not info:
            noun, num = "Reference", k
        else:
            noun, num = info
        if noun == curr_noun:
            curr_items.append((k, num))
        else:
            if curr_items:
                by_noun.append((curr_noun, curr_items))
            curr_noun = noun
            curr_items = [(k, num)]
    if curr_items:
        by_noun.append((curr_noun, curr_items))
        
    noun_phrases = []
    for noun, items in by_noun:
        links = [f'<a href="#{k}" class="academic-ref-link">{num}</a>' if num else f'<a href="#{k}" class="academic-ref-link">{noun}</a>' for k, num in items]
        if len(links) == 1:
            item_noun = noun
            links_str = links[0]
        elif len(links) == 2:
            item_noun = PLURAL_NOUNS.get(noun, noun + "s")
            links_str = f"{links[0]} and {links[1]}"
        else:
            item_noun = PLURAL_NOUNS.get(noun, noun + "s")
            links_str = ", ".join(links[:-1]) + f", and {links[-1]}"
            
        if has_preceding_noun and len(by_noun) == 1:
            noun_phrases.append(links_str)
        else:
            if all(num == "" for _, num in items):
                noun_phrases.append(links_str)
            else:
                noun_phrases.append(f"{item_noun} {links_str}")
            
    if len(noun_phrases) == 1:
        return noun_phrases[0]
    elif len(noun_phrases) == 2:
        return f"{noun_phrases[0]} and {noun_phrases[1]}"
    else:
        return ", ".join(noun_phrases[:-1]) + f", and {noun_phrases[-1]}"

def resolve_latex_refs(html):
    # 1. Transform Pandoc reference tags
    tag_pattern = re.compile(r'<a\s+[^>]*href=\"[^\"]*\"[^>]*data-reference=\"([^\"]+)\"[^>]*>.*?</a>', re.DOTALL)
    pos = 0
    res = []
    for m in tag_pattern.finditer(html):
        start, end = m.span()
        res.append(html[pos:start])
        keys = m.group(1)
        preceding = html[max(0, start - 40):start]
        replacement = format_refs(keys, preceding)
        res.append(replacement)
        pos = end
    res.append(html[pos:])
    html = "".join(res)
    
    # 2. Catch any stray unlinked raw brackets like [fig:foo] or [sec:bar]
    def replace_stray_bracket(m):
        keys = m.group(1)
        return format_refs(keys, "")
    html = re.sub(r'\[((?:fig|tab|sec|app):[^\]]+)\]', replace_stray_bracket, html)
    
    # 3. Clean up Table captions to ensure bold numbering
    table_captions = {k: f"Table {v[1]}" for k, v in LABEL_DATA.items() if v[0] == "Table"}
    for tab_id, tab_label in table_captions.items():
        pattern = re.compile(rf'(<div id="{tab_id}"[^>]*>\s*<table[^>]*>\s*<caption>)(.*?)</caption>', re.DOTALL)
        m = pattern.search(html)
        if m:
            open_tag = m.group(1)
            cap_body = m.group(2).strip()
            if not cap_body.startswith(f"<strong>{tab_label}:</strong>") and not cap_body.startswith(f"{tab_label}:"):
                new_cap = f"{open_tag}<strong>{tab_label}:</strong> {cap_body}</caption>"
                html = html[:m.start()] + new_cap + html[m.end():]
                
    # 4. Standardize appendix headings
    html = re.sub(
        r'<h1[^>]*id="app:eval-protocols"[^>]*>\s*<span[^>]*class="header-section-number"[^>]*>[^<]+</span>\s*(.*?)</h1>',
        r'<h1 id="app:eval-protocols" class="appendix-heading"><span class="header-section-number">Appendix A ·</span> Evaluation protocols and linked components</h1>',
        html,
        flags=re.DOTALL
    )
    html = re.sub(
        r'<h1[^>]*id="app:archive-notes"[^>]*>\s*<span[^>]*class="header-section-number"[^>]*>[^<]+</span>\s*(.*?)</h1>',
        r'<h1 id="app:archive-notes" class="appendix-heading"><span class="header-section-number">Appendix B ·</span> Notes on the archive</h1>',
        html,
        flags=re.DOTALL
    )
    
    return html

def build_appendix_c_html(bib_urls, gallery_items=None, intro_html="", caption_html=""):
    if gallery_items is None:
        local_gal = os.path.join(WEBSITE_DIR, "assets/gallery.json")
        ws_gal = os.path.join(WORKSPACE, "website/assets/gallery.json")
        gallery_path = local_gal if os.path.exists(local_gal) else ws_gal
        if os.path.exists(gallery_path):
            with open(gallery_path, encoding="utf-8") as f:
                gallery_items = json.load(f)
        else:
            gallery_items = []
    rows = []
    index_path = os.path.join(WORKSPACE, "sec/a_case_index.tex")
    
    # Rank and links come only from the paper's table (sec/a_case_index.tex).
    
    if os.path.exists(index_path):
        with open(index_path, encoding="utf-8") as f:
            for line in f:
                line = line.replace('\\&', '\ue000')  # an escaped ampersand in a title is not a column separator
                m = re.match(r"^\s*([MIRX\w]+)\s*&\s*(.*?)\s*&\s*([CFSR])\s*&\s*([^&]+)\s*&\s*([^&]+)\s*&\s*([^&]+)\s*&\s*([^&]+)\s*&\s*\\citep\{([^}]+)\}\s*&\s*(.*?)\s*(?:\\\\|$)", line)
                if m:
                    gid, rank_raw, ptype, desc, author, platform, date, cite_key, code_col = (g.replace('\ue000', '\\&') for g in m.groups())
                    gid = gid.strip()
                    url = bib_urls.get(cite_key, "#")
                    code_matches = re.findall(r"\\href\{([^}]+)\}\{([^}]+)\}", code_col)
                    if code_matches:
                        code_links_list = [(cm[0].strip(), cm[1].strip()) for cm in code_matches]
                        code_url = code_links_list[0][0]
                        code_label = code_links_list[0][1]
                    else:
                        code_links_list = []
                        code_url = ""
                        code_label = "" 
                    
                    if "1" in rank_raw:
                        rank_num = 1
                        rank_badge = '<span class="badge-rank rank-1" title="Rank 1: Code Provided (Demo + Implementation Code)">Rank 1 · Code</span>'
                    elif "2" in rank_raw:
                        rank_num = 2
                        rank_badge = '<span class="badge-rank rank-2" title="Rank 2: Interactive Verification (Demo + Interactive Web Link)">Rank 2 · Interactive</span>'
                    else:
                        rank_num = 3
                        rank_badge = '<span class="badge-rank rank-3" title="Rank 3: Demonstration Only (Demonstration Media Only)">Rank 3 · Demo Only</span>'

                    rows.append({
                        "group": gid,
                        "rank_num": rank_num,
                        "rank_badge": rank_badge,
                        "type": ptype.strip(),
                        "desc": clean_desc_text(desc),
                        "author": tex_plain(latex_to_unicode(author.strip())),
                        "platform": platform.strip(),
                        "date": date.strip(),
                        "cite_key": cite_key.strip(),
                        "code_url": code_url,
                        "code_label": code_label,
                        "code_links_list": code_links_list,
                        "url": url
                    })

    table_rows_html = []
    for r in rows:
        gid = r["group"]
        rank_badge = r["rank_badge"]
        ptype = r["type"]
        desc = r["desc"]
        author = r["author"]
        plat = "Hacker News" if r["platform"] == "HN" else r["platform"]
        date = r["date"]
        url = r["url"]
        code_url = r["code_url"]
        code_label = r["code_label"]
        rank_num = r["rank_num"]

        if url and url != "#":
            desc_html = f'<a href="{url}" target="_blank" rel="noopener noreferrer" class="post-link" title="Open source post">{desc} ↗</a>'
            plat_html = f'<a href="{url}" target="_blank" rel="noopener noreferrer" class="post-platform-link">{plat}</a>'
        else:
            desc_html = desc
            plat_html = plat

        if r.get("code_links_list"):
            links = []
            for cu, cl in r["code_links_list"]:
                tip = 'Open live demo' if cl == 'demo' else 'Open linked code or resource'
                links.append(f'<a href="{cu}" target="_blank" rel="noopener noreferrer" class="post-code-link" title="{tip}">{cl or "code"} ↗</a>')
            code_html = " ".join(links)
        elif code_url:
            code_html = f'<a href="{code_url}" target="_blank" rel="noopener noreferrer" class="post-code-link" title="Open verified repository">{code_label or "code"} ↗</a>'
        else:
            code_html = '<span class="text-muted">—</span>'

        table_rows_html.append(f"""
        <tr>
          <td class="post-gid"><strong>{gid}</strong></td>
          <td class="post-rank">{rank_badge}</td>
          <td class="post-type"><span class="badge-type type-{ptype.lower()}">{ptype}</span></td>
          <td class="post-desc">{desc_html}</td>
          <td class="post-author">{author}</td>
          <td class="post-plat">{plat_html}</td>
          <td class="post-date">{date}</td>
          <td class="post-code">{code_html}</td>
        </tr>
        """)

    tbody = "\n".join(table_rows_html)
    # Keep the full, linkable index available without making every reader lay
    # out several thousand table rows before the archive controls respond.
    index_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Index of archived posts | MIT CSAIL Living Survey</title>
  <link rel="stylesheet" href="css/style.css?v=20261219-phone">
  <style>
    html, body {{ max-width: none; overflow: visible; scroll-padding-top: 0; }}
    body {{ margin: 0; padding: 0; background: white; }}
    .academic-table-card {{ margin: 0; border: 0; box-shadow: none; overflow: visible; }}
    .academic-table-card table.academic-table {{ min-width: 820px; table-layout: fixed; }}
    @media (max-width: 760px) {{
      .academic-table-card table.academic-table {{ display: block !important; min-width: 0; }}
      .post-index-table thead {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }}
      .post-index-table tbody {{ display: block; }}
      .post-index-table tbody tr {{
        display: flex; align-items: center; gap: .4rem; flex-wrap: wrap; padding: .8rem;
        border-bottom: 1px solid var(--border-line); content-visibility: auto; contain-intrinsic-block-size: auto 155px;
      }}
      .post-index-table tbody tr td {{ padding: 0; border: 0; font-size: .83rem; }}
      .post-index-table tbody tr .post-desc {{ flex-basis: 100%; }}
    }}
    .post-index-table th {{ position: sticky; top: 0; z-index: 1; }}
    .post-index-table td {{ overflow-wrap: anywhere; }}
  </style>
</head>
<body>
  <main class="academic-table-card" aria-label="Index of archived posts">
          <table class="academic-table post-index-table">
            <thead>
              <tr>
                <th style="width: 65px;">Case</th>
                <th style="width: 116px;">Evidence Rank</th>
                <th style="width: 55px;">Type</th>
                <th>Post Description / Excerpt</th>
                <th style="width: 120px;">Author</th>
                <th style="width: 90px;">Platform</th>
                <th style="width: 95px;">Date</th>
                <th style="width: 110px;">Code / Link</th>
              </tr>
            </thead>
            <tbody>
              {tbody}
            </tbody>
          </table>
  </main>
</body>
</html>
"""
    index_doc = re.sub(r"(?m)^[ \t]+$", "", index_doc)
    index_src = "post-index.html?v=" + hashlib.sha256(index_doc.encode()).hexdigest()[:12]
    with open(os.path.join(WEBSITE_DIR, "post-index.html"), "w", encoding="utf-8") as f:
        f.write(index_doc)

    return f"""
    <section class="appendix-section" id="app:cases">
      <h1 class="appendix-heading"><span class="header-section-number">Appendix {LABEL_DATA.get("app:cases", ("Appendix", "C"))[1]} ·</span> Index of archived posts</h1>
      {intro_html}

      <div class="gallery-callout-panel">
        <div class="callout-header">
          <span class="callout-tag">Interactive Archive Explorer</span>
          <h4>Explore All {len(gallery_items)} Cases Filtered by Evidence Rank</h4>
        </div>
        <p>Alongside the table below, the Case Archive tab lets you filter all {len(gallery_items)} cases by Evidence Rank (Rank 1 Code, Rank 2 Interactive, Rank 3 Media Only), domain (3D, CAD, Robotics, Animation, Reverse Engineering, Audio, Video), model, and keyword. Demo media, linked code, and benchmark tables are maintained at <a href="https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics" target="_blank" rel="noopener noreferrer" style="color: var(--mit-red); font-weight: 600; text-decoration: underline;">Frank-ZY-Dou/awesome-ai-3d-modeling-robotics ↗</a>.</p>
        <div style="display: flex; gap: 0.75rem; flex-wrap: wrap; margin-top: 0.75rem;">
          <button class="btn-callout-switch" onclick="switchView('view-gallery');">
            <span>Explore Cases in Interactive Gallery →</span>
          </button>
          <a href="https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics" target="_blank" rel="noopener noreferrer" class="btn-callout-switch" style="background: transparent; color: var(--ink-primary); border: 1px solid var(--border-line); text-decoration: none;">
            <span>Open Repository on GitHub ↗</span>
          </a>
        </div>
      </div>

      <div class="academic-table-card" id="tab:index">
        <div class="table-caption"><strong>Table {LABEL_DATA.get("tab:index", ("Table", "7"))[1]}:</strong> {caption_html}</div>
        <a class="index-full-link" href="{index_src}" target="_blank" rel="noopener">Open all {len(table_rows_html):,} posts in a new tab ↗</a>
        <iframe class="post-index-frame" title="Archived posts by case and source type" src="{index_src}" loading="lazy"></iframe>
      </div>
    </section>
    """

def archive_readme_path():
    """Use the explicit override, otherwise look for a sibling archive checkout."""
    override = os.environ.get("SURVEY_ARCHIVE_README")
    if override:
        return os.path.abspath(os.path.expanduser(override))
    return os.path.join(os.path.dirname(WORKSPACE), "awesome-ai-3d-modeling-robotics", "README.md")


def fetch_awesome_readme():
    local_awesome = archive_readme_path()
    cached_path = os.path.join(WEBSITE_DIR, "awesome_readme.md")
    if os.path.exists(local_awesome):
        try:
            with open(local_awesome, 'r', encoding='utf-8') as f:
                content = f.read()
            with open(cached_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print("Successfully loaded fresh README.md from local awesome repository!")
            return content
        except Exception as e:
            print(f"Warning: Could not read local awesome README ({e})")

    url = f"https://raw.githubusercontent.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics/main/README.md?_t={int(time.time())}"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'})
        with urllib.request.urlopen(req, timeout=10) as response:
            content = response.read().decode('utf-8')
            with open(cached_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print("Successfully fetched fresh README.md from awesome repository!")
            return content
    except Exception as e:
        print(f"Warning: Could not fetch remote README.md ({e}), falling back to local copy.")
        if os.path.exists(cached_path):
            with open(cached_path, 'r', encoding='utf-8') as f:
                return f.read()
        return ""

def get_gallery_items(cases, readme_text=None):
    if not readme_text:
        readme_text = fetch_awesome_readme()
        if not readme_text:
            cached_path = os.path.join(WEBSITE_DIR, "awesome_readme.md")
            if os.path.exists(cached_path):
                with open(cached_path, 'r', encoding='utf-8') as f:
                    readme_text = f.read()

    RAW_GITHUB_PAGES = "https://frank-zy-dou.github.io/awesome-ai-3d-modeling-robotics/"
    RAW_GITHUB_BASE = "https://raw.githubusercontent.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics/main/"
    sections = re.split(r"\n##\s+", readme_text)
    items = []
    # The last three only end the field before them: M113, R40 and R50 put them on the Model line.
    field_keys = ["Model:", "Code:", "Demo:", "Setting:", "Input:", "Tools:", "Archived copy:", "Original video:", "Follow-up:", "Also shared by:", "Links:"]

    for sec in sections:
        sec_lines = sec.strip().split("\n")
        sec_title = sec_lines[0].strip()
        domain = None
        if "3D Modeling" in sec_title:
            domain = "3d"
        elif "Industrial Design" in sec_title or "CAD" in sec_title:
            domain = "cad"
        elif "Robot Control" in sec_title:
            domain = "robotics"
        elif "Animation" in sec_title:
            domain = "animation"
        elif "Reverse Engineering" in sec_title:
            domain = "reverse"
        elif sec_title.strip() == "Audio":
            domain = "audio"
        elif sec_title.strip() == "Video Generation":
            domain = "video"
        if not domain:
            continue

        # Subsections within the domain
        subsections = re.findall(r"(### [^\n]+)(.*?)(?=\n### |\n## |\Z)", sec, re.DOTALL)
        for sub_header, sub_body in subsections:
            sub_title = re.sub(r"^###\s+", "", sub_header).strip()
            rows = re.findall(r"^\|\s*<a name=\"case-([^\"]+)\"></a>\s*(.*?)\s*\|\s*(.*?)\s*\|$", sub_body, re.MULTILINE)
            for cid, preview_html, desc_cell in rows:
                gid = cid.upper()
                
                # 1. Preview media
                img_m = re.search(r"<img\s+src=\"([^\"]+)\"", preview_html)
                rel_img = img_m.group(1) if img_m else ""
                
                href_m = re.search(r"<a\s+href=\"([^\"]+)\"", preview_html)
                preview_href = href_m.group(1) if href_m else ""
                
                # 2. Parse desc_cell lines
                parts = [p.strip() for p in desc_cell.split("<br>") if p.strip()]
                title = re.sub(r"^\*\*(.*?)\*\*$", r"\1", parts[0]).strip() if parts else f"Case {gid}"
                
                author_raw = parts[1] if len(parts) > 1 else ""
                author_links = re.findall(r"\[(.*?)\]\((.*?)\)", author_raw)
                if author_links:
                    author = author_links[0][0].strip()
                    source_url = author_links[0][1].strip()
                else:
                    author = author_raw.split(",")[0].strip() or "Community Contributor"
                    source_url = preview_href or "#"
                # further authors on the same head line (e.g. X05, X07, M168) are credited too
                coauthors = [(n.strip(), u.strip()) for n, u in author_links[1:]]
                    
                platform = "X"
                if "linkedin.com" in source_url:
                    platform = "LinkedIn"
                elif "youtube.com" in source_url or "youtu.be" in source_url:
                    platform = "YouTube"
                elif "reddit.com" in source_url:
                    platform = "Reddit"
                elif "bilibili.com" in source_url:
                    platform = "Bilibili"
                elif "news.ycombinator.com" in source_url:
                    platform = "Hacker News"
                elif "arxiv.org" in source_url:
                    platform = "arXiv"
                elif "github.com" in source_url:
                    platform = "GitHub"
                elif "x.com" in source_url or "twitter.com" in source_url:
                    platform = "X"
                elif source_url.startswith("http"):
                    # a page on the author's own site (e.g. sael.net): show its host, not "X"
                    platform = re.sub(r"^https?://(www\.)?", "", source_url).split("/")[0]
                    
                # 3. Description text (the commentary / notes before the field line)
                desc = ""
                for p in parts[2:]:
                    if not any(k in p for k in ["Model:", "Code:", "Demo:", "Tools:", "Archived copy:", "Original video:", "Follow-up:", "Also shared by:", "Links:", "Questioned:"]):
                        desc = p
                        break
                if not desc:
                    desc = title
                    
                # 4. Strict Field-Based Parsing (do NOT split by " · ")
                model_parts = [p for p in parts if "Model:" in p]
                model_line = model_parts[0] if model_parts else ""
                
                fields = {}
                if model_line:
                    found_keys = []
                    for k in field_keys:
                        pos = model_line.find(k)
                        if pos != -1:
                            found_keys.append((pos, k))
                    found_keys.sort(key=lambda x: x[0])
                    
                    for i, (pos, k) in enumerate(found_keys):
                        start = pos + len(k)
                        end = found_keys[i+1][0] if i + 1 < len(found_keys) else len(model_line)
                        raw_val = model_line[start:end].strip()
                        raw_val = re.sub(r"\s*·\s*$", "", raw_val).strip()
                        fields[k.rstrip(":")] = raw_val
                        
                # A result challenged in public carries a "**Questioned:**" line under the author (maintainer request,
                # 2026-12-19: "对于那些有质疑的贴一个小小的label", "要给人提醒：请注意质疑"). The card gets a label, the viewer a reminder.
                q_part = next((p for p in parts if re.match(r"\s*(?:\*\*)?Questioned:", p)), "")
                questioned = re.sub(r"^\s*(?:\*\*)?Questioned:(?:\*\*)?\s*", "", q_part).strip()

                # Extract code url & label
                code_url = ""
                code_label = "Code"
                code_url2 = ""
                code_label2 = ""
                code_val = fields.get("Code", "")
                if code_val:
                    cms = re.findall(r"\[(.*?)\]\((.*?)\)", code_val)
                    if cms:
                        code_label = cms[0][0].strip()
                        code_url = cms[0][1].strip()
                        if len(cms) > 1:
                            code_label2 = cms[1][0].strip()
                            code_url2 = cms[1][1].strip()
                        
                # Extract demo url & label
                demo_url = ""
                demo_label = "Interactive Demo"
                demo_val = fields.get("Demo", "")
                if demo_val:
                    dm = re.search(r"\[(.*?)\]\((.*?)\)", demo_val)
                    if dm:
                        demo_label = dm.group(1).strip()
                        demo_url = dm.group(2).strip()
                        
                # The case viewer shows these as plain text, so keep only a link's text.
                model_name = re.sub(r"\[([^\]]+)\]\([^)\s]+\)", r"\1", fields.get("Model", ""))
                tools_name = re.sub(r"\[([^\]]+)\]\([^)\s]+\)", r"\1", fields.get("Tools", ""))
                archived_val = fields.get("Archived copy") or fields.get("Original video", "")
                
                # Extract video url
                video_url = ""
                if preview_href.endswith(".mp4"):
                    video_url = preview_href
                elif archived_val:
                    vm = re.search(r"\((https://[^\s)]+\.mp4(?:\?[^)\s]*)?)\)", archived_val)
                    if vm:
                        video_url = vm.group(1).strip()
                        
                # Rank determination:
                # 有 Code: 是第一档，只有 Demo: 是第二档，两者都没有是第三档
                if code_url:
                    rank_num = 1
                    rank = "rank-1"
                    rank_label = "RANK 1 · CODE"
                    rank_title = "Rank 1 · Public implementation"
                elif demo_url:
                    rank_num = 2
                    rank = "rank-2"
                    rank_label = "RANK 2 · INTERACTIVE"
                    rank_title = "Rank 2 · Interactive demo"
                else:
                    rank_num = 3
                    rank = "rank-3"
                    rank_label = "RANK 3 · DEMO ONLY"
                    rank_title = "Rank 3 · Recorded media"
                    
                # Image handling
                local_img = f"assets/gallery/{cid.lower()}.jpg"
                if cid.lower() != "i05" and os.path.exists(os.path.join(WEBSITE_DIR, local_img)):
                    display_img = local_img
                elif rel_img and cid.lower() != "i05":
                    display_img = RAW_GITHUB_PAGES + rel_img
                else:
                    display_img = ""
                    
                remote_fallback_img = RAW_GITHUB_PAGES + rel_img if rel_img else display_img
                
                items.append({
                    "order_index": len(items),
                    "id": gid,
                    "domain": domain,
                    "subsection": sub_title,
                    "rank_num": rank_num,
                    "rank": rank,
                    "rank_label": rank_label,
                    "rank_title": rank_title,
                    "title": title,
                    "author": author,
                    "coauthors": coauthors,
                    "source_url": source_url,
                    "platform": platform,
                    "desc": desc,
                    "img_url": display_img,
                    "remote_img": remote_fallback_img,
                    "rel_img": rel_img,
                    "video_url": video_url,
                    **({"animation_url": preview_href} if re.fullmatch(
                        r"https://raw\.githubusercontent\.com/[\w.-]+/[\w.-]+/[0-9a-f]{40}/[\w./-]+\.gif",
                        preview_href) else {}),
                    "code_url": code_url,
                    "code_label": code_label,
                    "code_url2": code_url2,
                    "code_label2": code_label2,
                    "demo_url": demo_url,
                    "demo_label": demo_label,
                    "model": model_name,
                    "model_labels": model_labels(model_name, gid),
                    **{key.lower(): fields[key] for key in ("Setting", "Input") if fields.get(key)},
                    "tools": tools_name,
                    **({"questioned": questioned} if questioned else {})
                })

    tag_game_cases(items)
    # Curated order preserved: "README 里每个小节的顺序已经是按档位排好的，网站照原顺序展示即可。"
    # DO NOT sort globally by rank_num.
    try:
        with open(os.path.join(WEBSITE_DIR, "assets/gallery.json"), "w", encoding="utf-8") as f:
            json.dump(items, f, indent=2)
    except Exception as e:
        print("Warning: could not write gallery.json:", e)

    return items

BENCH_AREAS = (
    # URL key, label in the filter, heading in the source archive.
    ("robotics", "Robotics & embodied AI", "Robotics and embodied"),
    ("spatial", "3D, CAD & spatial reasoning", "3D, CAD and spatial"),
    ("media", "Video & audio", "Video and audio understanding"),
    ("reverse", "Reverse engineering", "Reverse engineering of programs"),
    ("behavior", "Computer use & behavior", "Computer use and model behavior"),
)


def benchmark_sections(readme_text):
    """Keep the headings, filter labels and links aligned as new tables appear."""
    content = readme_text.split("\n## Benchmarks\n", 1)[1].split("\n## ", 1)[0]
    sections = re.split(r"\n### +", content)[1:]
    headings = [body.partition("\n")[0].strip() for body in sections]
    if headings != [heading for _, _, heading in BENCH_AREAS]:
        raise ValueError(f"Unexpected benchmark headings: {headings}")
    return sections


def count_benchmark_rows(readme_text):
    return tuple(sum(line.startswith("| ") and not line.startswith("| Evaluation |")
                     for line in section.splitlines())
                 for section in benchmark_sections(readme_text))


# Some result cells discuss missing rows, registration, a different task or
# contradictory figures. A model name alone is insufficient for the quick filter.
GPT63_COVERAGE_NOTES = (
    "Embodied First Exam (exam data", "RoboColiseum Season II", "RoboColosseum, Open track",
    "RoboShadow, RS-Exam", "Design Arena, 3D Design board", "VoxelBench (live arena",
    "AA-3D v1.0", "LLM 3D Worlds Arena", "BenchCAD 2.1 Core on Kaggle",
)


def has_gpt63_result(cells):
    """Match a reported result for the task in this row, excluding coverage-only entries."""
    if cells[0].startswith(GPT63_COVERAGE_NOTES):
        return False
    comparison = re.sub(r'https?://\S+', '', cells[3])
    return bool(re.search(r'\bGPT[ -]?6\.3\s+Astra\b', comparison, re.I)
                and re.search(r'\d', re.sub(r'GPT[ -]?6\.3', '', comparison, flags=re.I)))


def benchmark_table_html(lines, domain_of):
    from html import unescape
    def cell(markdown):
        # Only the four inline HTML elements used by the archive are needed here.
        def link(match):
            label, url = match.groups()
            if url.startswith("#case-"):
                cid = url[6:].upper()
                domain = domain_of.get(cid)
                if domain and re.fullmatch(r'[A-Z]\d+', cid):
                    return (f'<a class="academic-link" href="#case-{cid.lower()}" '
                            f'onclick="openArchiveCase(\'{cid}\', \'{domain}\'); return false;">'
                            f'{label} {cid}</a>')
            if url.startswith(("http://", "https://")):
                return (f'<a class="academic-link" href="{url}" target="_blank" '
                        f'rel="noopener noreferrer">{label}<span aria-hidden="true">&nbsp;↗</span></a>')
            return label
        out = html_escape(unescape(markdown), quote=True)
        out = re.sub(r'&lt;(/?(?:br|code|details|summary))&gt;', r'<\1>', out)
        out = re.sub(r'\[([^\]]+)\]\(((?:https?://|#)(?:[^()\s]|\([^()\s]*\))+)\)', link, out)
        out = re.sub(r'\x60([^\x60]+)\x60', r'<code>\1</code>', out)
        return re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', out)

    rows = []
    for line in lines:
        if not line.startswith('| ') or line.startswith('| Evaluation |'):
            continue
        columns = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(columns) != 6:
            raise ValueError(f"Expected six benchmark fields for {columns[0]}")
        title, setting, original, comparison, author, source = map(cell, columns)
        # A search result must carry its own source when the adjacent rows disappear.
        if '<a ' not in source or author.lower() in ('same', 'as above', ''):
            raise ValueError(f"Missing standalone benchmark attribution for {columns[0]}")
        match = has_gpt63_result(columns)
        label = '<span class="bench-tag">GPT-6.3</span>' if match else ''
        result = re.sub(r'\bGPT-6\.3 Astra\b', r'<strong>\g<0></strong>', comparison)
        baseline = (f'<div class="bench-original"><b>GPT-6 Astra</b> {original}</div>'
                    if columns[2].lower() not in ('not tested', 'not evaluated', 'not listed', 'not reported', 'n/a', '–', '-') else '')
        rows.append(f'''
          <tr data-gpt63="{int(match)}">
            <th scope="row"><div class="bench-name">{title}</div>{label}
              <details class="bench-method"><summary>Test setup</summary><div>{setting}</div></details>
            </th>
            <td class="bench-comparison"><div class="bench-results">{result}</div>{baseline}</td>
            <td class="benchmark-source-cell"><div class="bench-links">{source}</div><div class="bench-by">{author}</div></td>
          </tr>''')
    return "".join(rows), cell


def build_benchmarks_section_html(readme_text):
    sections = benchmark_sections(readme_text)
    domain_of = {}
    current = None
    domain_names = {'3D Modeling': '3d', 'Industrial Design and CAD': 'cad', 'Robot Control': 'robotics',
                    'Animation': 'animation', 'Reverse Engineering': 'reverse', 'Audio': 'audio', 'Video Generation': 'video'}
    for line in readme_text.splitlines():
        if line.startswith('## '):
            current = domain_names.get(line[3:].strip())
        case = re.search(r'name="case-([a-z0-9]+)"', line)
        if case and current:
            domain_of[case.group(1).upper()] = current

    counts = count_benchmark_rows(readme_text)
    tabs, groups, notes = [], [], []
    n63 = 0
    for (slug, name, _), body, expected in zip(BENCH_AREAS, sections, counts):
        table_lines, _, coverage = body.partition('Notes on coverage:')
        rows, inline = benchmark_table_html(table_lines.splitlines(), domain_of)
        count = rows.count('<tr data-gpt63=')
        if count != expected:
            raise ValueError(f"{name} has {count} rows, expected {expected}")
        n63 += rows.count('data-gpt63="1"')
        title = html_escape(name)
        tabs.append(f'<button type="button" data-area="{slug}" aria-pressed="false">{title} <b>{count}</b></button>')
        notes.extend(f'<li>{inline(s[2:])}</li>' for s in coverage.splitlines() if s.startswith('- '))
        groups.append(f'''
          <section class="bench-group" data-section="{slug}" aria-labelledby="bench-{slug}">
            <h3 id="bench-{slug}">{title} <span class="bench-count">{count}</span></h3>
            <table class="academic-table benchmark-table" aria-labelledby="bench-{slug}">
              <thead><tr><th scope="col">Evaluation</th><th scope="col">Reported results</th>
              <th scope="col">Source and date</th></tr></thead>
              <tbody>{rows}</tbody>
            </table>
          </section>''')
    total = sum(counts)
    return f'''
        <div id="benchmarks-section">
          <a id="benchmarks"></a>
          <div class="survey-section-head">
            <h2 class="panel-section-title">Benchmarks <span>{total}</span></h2>
            <p>Compare reported scores, sample sizes and test conditions. Each entry links to its source.</p>
          </div>
          <div class="bench-controls" aria-label="Benchmark filters">
            <div class="bench-toolbar">
              <input id="bench-search" type="search" aria-label="Search benchmarks" placeholder="Search by evaluation, task, model or author" autocomplete="off">
              <button type="button" id="bench-63" aria-pressed="false">GPT-6.3 results <b>{n63}</b></button>
            </div>
            <div class="bench-areas" role="group" aria-label="Filter benchmarks by area">
              <button type="button" data-area="all" aria-pressed="true">All areas <b>{total}</b></button>
              {''.join(tabs)}
            </div>
          </div>
          <div class="bench-status">
            <output id="bench-status" aria-live="polite">{total} evaluations</output>
            <button type="button" id="bench-reset" hidden>Clear filters</button>
            <button type="button" id="bench-methods" aria-pressed="false">Show all test setups</button>
          </div>
          <details class="bench-guide">
            <summary>How to read these results</summary>
            <p>These tables include formal benchmarks, live votes and small tests by individual authors. Compare results within a row after checking the task, tools, effort and sample size. Each date refers to the source or the day the board was read.</p>
            <p>The GPT-6.3 filter selects entries with a reported outcome for the named task. It leaves out pending runs, mentions of missing scores and unresolved discrepancies. Some results come from author reports or development branches. The original GPT-6 Astra has its own label when a result is available.</p>
            <p>Use <strong>Test setup</strong> to inspect the conditions. For the survey’s assessment of the evidence, see <a href="#sec:evaluation">Section 5</a> and <a href="#app:eval-protocols">Appendix A</a>.</p>
            {('<ul>' + ''.join(notes) + '</ul>') if notes else ''}
          </details>
          <div id="bench-empty" hidden>No evaluations match these filters. <button type="button" id="bench-show-all">Show all evaluations</button></div>
          {''.join(groups)}
        </div>
    '''


def archive_coverage_html(items):
    names = [('3d', '3D modeling'), ('cad', 'Industrial design & CAD'), ('robotics', 'Robot control'),
             ('animation', 'Animation'), ('reverse', 'Reverse engineering'), ('audio', 'Audio'), ('video', 'Video generation')]
    rows = []
    for slug, label in names:
        by_rank = collections.Counter(x['rank_num'] for x in items if x['domain'] == slug)
        rows.append(f'''<tr><th scope="row"><button type="button" onclick="openArchiveDomain('{slug}')">{html_escape(label)}</button></th>
            <td>{by_rank[1]}</td><td>{by_rank[2]}</td><td>{by_rank[3]}</td><td>{sum(by_rank.values())}</td></tr>''')
    counts = collections.Counter(x['rank_num'] for x in items)
    return f'''<details class="archive-coverage">
        <summary>Case counts by domain and evidence rank</summary>
        <p>Ranks describe what readers can inspect. A code release alone does not establish that the reported result can be reproduced.</p>
        <div class="table-container"><table class="academic-table">
          <thead><tr><th scope="col">Domain</th><th scope="col">Code</th><th scope="col">Interactive</th><th scope="col">Media only</th><th scope="col">All</th></tr></thead>
          <tbody>{''.join(rows)}</tbody><tfoot><tr><th scope="row">Total</th><td>{counts[1]}</td><td>{counts[2]}</td><td>{counts[3]}</td><td>{len(items):,}</td></tr></tfoot>
        </table></div>
    </details>'''


def featured_cases_html(items):
    examples = (('M558', '3D modeling', 'A cloud forest'), ('I62', 'Design & CAD', 'A 3D typing test'),
                ('R133', 'Robot control', 'Two arms, one cube'), ('A117', 'Animation', 'A paper courtyard'),
                ('E03', 'Reverse engineering', 'From scan to CAD'), ('S114', 'Audio', 'A marble orchestra'),
                ('V03', 'Video generation', 'A walk into the garden'))
    archive = {item['id']: item for item in items}
    links = []
    for cid, name, caption in examples:
        case = archive[cid]
        label = html_escape(f"Open case {cid} by {case['author']}")
        links.append(f'''<a href="#case-{cid.lower()}" class="feature-case" aria-label="{html_escape(caption)}. {label}"
              onclick="openArchiveCase('{cid}', '{case['domain']}'); return false;">
              <img src="{html_escape(case['img_url'])}" alt="" width="320" height="200" decoding="async">
              <span>{html_escape(name)}</span><strong>{html_escape(caption)}</strong></a>''')
    return ''.join(links)


def remove_macro(text, name):
    target = "\\" + name + "{"
    while target in text:
        start = text.find(target)
        idx = start + len(target)
        depth = 1
        while idx < len(text) and depth > 0:
            if text[idx] == "{":
                depth += 1
            elif text[idx] == "}":
                depth -= 1
            idx += 1
        text = text[:start] + text[idx:]
    return text

def unwrap_macro(text, name):
    target = "\\" + name + "{"
    while target in text:
        start = text.find(target)
        idx = start + len(target)
        depth = 1
        inner_start = idx
        while idx < len(text) and depth > 0:
            if text[idx] == "{":
                depth += 1
            elif text[idx] == "}":
                depth -= 1
            idx += 1
        inner_content = text[inner_start:idx-1]
        text = text[:start] + inner_content + text[idx:]
    return text

def enhance_academic_tables(content):
    pattern = re.compile(
        r'<div id="(tab:[^"]+)">\s*<table[^>]*>(.*?)</table>\s*</div>(?:\s*<div class="minipage">\s*(<p><em>Human involvement[^<]+</em>.*?</p>)\s*</div>)?',
        re.DOTALL
    )

    def repl(m):
        tab_id = m.group(1)
        inner = m.group(2)
        note_html = m.group(3)
        caption_match = re.search(r'<caption>(.*?)</caption>', inner, re.DOTALL)
        caption_html = caption_match.group(1).strip() if caption_match else ""
        if caption_html and not re.match(r'^\s*<strong>Table', caption_html, re.I):
            label_info = LABEL_DATA.get(tab_id)
            if label_info:
                caption_html = f"<strong>{label_info[0]} {label_info[1]}:</strong> {caption_html}"
        inner = re.sub(r'<caption>.*?</caption>', '', inner, count=1, flags=re.DOTALL)
        inner = re.sub(r'<colgroup>.*?</colgroup>', '', inner, flags=re.DOTALL)
        inner = inner.strip()
        note_block = f'<div class="table-card-note">{note_html}</div>' if note_html else ''
        return f'''<div class="academic-table-card" id="{tab_id}">
  <div class="table-caption">{caption_html}</div>
  <div class="table-scroll-container">
    <table class="academic-table">
      {inner}
    </table>
  </div>
  {note_block}
</div>'''

    return pattern.sub(repl, content)

def build_latex_gallery_figure_html(fig_id, fig_num_str, caption_html, tex_file, domain_key, gallery_data_by_id):
    """One figure per domain; each \\gallerycat{heading}{count} row in the LaTeX starts a category panel."""
    tex_path = os.path.join(WORKSPACE, tex_file)
    content = ""
    if os.path.exists(tex_path):
        with open(tex_path, encoding='utf-8') as f:
            content = f.read()

    def tex_title(t):
        t = t.replace("``", "\u201c").replace("''", "\u201d").replace("\\ ", " ")
        t = t.replace("\\c{t}", "\u021b").replace("$\\pi_{0.5}$", "\u03c00.5")
        return re.sub(r"\\[a-zA-Z]+\{([^{}]*)\}", r"\1", t).strip()

    def card(img, short_title=None):
        gid = re.sub(r'\.(jpg|png)$', '', img, flags=re.I).upper()
        item = gallery_data_by_id.get(gid, {})
        author = item.get('author', '')
        title_text = short_title or item.get('title', '')
        author_short = author.split('(')[0].strip() if author else gid
        return f'''
        <div class="gallery-tile-card" role="button" tabindex="0" onclick="openArchiveCase('{gid}', '{domain_key}')" title="{html_escape(gid + ': ' + title_text)} (open in Case Archive)">
          <div class="gallery-tile-thumb-wrap">
            <img src="assets/panels/{img}" alt="{html_escape(gid + ': ' + title_text)}" loading="lazy">
            <span class="gallery-tile-gid">{gid}</span>
          </div>
          <div class="gallery-tile-meta">
            <div class="gallery-tile-author">{author_short}</div>
            <div class="gallery-tile-title">{title_text}</div>
          </div>
        </div>'''

    groups = []
    for seg in re.split(r'\\gallerycat\{', content)[1:]:
        m = re.match(r'([^{}]*)\}\{([^{}]*)\}', seg)
        imgs = re.findall(r'figures/gallery/([^}\s]+)', seg)
        titles = [tex_title(t) for t in re.findall(r'\\gallerytitle\{(.*?)\}\s*(?=&|\\\\)', seg)]
        groups.append((m.group(1).strip() if m else '', m.group(2).strip() if m else '',
                       imgs, titles if len(titles) == len(imgs) else [None] * len(imgs)))
    if not groups:
        imgs = re.findall(r'figures/gallery/([^}\s]+)', content)
        groups = [('', '', imgs, [None] * len(imgs))]
    n_tiles = sum(len(g[2]) for g in groups)
    panels = []
    for heading, count, imgs, titles in groups:
        head = (f'<div class="gallery-cat-heading">{html_escape(heading)}'
                f'<span class="gallery-cat-count">{html_escape(count)}</span></div>') if heading else ''
        panels.append(head + '<div class="gallery-tiles-grid">' + "\n".join(card(i, t) for i, t in zip(imgs, titles)) + '</div>')

    return f'''
    <figure class="academic-figure figure-gallery-figure" id="{fig_id}">
      <div class="gallery-tiles-header">
        <div class="gallery-tiles-tag">Archived Case Panel · Figure {fig_num_str}</div>
        <div class="gallery-tiles-count">{n_tiles} Archived Cases</div>
      </div>
      {"".join(panels)}
      <figcaption>
        {caption_html}
      </figcaption>
      <div class="gallery-figure-actions">
        <button class="btn-callout-switch" onclick="openArchiveDomain('{domain_key}')">
          <span>Explore All {"REVERSE ENGINEERING" if domain_key == "reverse" else "VIDEO GENERATION" if domain_key == "video" else domain_key.upper()} Cases in Interactive Gallery →</span>
        </button>
      </div>
    </figure>
    '''

def _intrinsic_image_size(path):
    """Return (width, height) in CSS px for local PNG/JPEG/SVG files, or None."""
    try:
        with open(path, 'rb') as f:
            head = f.read(64 * 1024)
    except OSError:
        return None
    if head[:8] == b'\x89PNG\r\n\x1a\n' and head[12:16] == b'IHDR':
        return int.from_bytes(head[16:20], 'big'), int.from_bytes(head[20:24], 'big')
    if head[:2] == b'\xff\xd8':
        i = 2
        while i + 9 < len(head):
            if head[i] != 0xFF:
                i += 1
                continue
            marker = head[i + 1]
            seg_len = int.from_bytes(head[i + 2:i + 4], 'big')
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                return int.from_bytes(head[i + 7:i + 9], 'big'), int.from_bytes(head[i + 5:i + 7], 'big')
            i += 2 + seg_len
        return None
    if path.lower().endswith('.svg'):
        text = head.decode('utf-8', 'ignore')
        tag = re.search(r'<svg\b[^>]*>', text)
        if not tag:
            return None
        unit_px = {'': 1.0, 'px': 1.0, 'pt': 4 / 3, 'in': 96.0, 'cm': 96 / 2.54, 'mm': 96 / 25.4}
        dims = []
        for attr in ('width', 'height'):
            m = re.search(r'\b' + attr + r'="([\d.]+)(px|pt|in|cm|mm)?"', tag.group(0))
            if m:
                dims.append(float(m.group(1)) * unit_px[m.group(2) or ''])
        if len(dims) == 2:
            return round(dims[0]), round(dims[1])
        vb = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', tag.group(0))
        if vb:
            return round(float(vb.group(1))), round(float(vb.group(2)))
    return None


def add_intrinsic_image_sizes(html):
    """Stamp width/height on local <img> tags so lazy images reserve their space.
    Without this, figures that load while the reader jumps through the paper push
    anchor targets down and TOC links land in the wrong place."""
    def repl(m):
        tag = m.group(0)
        if re.search(r'\swidth=', tag):
            return tag
        src = re.search(r'\ssrc="([^"]+)"', tag)
        if not src or '://' in src.group(1):
            return tag
        size = _intrinsic_image_size(os.path.join(WEBSITE_DIR, src.group(1)))
        if not size or not size[0] or not size[1]:
            if src.group(1).startswith("assets/panels/"):
                raise ValueError(f"Missing or unreadable case panel: {src.group(1)}")
            return tag
        return tag[:4] + ' width="%d" height="%d"' % size + tag[4:]
    html = re.sub(r'<img\b[^>]*>', repl, html)

    # Vector figures keep the size they have in the PDF relative to the text width
    # (fairmeta \textwidth = 16 cm = 605 px), instead of their intrinsic pixel size.
    def vector_wrap(m):
        pct = min(100.0, int(m.group(2)) / 605.0 * 100.0)
        return (f'<div class="figure-img-wrap figure-img-wrap--vector" style="width: {pct:.1f}%;">'
                + m.group(1))
    return re.sub(r'<div class="figure-img-wrap">(\s*<img width="(\d+)" height="\d+" src="assets/figures/[^"]+\.svg")',
                  vector_wrap, html)


def normalize_latex_tables_for_pandoc(tex):
    r"""Rewrite table constructs that pandoc's LaTeX reader mangles.

    - `>{\raggedright\arraybackslash}` column prefixes make pandoc drop the first
      token of every cell ("288 videos" -> "videos", "0.497 (rank 3)" -> "(rank 3)")
      and blank every \multicolumn row. HTML cells are left-aligned anyway.
    - longtable \endfirsthead/\endhead/\endfoot blocks become duplicated header and
      empty body rows; keep the first header and move the \endlastfoot notes to the end.
    - `\\*` (no page break) row ends leak a literal "*".
    """
    tex = re.sub(r'>\{\\raggedright\\arraybackslash\}', '', tex)
    tex = tex.replace('\\arraybackslash', '')

    def fix_longtable(m):
        body = m.group(0)
        if '\\endfirsthead' in body and '\\endlastfoot' in body:
            head, rest = body.split('\\endfirsthead', 1)
            if '\\endhead' in rest:
                rest = rest.split('\\endhead', 1)[1]
            if '\\endfoot' in rest:
                rest = rest.split('\\endfoot', 1)[1]
            lastfoot, rest = rest.split('\\endlastfoot', 1)
            lastfoot = lastfoot.replace('\\bottomrule', '').replace('\\midrule', '')
            rest = rest.replace('\\end{longtable}', lastfoot + '\n\\end{longtable}')
            body = head + rest
        return body

    tex = re.sub(r'\\begin\{longtable\}.*?\\end\{longtable\}', fix_longtable, tex, flags=re.S)
    # \multicolumn{N}{@{}p{\linewidth}@{}}{...} -> plain left-aligned span
    tex = re.sub(r'\\multicolumn\{(\d+)\}\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', r'\\multicolumn{\1}{l}', tex)
    tex = re.sub(r'\\\\\*', r'\\\\', tex)
    return tex


def convert_paper_html(bib_urls=None):
    if bib_urls is None:
        bib_urls = parse_bib_urls()

    # Figure / table / section numbers follow the paper's current sources
    computed = compute_label_numbers()
    changed = {k: (LABEL_DATA.get(k), v) for k, v in computed.items() if LABEL_DATA.get(k) not in (None, v)}
    if changed:
        print("Numbering updated from the paper:", ", ".join(f"{k} {a[1]}->{b[1]}" for k, (a, b) in changed.items()))
    LABEL_DATA.update(computed)

    sections = [
        "sec/0_abstract.tex",
        "sec/0_summary.tex",
        "sec/1_intro.tex",
        "sec/1a_related.tex",
        "sec/2_interfaces.tex",
        "sec/3_capabilities.tex",
        "sec/4_evaluation.tex",
        "sec/5a_opportunities.tex",
        "sec/5_risks.tex",
        "sec/6_recommendations.tex",
        "sec/7_conclusion.tex",
        "sec/8_methods.tex",
        "sec/a_protocols.tex",
        "sec/a_archive_note.tex",
    ]
    
    combined = ""
    for s in sections:
        sp = os.path.join(WORKSPACE, s)
        with open(sp, encoding="utf-8") as f:
            content = f.read()
            for author in ["Frank", "Aki", "Anna", "Jamie", "Harrison", "Tianyu", "Minghao", "Ben"]:
                content = remove_macro(content, author)
            content = unwrap_macro(content, "revision")
            
            # Active \input{figures/...} lines become a figure token plus the figure's LaTeX
            # caption between markers, so pandoc renders the caption in the paper's context
            # (citations, cross-references). Commented-out figures stay commented out.
            def figure_token(m):
                name = m.group(2)
                cap = latex_caption(f"figures/{name}")
                key = name.replace("_", "")
                return (f"{m.group(1)}\n\n@@FIG-{key}@@\n\n"
                        f"@@CAPBEGIN-{key}@@ {cap} @@CAPEND-{key}@@\n\n")
            content = keep_website_figures(content)
            content = re.sub(r'(?m)^((?:[^%\n]|\\%)*?)\\input\{figures/([^}]+)\}', figure_token, content)

            if s == "sec/0_abstract.tex":
                content = "\\section*{Abstract}\\label{abstract}\n" + content
                
            combined += f"\n\n% --- {s} ---\n\n" + content
            
    # Appendix C: its prose comes from sec/a_case_index.tex; the table itself is built from data
    case_index_tex = active_latex(_read_workspace_tex("sec/a_case_index.tex"))
    m_intro = re.search(r'\\label\{app:cases\}(.*?)\\begin\{(?:footnotesize|longtable)\}', case_index_tex, re.S)
    if m_intro:
        combined += f"\n\n@@APPCBEGIN@@\n\n{m_intro.group(1).strip()}\n\n@@APPCEND@@\n\n"
    combined += f"\n\n@@APPCCAPBEGIN@@ {latex_caption('sec/a_case_index')} @@APPCCAPEND@@\n\n"
    # Acknowledgements: placed after the References list, before the BibTeX citation card
    ack_tex = active_latex(_read_workspace_tex("sec/9_acknowledgements.tex")).strip()
    combined += f"\n\n@@ACKBEGIN@@\n\n{ack_tex}\n\n@@ACKEND@@\n\n"

    # text-mode symbols pandoc's LaTeX reader drops silently
    combined = combined.replace(r"\texttimes{}", "×").replace(r"\texttimes", "×")
    combined = combined.replace(r"\astra{}", "GPT-6 Astra")
    combined = combined.replace(r"\astra", "GPT-6 Astra")
    
    preamble_path = os.path.join(WORKSPACE, "preamble.tex")
    if os.path.exists(preamble_path):
        with open(preamble_path, encoding="utf-8") as pf:
            for line in pf:
                m = re.match(r'\\newcommand\{\\([a-zA-Z0-9]+)\}\{([^}]+)\}', line.strip())
                if m:
                    mac_name = m.group(1)
                    mac_val = re.sub(r'\\xspace\b', '', m.group(2)).strip()
                    combined = combined.replace(f"\\{mac_name}{{}}", mac_val)
                    combined = combined.replace(f"\\{mac_name}", mac_val)
    
    combined = normalize_latex_tables_for_pandoc(combined)

    cmd = [
        "pandoc",
        "-f", "latex",
        "-t", "html5",
        "--number-sections",
        "--bibliography", os.path.join(WORKSPACE, "paper.bib"),
        "--bibliography", os.path.join(WORKSPACE, "posts.bib"),
        "--citeproc"
    ]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=WORKSPACE)
    out, err = p.communicate(combined)
    if err:
        print("Pandoc messages:", err[:200])
        
    # Standardize image paths
    out = out.replace("figures/details/", "assets/figures/")
    out = out.replace("figures/gallery/", "assets/gallery/")
    out = out.replace("figures/", "assets/figures/")

    # Clean section numbers from paragraph headers (h4)
    out = re.sub(r'<h4[^>]*>\s*<span[^>]*class="header-section-number"[^>]*>[^<]+</span>\s*', '<h4>', out)
    # Enhance executive keybox callouts with prominent semantic title
    out = re.sub(r'<div class="keybox">\s*<p><span>(.*?)</span></p>', r'<div class="keybox">\n<h3 class="keybox-title">\1</h3>', out)
    # Ensure Section 10 methods anchor matches TOC and preserves sec:intro-scope without stray '>'
    out = re.sub(
        r'<h1([^>]*)\bid="sec:intro-scope"([^>]*)>',
        r'<h1\1id="sec:intro-methods"\2><span id="sec:intro-scope"></span>',
        out
    )
    # Ensure Executive summary anchor matches TOC
    out = re.sub(
        r'<h1([^>]*)\bid="executive-summary"([^>]*)>',
        r'<h1\1id="sec:summary"\2><span id="executive-summary"></span>',
        out
    )
    # Drop pandoc label spans whose id now lives on the heading itself (duplicate ids)
    heading_ids = set(re.findall(r'<h[1-6][^>]*\bid="([^"]+)"', out))
    out = re.sub(r'<span id="([^"]+)"\s+data-label="\1"></span>',
                 lambda m: '' if m.group(1) in heading_ids else m.group(0), out)
    out = re.sub(r'<p>\s*</p>', '', out)
    # Clean run-in lead paragraphs
    out = out.replace('<p><strong>Source scope.</strong>', '<p class="no-indent"><strong>Source scope.</strong>')
    
    local_gal = os.path.join(WEBSITE_DIR, "assets/gallery.json")
    ws_gal = os.path.join(WORKSPACE, "website/assets/gallery.json")
    gallery_json_path = local_gal if os.path.exists(local_gal) else ws_gal
    gallery_data_by_id = {}
    if os.path.exists(gallery_json_path):
        try:
            with open(gallery_json_path, encoding="utf-8") as f:
                for item in json.load(f):
                    gallery_data_by_id[item.get("id")] = item
        except Exception as e:
            print("Notice: could not pre-load gallery.json:", e)

    # Figure captions rendered by pandoc from the LaTeX sources (see figure_token above)
    captions = {}
    for m in re.finditer(r'<p>\s*@@CAPBEGIN-([A-Za-z0-9-]+)@@\s*(.*?)\s*@@CAPEND-\1@@\s*</p>', out, re.S):
        captions[m.group(1)] = m.group(2).strip()
    out = re.sub(r'<p>\s*@@CAPBEGIN-([A-Za-z0-9-]+)@@.*?@@CAPEND-\1@@\s*</p>', '', out, flags=re.S)

    def fig_number(fig_id):
        return LABEL_DATA.get(fig_id, ("Figure", "?"))[1]

    def figcaption(key, fig_id):
        title, rest = caption_title_split(captions.get(key, ""))
        return f'<strong>Figure {fig_number(fig_id)}: {title}</strong> {rest}'.strip()

    def main_figure(key, fig_id, body):
        return f"""
    <figure class="academic-figure figure-main" id="{fig_id}">
      {body}
      <figcaption>
        {figcaption(key, fig_id)}
      </figcaption>
    </figure>
    """

    def subfigures(items):
        cells = "".join(f"""
        <div class="subfigure">
          <img src="{src}" alt="{html_escape(alt)}" class="zoomable" loading="lazy">
          <div class="subcaption">{sub}</div>
        </div>""" for src, alt, sub in items)
        return f'<div class="figure-subfigures-grid">{cells}\n      </div>'

    figure_html = {
        "fig1roadmap": main_figure("fig1roadmap", "fig:roadmap", """<div class="figure-img-wrap">
        <img src="assets/figures/fig1_roadmap.svg" alt="Structure of this report" class="zoomable" loading="lazy">
      </div>"""),
        "figloop": main_figure("figloop", "fig:loop", """<div class="figure-img-wrap">
        <img src="assets/figures/fig2_loop.svg" alt="The loop this report analyzes" class="zoomable" loading="lazy">
      </div>"""),
        "detail3d": main_figure("detail3d", "fig:detail-3d", """<div class="figure-img-wrap">
        <img src="assets/figures/kitchen_input_output.png" alt="Input and output details from Dou's kitchen viewer" class="zoomable" loading="lazy" style="max-width: min(720px, 100%);">
      </div>"""),
        "detailcad": main_figure("detailcad", "fig:detail-cad", subfigures([
            ("assets/figures/turbofan_front.jpg", "Fan and nacelle", "(a) Fan and nacelle"),
            ("assets/figures/turbofan_hot_section.jpg", "Hot-section cutaway", "(b) Hot-section cutaway")])),
        "detailrobot": main_figure("detailrobot", "fig:detail-robot", subfigures([
            ("assets/figures/enpire_demo.png", "Human demonstration", "(a) Human demonstration"),
            ("assets/figures/enpire_exec.png", "Robot execution", "(b) Robot execution, played at 8×")])),
        "evalcad": main_figure("evalcad", "fig:eval-cad", subfigures([
            ("assets/figures/eval_freecad_f1.jpg", "FreeCAD assembly and dimensional self-check", "(a) FreeCAD assembly and dimensional self-check"),
            ("assets/figures/eval_fit_coupons.jpg", "Joint clearance specimens", "(b) Joint clearance specimens")])),
        "evalrobot": main_figure("evalrobot", "fig:eval-robot", subfigures([
            ("assets/figures/eval_robocurve_bowl.jpg", "Block into bowl: GPT-6 Astra (top) and Fable 5.1", "(a) Block into bowl: GPT-6 Astra (top) and Fable 5.1"),
            ("assets/figures/eval_stationerybench.jpg", "StationeryBench: GPT-6 Astra (top) and MolmoAct2", "(b) StationeryBench: GPT-6 Astra (top) and MolmoAct2")])),
        "evalreal2sim": main_figure("evalreal2sim", "fig:eval-real2sim", subfigures([
            ("assets/figures/eval_real2sim_can_real.jpg", "Real can, GPT-6 Astra and Opus 5.5", "(a) Real can, GPT-6 Astra and Opus 5.5"),
            ("assets/figures/eval_real2sim_can_models.jpg", "Fable 5.1, GPT-6 Sol and Gemini 3.8 Flash", "(b) Fable 5.1, GPT-6 Sol and Gemini 3.8 Flash"),
            ("assets/figures/eval_real2sim_corkscrew.jpg", "Corkscrew by three models", "(c) Corkscrew by three models")])),
    }
    for key, fig_id, tex_file, domain in (
        ("gallery3d", "fig:gallery-3d", "figures/gallery_3d.tex", "3d"),
        ("gallerycad", "fig:gallery-cad", "figures/gallery_cad.tex", "cad"),
        ("galleryrobot", "fig:gallery-robot", "figures/gallery_robot.tex", "robotics"),
        ("galleryrobotb", "fig:gallery-robot-b", "figures/gallery_robot_b.tex", "robotics"),
        ("galleryanim", "fig:gallery-anim", "figures/gallery_anim.tex", "animation"),
        ("galleryre", "fig:gallery-re", "figures/gallery_re.tex", "reverse"),
        ("galleryaudio", "fig:gallery-audio", "figures/gallery_audio.tex", "audio"),
        ("galleryvideo", "fig:gallery-video", "figures/gallery_video.tex", "video"),
    ):
        figure_html[key] = build_latex_gallery_figure_html(
            fig_id, fig_number(fig_id), figcaption(key, fig_id), tex_file, domain, gallery_data_by_id)

    for key, rep_html in figure_html.items():
        token = f"@@FIG-{key}@@"
        out = out.replace(f"<p>{token}</p>", rep_html)
        out = out.replace(token, rep_html)
    leftover = re.findall(r'@@FIG-([A-Za-z0-9-]+)@@', out)
    if leftover:
        print("Notice: no website layout for figure(s):", ", ".join(sorted(set(leftover))))

    # Ensure References heading and numbered references list
    refs_heading = ""
    if '<div id="refs"' in out:
        ref_matches = list(re.finditer(r'<div id="(ref-[^"]+)" class="csl-entry"[^>]*>', out))
        num_refs = len(ref_matches)

        cite_map = {}
        for i, m in enumerate(ref_matches, 1):
            full_id = m.group(1)
            k = full_id.replace('ref-', '')
            cite_map[k] = i
            cite_map[full_id] = i

        refs_heading = f'<h1 class="unnumbered" id="references">References <span class="ref-count-badge">{num_refs} Citations</span></h1>\n'

        ref_counter = 0
        def add_ref_number(match):
            nonlocal ref_counter
            ref_counter += 1
            full_tag = match.group(0)
            return f'{full_tag}\n<span class="csl-num">[{ref_counter}]</span>'

        out = re.sub(r'<div id="ref-[^"]+" class="csl-entry"[^>]*>', add_ref_number, out)

        # key -> (plain entry text, year label such as "2026b") for matching grouped citations
        ref_labels = {}
        for m in re.finditer(r'<div id="ref-([^"]+)" class="csl-entry"[^>]*>(.*?)</div>', out, re.S):
            text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m.group(2))).strip()
            text = re.sub(r'^\[\d+\]\s*', '', text)
            year = re.search(r'\b(\d{4}[a-z]?)\b', text)
            ref_labels[m.group(1)] = (text[:year.start()] if year else text, year.group(1) if year else '')

        def split_citation_units(inner, keys):
            """Map each rendered "Author Year" unit of a grouped citation to its key.
            Returns [(unit_html, key, separator_after)] or None when ambiguous."""
            pieces = re.split(r'(;\s+)', inner)
            units = []
            for i, part in enumerate(pieces[0::2]):
                sub = re.split(r'(,\s+)', part)
                texts, subseps = [sub[0]], []
                for sp, t in zip(sub[1::2], sub[2::2]):
                    if re.fullmatch(r'\d{4}[a-z]?', re.sub(r'<[^>]+>', '', t).strip()):
                        texts.append(t)
                        subseps.append(sp)
                    else:
                        texts[-1] += sp + t
                outer_sep = pieces[1::2][i] if i < len(pieces[1::2]) else ''
                for j, t in enumerate(texts):
                    units.append([t, subseps[j] if j < len(subseps) else outer_sep])
            if len(units) != len(keys):
                return None
            remaining = list(keys)
            author = ''
            out_units = []
            for t, sep in units:
                plain = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', t)).strip()
                ym = re.search(r'(\d{4}[a-z]?)$', plain)
                if not ym:
                    return None
                if plain[:ym.start()].strip():
                    # first real name word: skip initials ("W.", "Z. J.") and "et al."
                    tokens = plain[:ym.start()].lower().replace('et al.', ' ').split()
                    initials = [w[0] for w in tokens if re.fullmatch(r'[a-z]\.', w)]
                    words = [w for w in tokens if not re.fullmatch(r'[a-z]\.', w)]
                    author = words[0].lstrip('@') if words else ''
                same_year = [k for k in remaining if ref_labels.get(k, ('', ''))[1] == ym.group(1)]
                hits = [k for k in same_year if author and
                        re.match(re.escape(author) + r'\b', ref_labels[k][0].lower().lstrip('@ '))]
                if not hits:
                    hits = [k for k in same_year if author and author in ref_labels[k][0].lower()]
                if len(hits) > 1 and initials:
                    # "W. Zhang et al." vs "Z. J. Zhang et al.": compare with the given name
                    hits = [k for k in hits
                            if re.match(re.escape(author) + r'[^,]*,\s*' + initials[0],
                                        ref_labels[k][0].lower().lstrip('@'))]
                if len(hits) != 1:
                    return None
                remaining.remove(hits[0])
                out_units.append((t, hits[0], sep))
            return out_units

        # Convert in-text citation spans to clickable links jumping to the reference
        pos = 0
        res = []
        # pandoc wraps long lines, so the tag may read '<span\nclass="citation"'
        citation_open = re.compile(r'<span\s+class="citation"')
        while True:
            m_open = citation_open.search(out, pos)
            idx = m_open.start() if m_open else -1
            if idx == -1:
                res.append(out[pos:])
                break
            res.append(out[pos:idx])
            
            tag_close = out.find('>', idx)
            if tag_close == -1:
                res.append(out[idx:])
                break
            tag_header = out[idx:tag_close+1]
            cites_match = re.search(r'data-cites="([^"]+)"', tag_header)
            
            content_start = tag_close + 1
            curr = content_start
            depth = 1
            while depth > 0 and curr < len(out):
                next_open = out.find('<span', curr)
                next_close = out.find('</span>', curr)
                if next_close == -1:
                    break
                if next_open != -1 and next_open < next_close:
                    depth += 1
                    curr = next_open + 5
                else:
                    depth -= 1
                    if depth == 0:
                        content_end = next_close
                        curr = next_close + 7
                        break
                    curr = next_close + 7
            
            if depth == 0 and cites_match:
                content = out[content_start:content_end]
                keys = cites_match.group(1).split()
                matched = [k for k in keys if k in cite_map]
                if matched:
                    def ref_id(k):
                        return k if k.startswith('ref-') else f"ref-{k}"
                    # "(A 2026; B 2026)": give every work its own link so a click
                    # highlights exactly the entry the reader chose
                    lead, inner, trail = '', content, ''
                    if inner.startswith('(') and inner.endswith(')'):
                        lead, inner, trail = '(', inner[1:-1], ')'
                    units = split_citation_units(inner, keys) if len(keys) > 1 and len(matched) == len(keys) else None
                    if units:
                        group = []
                        for part, k, sep in units:
                            group.append(f'<a href="#{ref_id(k)}" class="citation-link" data-refs="{ref_id(k)}" '
                                         f'title="[{cite_map[k]}] View in References">{part}</a>{sep}')
                        res.append(f'<span class="citation-group">{lead}{"".join(group)}{trail}</span>')
                    else:
                        num_label = f"[{', '.join(str(cite_map[k]) for k in matched)}]"
                        data_refs = " ".join(ref_id(k) for k in matched)
                        res.append(f'<a href="#{ref_id(matched[0])}" class="citation-link" data-refs="{data_refs}" '
                                   f'title="{num_label} View in References">{content}</a>')
                else:
                    res.append(out[idx:curr])
                pos = curr
            else:
                res.append(out[idx:tag_close+1])
                pos = tag_close + 1

        out = "".join(res)
        
    # Append Appendix C before References, followed by References heading immediately preceding <div id="refs"
    appc_intro_html, appc_caption_html = "", ""
    m_appc = re.search(r'<p>\s*@@APPCBEGIN@@\s*</p>(.*?)<p>\s*@@APPCEND@@\s*</p>', out, re.S)
    if m_appc:
        appc_intro_html = m_appc.group(1).strip()
        out = out[:m_appc.start()] + out[m_appc.end():]
    m_cap = re.search(r'<p>\s*@@APPCCAPBEGIN@@\s*(.*?)\s*@@APPCCAPEND@@\s*</p>', out, re.S)
    if m_cap:
        appc_caption_html = m_cap.group(1).strip()
        out = out[:m_cap.start()] + out[m_cap.end():]
    ack_html = ""
    m_ack = re.search(r'<p>\s*@@ACKBEGIN@@\s*</p>(.*?)<p>\s*@@ACKEND@@\s*</p>', out, re.S)
    if m_ack:
        ack_html = m_ack.group(1).strip()
        out = out[:m_ack.start()] + out[m_ack.end():]
    appendix_c_html = build_appendix_c_html(bib_urls, intro_html=appc_intro_html, caption_html=appc_caption_html)
    if '<div id="refs"' in out:
        out = out.replace('<div id="refs"', appendix_c_html + '\n\n' + refs_heading + '<div id="refs"')
    else:
        out += "\n\n" + appendix_c_html
        if refs_heading:
            out += "\n\n" + refs_heading
    # the acknowledgements close the paper: after the References list, before the BibTeX citation card
    out += "\n\n" + ack_html

    # Enhance academic tables to full-width responsive cards with top captions
    out = enhance_academic_tables(out)

    # Resolve all LaTeX cleveref/ref links and human-readable numbers
    out = resolve_latex_refs(out)
    return out

# Games is a collection across the paper's seven domains. Each case gets one
# browsing category based on the work shown, regardless of its evidence rank.
# Using a game engine or mentioning someone else's game is not enough.
GAME_CATEGORIES = {
    "Action and adventure": """
        M04 M26 M68 M79 M80 M88 M103 M109 M169 M225 M228 M230 M232 M233 M302
        M303 M305 M307 M316 M320 M351 M357 M358 M360 M361 M362 M363 M367 M368
        M369 M376 M384 M385 M399 M424 M426 M430 M433 M437 M439 M440 M441 M471
        M473 M474 M475 M476 M479 M480 M481 M483 M484 M491 M493 M503 M505 M510
        M515 M518 R110 X12 X13 X22 X37 X47 X67
    """,
    "Racing and sports": """
        M25 M34 M92 M95 M231 M264 M304 M353 M354 M359 M364 M365 M366 M370 M374
        M382 M391 M435 M487 M489 M490 M492 M495 M506 M509 M516 M517 M562
        R149 X21 X61 X64 X66
    """,
    "Strategy and simulation": """
        M23 M110 M154 M155 M173 M226 M234 M306 M309 M313 M315 M319 M321 M322 M323
        M383 M386 M387 M423 M431 M432 M453 M457 M458 M470 M478 M485 M494 M508 M548 M564
        R122 R143 X46
    """,
    "Puzzles and arcade": """
        M27 M186 M310 M311 M355 M380 M436 M445 M469 M488 M507 M546 M565
        A17 X01 X16 X38 X53
    """,
    "Worlds and exploration": """
        M13 M24 M38 M51 M57 M67 M108 M185 M227 M235 M291 M308 M312 M314 M317
        M318 M324 M326 M350 M352 M377 M408 M422 M425 M434 M438 M442 M444 M447
        M464 M472 M477 M482 M486 M504 M547 M563 X45 X50 X52 X70
    """,
    "Game assets and animation": """
        M19 M41 M69 M184 M215 M229 M299 M300 M325 M420 M427 M429 M496
        I26 A18 A22 A32 A51 A52 A67 A70 X30
    """,
    "Music and sound": "S38 S81 S111",
    "Reverse engineering": "E01 E08 E09 E10 E11 E13",
}


def tag_game_cases(items):
    """Give new cases in game-specific sections a place until the next review."""
    by_id = {item["id"]: item for item in items}
    for category, ids in GAME_CATEGORIES.items():
        for cid in ids.split():
            if cid not in by_id:
                raise ValueError(f"Unknown case {cid} in Games")
            if "game_category" in by_id[cid]:
                raise ValueError(f"Duplicate case {cid} in Games")
            by_id[cid]["game_category"] = category
    for item in items:
        if item["subsection"] == "3D games and engines":
            item.setdefault("game_category", "Reverse engineering")
        elif item["subsection"] == "Game assets and playable worlds":
            item.setdefault("game_category", "Other games and worlds")


DOMAINS_CONFIG = [
    {
        "id": "3d",
        "badge": "Domain 01",
        "title": "3D modeling",
        "short_title": "3D modeling",
        "desc": "Explore buildings, products, materials and playable worlds. Some authors start with photographs, others with a text prompt.",
        "sub_short_names": {
            "Architecture and real-world reconstruction": "Architecture & Recon",
            "Vehicles, products and environments": "Vehicles & Environments",
            "Characters and materials": "Characters & Materials",
            "Game assets and playable worlds": "Game Assets & Worlds",
            "Workflows and tooling": "Workflows & Tooling",
            "Education and explanation": "Education & Explanation"
        }
    },
    {
        "id": "cad",
        "badge": "Domain 02",
        "title": "Industrial design & CAD",
        "short_title": "Industrial design & CAD",
        "desc": "Inspect solid models, assemblies, circuit boards, building plans and engineering simulations.",
        "sub_short_names": {
            "Parametric CAD and solid modeling": "Parametric Solid Modeling",
            "Product design and prototypes": "Product Design & Prototypes",
            "BIM drafting": "BIM Drafting",
            "Engineering simulation (CAE)": "Engineering Simulation"
        }
    },
    {
        "id": "robotics",
        "badge": "Domain 03",
        "title": "Robot control",
        "short_title": "Robot control",
        "desc": "Compare physical trials with simulation. Tasks range from grasping objects and playing instruments to navigating unfamiliar spaces.",
        "sub_short_names": {
            "Manipulation evaluations": "Manipulation Evaluations",
            "Skydive and screen-based control": "Skydive & Screen Control",
            "Personal arms and unseen robots": "Personal Arms",
            "Dexterous hands": "Dexterous Hands",
            "Robot design and simulation": "Robot Design & Sim",
            "Learning from demonstration and real-to-sim": "Demo & Real-to-Sim",
            "Drawing and painting": "Drawing & Painting",
            "Work cells, assembly and lab automation": "Work Cells & Lab",
            "Simulation control and training": "Simulation & Control",
            "Navigation and mobile robots": "Navigation",
            "Safety evaluations and claims": "Safety Evaluations"
        }
    },
    {
        "id": "animation",
        "badge": "Domain 04",
        "title": "Animation",
        "short_title": "Animation",
        "desc": "See how authors rig characters, animate scenes with code and reconstruct motion from video.",
        "sub_short_names": {
            "Rigging and character animation": "Rigging & Character Motion",
            "Procedural animation and motion graphics": "Procedural Motion Graphics",
            "Interactive and shader animation": "Interactive Shaders"
        }
    },
    {
        "id": "reverse",
        "badge": "Domain 05",
        "title": "Reverse engineering",
        "short_title": "Reverse engineering",
        "desc": "Follow projects that recover geometry from scans or reconstruct how a program, file format or machine works.",
        "sub_short_names": {
            "Tools and agent workflows": "Tools & Workflows",
            "CAD software, formats and scanned parts": "CAD, Formats & Scans",
            "Robots, vehicles and devices": "Robots & Devices",
            "3D games and engines": "3D Games & Engines"
        }
    },
    {
        "id": "audio",
        "badge": "Domain 06",
        "title": "Audio",
        "short_title": "Audio",
        "desc": "Listen to synthesized instruments and scores. Other cases test what a model can infer from recordings.",
        "sub_short_names": {
            "Audio and video understanding": "Audio & Video Understanding",
            "Music transcription and analysis": "Transcription & Analysis",
            "Music and sound generation": "Music & Sound Generation",
            "Sound for animation, games and video": "Sound for Media"
        }
    },
    {
        "id": "video",
        "badge": "Domain 07",
        "title": "Video generation",
        "short_title": "Video",
        "desc": "Watch films that agents built and rendered from code, and scenes an agent blocked out for a video model.",
        "sub_short_names": {
            "Agent-team film productions": "Agent-Team Films",
            "Films rendered from code": "Films Rendered from Code",
            "Previsualization and animation-to-video workflows": "Previs & Video Workflows"
        }
    }
]

def slugify(text):
    # The audio section now includes recordings without video. Keep its existing permalink.
    if text == "Audio and video understanding":
        return "audio-visual-understanding"
    s = text.lower().strip()
    s = re.sub(r'[^a-z0-9]+', '-', s)
    return s.strip('-')

# ---------------------------------------------------------------------------
# Model labels on the gallery cards (maintainer request, 2026-12-12: "我希望我们在card上标注是哪些模型").
# The labels come from each case's Model field in the archive README. Names are normalized
# (GPT-6.3 Astra, Claude Opus 5.5, Gemini 4 Neon); spellings quoted from posts are not read,
# except commit co-author lines. A broader name (Claude, GPT-6) is dropped when a fuller name of
# the same model line is also given. Image, video and 3D generators listed as tools are not shown.
# A card shows at most three labels and "+N" for the rest.
# ---------------------------------------------------------------------------
MODEL_LABEL_MAX = 3
# Names an author used that the vendor had not announced: shown as written, with a dashed outline.
# Claude Opus 5.6 and Sonnet 5.6 were released on 2026-12-21, so they are no longer listed here.
UNANNOUNCED_MODEL_NAMES = {"Claude Fable 5.5": "Fable 5.5"}
# Model fields the general rules read wrongly.
MODEL_LABEL_OVERRIDES = {
    "M98": ["GPT-6 Sol"],          # Astra is mentioned only in a usage comparison
    "M104": ["GPT-6 Astra"],       # the other two names belong to the skill release, not the case
    "R99": ["Codex"],              # Astra appears only in a reply's praise
    "E01": ["Any model"],          # not tied to one model
    "E03": ["Any model", "Claude Opus 5.5"],  # the user's choice; Opus 5.5 gave the best results
    "R05": ["GPT-6 Astra"],        # MolmoAct2 is the dataset, not a model in the run
    "R14": ["GPT-6 Astra"],        # MolmoAct2 is the simulation environment
    "M440": ["Claude Fable 5.2", "Claude Opus 5.5", "GPT-6.2 Astra"],  # "Astra 6.2" is quoted from the post
    "R63": ["Claude Fable 5", "Claude Opus 4.8", "GPT-5.5", "GPT-5.6 Sol", "GPT-6 Astra"],  # "Codex Astra 6" in v2
    "S64": ["GPT-6.3 Astra", "Gemini 4 Neon", "Qwen3-Omni"],  # the parser shortens "Qwen3-Omni" to "Qwen3"
}
_NUM = r"(\d+(?:\.\d+)?)"


def _qwen_suffix(x):
    """Max, Flash, Flash Next, or a size such as 35B-A3B."""
    if re.match(r"\d", x):
        return re.sub(r"[- ]", "-", x.upper())
    return x.replace("-", " ")

_MODEL_PATTERNS = [
    # (pattern, builder, tier): tier 2 names a model, 1 only a model line, 0 only a harness
    (r"\bGPT-Ada\b", lambda m: "GPT-Ada", 2),  # OpenAI, 2026-12-21; named, not numbered
    (r"\b(?:Chat)?GPT[- ]?" + _NUM + r"(?:[- ](Astra|Sol|Luna|Terra|Turbo))?(?: (Pro))?\b",
     lambda m: "GPT-" + m.group(1) + (" " + m.group(2) if m.group(2) else "") + (" Pro" if m.group(3) else ""), 2),
    (r"\b(?:Astra|ASTRA|astra)[- ]?" + _NUM + r"\b", lambda m: "GPT-" + m.group(1) + " Astra", 2),
    (r"\b" + _NUM + r" ?(?:Astra|astra)\b", lambda m: "GPT-" + m.group(1) + " Astra", 2),
    (r"\bCodex (?:Sol|sol) ?" + _NUM + r"\b", lambda m: "GPT-" + m.group(1) + " Sol", 2),
    (r"\bSol " + _NUM + r"\b", lambda m: "GPT-" + m.group(1) + " Sol", 2),
    (r"\b(?:Claude )?(Opus|Sonnet|Haiku|Fable)[ -]?" + _NUM + r"\b", lambda m: "Claude " + m.group(1) + " " + m.group(2), 2),
    (r"\bGemini Decisions? 1\b", lambda m: "Gemini Decision 1", 2),
    (r"\bGemini " + _NUM + r"(?: (Argon|Neon|Carbon|Hydrogen|Pro|Flash|Ultra))?\b",
     lambda m: "Gemini " + m.group(1) + (" " + m.group(2) if m.group(2) else ""), 2),
    (r"\bGemini (Flash|Pro) " + _NUM + r"\b", lambda m: "Gemini " + m.group(2) + " " + m.group(1), 2),
    (r"\b(?:Gemini )?(Argon|Neon|Carbon|Hydrogen)\b", lambda m: "Gemini 4 " + m.group(1), 2),
    (r"\bGrok ?" + _NUM + r"(?: ([Ff]ast))?\b", lambda m: "Grok " + m.group(1) + (" Fast" if m.group(2) else ""), 2),
    (r"\bKimi K?" + _NUM + r"(?: (Pro))?\b", lambda m: "Kimi K" + m.group(1) + (" Pro" if m.group(2) else ""), 2),
    (r"\bDeepSeek[ -]?[Vv]" + _NUM + r"(?:[ -](Flash|Pro))?\b", lambda m: "DeepSeek V" + m.group(1) + (" " + m.group(2) if m.group(2) else ""), 2),
    (r"\bQwen ?" + _NUM + r"(-VL)?(?:[- ](Max|Flash-Next|Flash|\d+[Bb](?:[- ][Aa]\d+[Bb])?))?",
     lambda m: "Qwen" + m.group(1) + (m.group(2) or "") + (" " + _qwen_suffix(m.group(3)) if m.group(3) else ""), 2),
    (r"\bGLM[- ]?" + _NUM + r"(?:[- ](Flash))?\b", lambda m: "GLM-" + m.group(1) + (" Flash" if m.group(2) else ""), 2),
    (r"\bMiniMax[- ]?([MH]\d+(?:\.\d+)?)(?: (Flash|Max))?\b", lambda m: "MiniMax " + m.group(1) + (" " + m.group(2) if m.group(2) else ""), 2),
    (r"\bMeta Muse Spark " + _NUM + r"\b", lambda m: "Meta Muse Spark " + m.group(1), 2),
    (r"\b(?:Muse Wonder|muse-wonder-1\.0)\b", lambda m: "Meta Muse Wonder" + (" 1.0" if "1.0" in m.group(0) else ""), 2),
    (r"\bMeta Muse\b|\bMuse AI\b", lambda m: "Meta Muse", 2),
    (r"\b(?:Doubao )?Seed[- ]?" + _NUM + r"[- ]Pro\b", lambda m: "Seed " + m.group(1) + " Pro", 2),
    (r"\bInkling (\d+) (Small|Mini)\b", lambda m: "Inkling " + m.group(1) + " " + m.group(2), 2),
    (r"\bHy4\b", lambda m: "Hy4", 2),
    (r"\bMiMo-V" + _NUM + r"-Pro\b", lambda m: "MiMo-V" + m.group(1) + "-Pro", 2),
    (r"\bMIMO " + _NUM + r"\b", lambda m: "MiMo " + m.group(1), 2),
    (r"\bStepFun Step ?" + _NUM + r"\b", lambda m: "StepFun Step " + m.group(1), 2),
    (r"\bAmazon Ergo " + _NUM + r"\b", lambda m: "Amazon Ergo " + m.group(1), 2),
    (r"\bMolmoAct2\b", lambda m: "MolmoAct2", 2),
    (r"π0\.5", lambda m: "π0.5", 2),
    (r"\bInternVL" + _NUM + r"\b", lambda m: "InternVL" + m.group(1), 2),
    (r"\bJev(?: " + _NUM + r")?\b", lambda m: "Jev" + (" " + m.group(1) if m.group(1) else ""), 2),
    (r"\bUnion Alpha\b", lambda m: "Union Alpha", 2),
    (r"\b(?:GPT |Codex )?(Astra|Luna|Sol)\b", lambda m: "GPT " + m.group(1), 1),
    (r"\b(?:Claude )?(Opus|Fable|Sonnet|Haiku)\b", lambda m: "Claude " + m.group(1), 1),
    (r"\bClaude\b(?! Code)", lambda m: "Claude", 1),
    (r"\bGemini\b", lambda m: "Gemini", 1),
    (r"\bDeepSeek\b", lambda m: "DeepSeek", 1),
    (r"\bGrok\b", lambda m: "Grok", 1),
    (r"\bClaude Code\b", lambda m: "Claude Code", 0),
    (r"\bCodex\b", lambda m: "Codex", 0),
]
_MODEL_RX = [(re.compile(p), b, t) for p, b, t in _MODEL_PATTERNS]
_SHARED_PREFIX = [
    (re.compile(r"\b(Grok|(?:Claude )?(?:Opus|Sonnet|Haiku|Fable)) (\d+(?:\.\d+)?) and (\d+(?:\.\d+)?)\b"), r"\1 \2 and \1 \3"),
    (re.compile(r"\bDeepSeek [Vv]?(\d+(?:\.\d+)?) (Flash|Pro) and (\d+(?:\.\d+)?) (Flash|Pro)\b"), r"DeepSeek V\1 \2 and DeepSeek V\3 \4"),
    (re.compile(r"\bInkling (\d+) (Small|Mini) and (Small|Mini)\b"), r"Inkling \1 \2 and Inkling \1 \3"),
]
_QUOTED_RX = re.compile(r'"[^"]*"|“[^”]*”|「[^」]*」|`[^`]*`')


def model_vendor(name):
    if name.startswith(("GPT", "Codex")):
        return "openai"
    if name.startswith("Claude") or name in UNANNOUNCED_MODEL_NAMES.values():
        return "anthropic"
    if name.startswith("Gemini"):
        return "google"
    if name in ("Any model", "Model not named"):
        return "none"
    return "other"


def _model_key(name):
    """(vendor, line, version) for the names a broader name can stand for."""
    m = re.match(r"^GPT(?:-(\d+(?:\.\d+)?))?(?: (.+))?$", name)
    if m:
        return ("openai", m.group(2), m.group(1))
    m = re.match(r"^Claude(?: (Opus|Sonnet|Haiku|Fable))?(?: (\d+(?:\.\d+)?))?$", name)
    if m:
        return ("anthropic", m.group(1), m.group(2))
    m = re.match(r"^Gemini(?: (\d+(?:\.\d+)?))?(?: (.+))?$", name)
    if m:
        return ("google", m.group(2), m.group(1))
    return None


def _subsumed(name, others):
    k = _model_key(name)
    for o in others:
        if o == name:
            continue
        if k is None:
            # bare family names only (DeepSeek, Grok): Qwen 3.8 and Qwen3.8 27B are separate entries
            if not re.search(r"\d", name) and o.startswith(name + " "):
                return True
            continue
        ko = _model_key(o)
        if not ko or ko[0] != k[0]:
            continue
        if (k[1] is None or k[1] == ko[1]) and (k[2] is None or k[2] == ko[2]) and (k[1], k[2]) != (ko[1], ko[2]):
            return True
    return False


def _scan_models(text):
    found, taken = [], [False] * len(text)
    for rx, build, tier in _MODEL_RX:
        for m in rx.finditer(text):
            if any(taken[m.start():m.end()]):
                continue
            for k in range(m.start(), m.end()):
                taken[k] = True
            attributed = "attributed to" in text[max(0, m.start() - 16):m.start()]
            found.append((m.start(), build(m), tier, attributed))
    found.sort()
    return found


# On multi-model cards the newest frontier models come first; the rest keep the Model field's order.
MODEL_LABEL_PRIORITY = ["GPT-Ada", "Claude Opus 5.6", "Claude Sonnet 5.6", "GPT-6.3 Astra", "Claude Fable 5.2", "Claude Opus 5.5", "Gemini 4 Neon", "Gemini 4 Carbon", "GPT-6.2 Astra", "GPT-6.2 Sol"]


# The gallery's default order (maintainer request, 2026-12-28): Rank 1, then Rank 2, then Rank 3, and within a rank the
# cases with the most recently released model first. A case that names several models counts as its newest one.
# General-availability dates from the vendors' pages, checked against the models.dev and OpenRouter catalogues on
# 2026-12-28. A name that gives only a version (GPT-6, Gemini 4) takes the date of that version's first model.
# Names without a version (Claude, Codex, "Model not named") have no date and come last in their rank.
MODEL_RELEASED = {
    # OpenAI
    "GPT-Ada": "2026-12-21", "GPT-6.3 Astra": "2026-12-11", "GPT-6.3": "2026-12-11", "GPT-6.2 Astra": "2026-11-17", "GPT-6.2 Sol": "2026-11-17",
    "GPT-6.1 Terra": "2026-10-26", "GPT-6.1 Sol": "2026-09-29", "GPT-6 Sol": "2026-09-22", "GPT-6 Luna": "2026-09-22",
    "GPT-6 Astra": "2026-09-03", "GPT-6 Astra Pro": "2026-09-03", "GPT-6": "2026-09-03",
    "GPT-5.6 Sol": "2026-07-09", "GPT-5.6 Luna": "2026-07-09", "GPT-5.6": "2026-07-09", "GPT-5.5": "2026-04-23", "GPT-5.4": "2026-03-05", "GPT-4 Turbo": "2023-11-06",
    # Anthropic
    "Claude Opus 5.6": "2026-12-21", "Claude Sonnet 5.6": "2026-12-21", "Claude Fable 5.2": "2026-11-09", "Claude Haiku 5.5": "2026-10-07",
    "Claude Sonnet 5.5": "2026-09-28", "Claude Opus 5.5": "2026-09-22", "Claude Fable 5.1": "2026-09-01", "Claude Opus 5": "2026-07-24",
    "Claude Sonnet 5": "2026-06-30", "Claude Fable 5": "2026-06-09", "Claude Opus 4.8": "2026-05-28", "Claude Opus 4.7": "2026-04-16",
    "Claude Opus 4.6": "2026-02-05", "Claude Haiku 4.5": "2025-10-15",
    # Google
    "Gemini 4 Neon": "2026-11-18", "Gemini 4 Hydrogen": "2026-11-12", "Gemini 4 Carbon": "2026-11-10", "Gemini 4 Argon": "2026-10-13",
    "Gemini 4 Pro": "2026-10-13", "Gemini 4": "2026-10-13",  # "Gemini 4 Pro" is the authors' name; Google has no model called that
    "Gemini 3.8 Flash": "2026-09-02", "Gemini 3.8": "2026-09-02", "Gemini 3.6 Flash": "2026-07-21", "Gemini 3.5 Flash": "2026-05-19",
    "Gemini 3.1 Pro": "2026-02-19", "Gemini 2.5 Pro": "2025-06-17",
    # others
    "Qwen4 35B-A3B": "2026-12-04", "MiniMax M4": "2026-12-03", "StepFun Step 5": "2026-12-01", "Amazon Ergo 1.0": "2026-12-01", "GLM-5.4": "2026-11-23",
    "Inkling 2 Mini": "2026-11-20", "Qwen4 Max": "2026-11-16", "Inkling 2 Small": "2026-11-05", "Hy4": "2026-11-04", "Kimi K3.1 Pro": "2026-10-23", "Kimi K3.1": "2026-10-23",
    "MiniMax M3.1 Flash": "2026-10-19", "Meta Muse Wonder 1.0": "2026-10-12", "Meta Muse Wonder": "2026-10-12", "MiMo-V2.6-Pro": "2026-09-22", "MiMo 2.6": "2026-09-22",
    "Grok 4.7": "2026-09-21", "Grok 4.7 Fast": "2026-09-21", "DeepSeek V4.1 Flash": "2026-09-10", "Meta Muse Spark 1.3": "2026-09-02",
    "Qwen3.8 Flash Next": "2026-08-27", "GLM-5.3 Flash": "2026-08-26", "MiniMax H3 Max": "2026-08-26", "Qwen3.8 27B": "2026-08-14", "Grok 4.6": "2026-08-12",
    "Qwen3.8 Max": "2026-08-03", "Qwen3.8": "2026-08-03", "Kimi K3": "2026-07-16", "Grok 4.5": "2026-07-08", "Seed 2.1 Pro": "2026-06-23", "GLM-5.2": "2026-06-16",
    "DeepSeek V4 Flash": "2026-04-24", "DeepSeek V4 Pro": "2026-04-24",
}


def model_date(labels):
    """Release date of the newest model a card names, as an integer such as 20261211; 0 if no name has a date."""
    return max((int(MODEL_RELEASED[l[0]].replace("-", "")) for l in labels if l[0] in MODEL_RELEASED), default=0)


def gallery_order_key(item):
    labels = item.get("model_labels") or model_labels(item.get("model", ""), item["id"])
    return (int(item["rank_num"]), -model_date(labels), item["order_index"])


def order_labels(labels):
    rank = {n: i for i, n in enumerate(MODEL_LABEL_PRIORITY)}
    return sorted(labels, key=lambda l: rank.get(l[0], len(rank)))


def model_labels(model_text, case_id=""):
    """Normalized model names for a case card, newest frontier models first (MODEL_LABEL_PRIORITY), then in the
    order the Model field gives them: a list of (label, vendor, unverified)."""
    if case_id in MODEL_LABEL_OVERRIDES:
        return order_labels([(n, model_vendor(n), False) for n in MODEL_LABEL_OVERRIDES[case_id]])
    t = re.sub(r"\[([^\]]+)\]\([^)\s]+\)", r"\1", (model_text or "")).strip()
    for rx, rep_with in _SHARED_PREFIX:
        t = rx.sub(rep_with, t)
    if not t or t.lower().startswith("unnamed"):
        return [("Model not named", "none", False)]
    # quoted spellings are not read, except commit co-author lines
    found = _scan_models(_QUOTED_RX.sub(lambda q: q.group(0) if "Co-Authored-By" in q.group(0) else " ", t))
    if not found:
        found = _scan_models(t)
    named = [f for f in found if f[2] > 0]
    if not named:
        named = found
    names = []
    for f in named:
        if f[1] not in names:
            names.append(f[1])
    keep = [n for n in names if not _subsumed(n, names)]
    out = []
    for n in keep:
        unverified = n in UNANNOUNCED_MODEL_NAMES or any(f[1] == n and f[3] for f in named)
        out.append((UNANNOUNCED_MODEL_NAMES.get(n, n), model_vendor(n), unverified))
    return order_labels(out) or [("Model not named", "none", False)]


def model_chips_html(labels):
    """The model row of a card: at most MODEL_LABEL_MAX labels, then "+N". In the page, fitModelRow()
    keeps only the names that fit whole in the card's width and counts the others in "+N"."""
    shown, rest = labels[:MODEL_LABEL_MAX], labels[MODEL_LABEL_MAX:]
    chips = []
    for name, vendor, unverified in shown:
        if vendor == "none":
            tip = "The post names no model" if name == "Model not named" else "The work is not tied to one model"
        elif unverified:
            tip = f"{name}: the name the author gives; the vendor had not announced or released a model by that name"
        else:
            tip = name
        cls = f"model-chip vendor-{vendor}" + (" is-unverified" if unverified else "")
        chips.append(f'<span class="{cls}" title="{html_escape(tip)}">{html_escape(name)}</span>')
    more = ", ".join(n for n, _, _ in rest)
    rest_attr = html_escape("|".join(n for n, _, _ in rest))
    more_extra = f' title="Also: {html_escape(more)}"' if rest else " hidden"
    chips.append(f'<span class="model-chip model-chip-more" data-rest="{rest_attr}"{more_extra}>+{len(rest)}</span>')
    every = ", ".join(n for n, _, _ in labels)
    data = html_escape(json.dumps([[n, v, 1 if u else 0] for n, v, u in labels], ensure_ascii=False))
    return f'<div class="tile-models" aria-label="Models: {html_escape(every)}" data-labels="{data}">{"".join(chips)}</div>'


# ---------------------------------------------------------------------------
# Model filter (2026-12-13, maintainer request): the gallery's Model row. It filters by the names on the
# cards (model_labels). The row shows, for each of the three main vendors, the newest model (first in
# MODEL_LABEL_PRIORITY) and the model with the most cases; "Show all N models" opens every name, grouped by
# vendor, with one pill per vendor for all its models. Counts are cases: a case that names several models
# counts once for each, so the counts add up to more than the number of cases.
# ---------------------------------------------------------------------------
MODEL_FILTER_GROUPS = [("openai", "OpenAI"), ("anthropic", "Anthropic"), ("google", "Google"),
                       ("other", "Other"), ("none", "No specific model")]
MODEL_FILTER_VENDOR_PILL = {"openai": "All OpenAI models", "anthropic": "All Anthropic models",
                            "google": "All Google models", "other": "All other models"}
MODEL_FILTER_FEATURED_VENDORS = ("openai", "anthropic", "google")
# Claude lines in the order the vendor ranks them; other families sort by name
MODEL_FILTER_FAMILY_ORDER = {"claude fable": 0, "claude opus": 1, "claude sonnet": 2, "claude haiku": 3}


def _model_filter_sort_key(name, vendor=""):
    """Within a vendor group: model lines in order, newest version first; names without a version last.
    For GPT and Gemini a bare version ("GPT-6", "Gemini 4") leaves the line open, so it follows that
    version's named lines; elsewhere a bare version is the base model and comes first."""
    prio = {n: i for i, n in enumerate(MODEL_LABEL_PRIORITY)}
    m = re.search(r"\d+(?:\.\d+)?", name)
    if not m:
        return (1, 0, name.lower(), 0.0, 0, 0, name.lower())
    fam = name[:m.start()].strip().lower()
    open_line = 1 if vendor in ("openai", "google") and not name[m.end():].strip() else 0
    return (0, MODEL_FILTER_FAMILY_ORDER.get(fam, 9), fam, -float(m.group(0)), open_line, prio.get(name, 99), name.lower())


def _model_pill_html(name, vendor, count, unverified=False, compact=False):
    if vendor == "none":
        tip = "Cases whose posts name no model" if name == "Model not named" else "Works not tied to one model"
    elif unverified:
        tip = f"{name}: the name the author gives; the vendor had not announced or released a model by that name"
    else:
        tip = f"{count} {'case names' if count == 1 else 'cases name'} {name}"
    cls = (f"filter-pill model-pill vendor-{vendor}" + (" is-unverified" if unverified else "")
           + (" is-compact" if compact else ""))
    return (f'<button type="button" class="{cls}" aria-pressed="false" data-model="{html_escape(name)}" '
            f'title="{html_escape(tip)}" onclick="setModelFilter(this.dataset.model)">'
            f'<span class="vendor-dot" aria-hidden="true"></span><span>{html_escape(name)} ({count})</span></button>')


def build_model_filter_html(gallery_items):
    counts, flagged, vendor_of = collections.Counter(), collections.Counter(), {}
    vendor_cases = collections.Counter()
    for it in gallery_items:
        labels = it.get("model_labels") or model_labels(it.get("model", ""), it["id"])
        names = []
        for name, vendor, unverified in labels:
            if name in names:
                continue
            names.append(name)
            counts[name] += 1
            flagged[name] += 1 if unverified else 0
            vendor_of[name] = vendor
        for v in {vendor_of[n] for n in names}:
            vendor_cases[v] += 1
    # a pill gets the dashed outline only when every card that names the model has it
    unverified_of = {n: flagged[n] == counts[n] for n in counts}

    featured = []
    for v in MODEL_FILTER_FEATURED_VENDORS:
        named = [n for n in counts if vendor_of[n] == v and re.search(r"\d", n) and not unverified_of[n]]
        newest = next((n for n in MODEL_LABEL_PRIORITY if n in named), None)
        most = max(named, key=lambda n: (counts[n], n), default=None)
        for n in (newest, most):
            if n and n not in featured:
                featured.append(n)

    featured_html = "".join(_model_pill_html(n, vendor_of[n], counts[n]) for n in featured)
    groups_html = []
    for v, title in MODEL_FILTER_GROUPS:
        names = sorted((n for n in counts if vendor_of[n] == v), key=lambda n: _model_filter_sort_key(n, v))
        if not names:
            continue
        pills = []
        if v in MODEL_FILTER_VENDOR_PILL:
            pills.append(
                f'<button type="button" class="filter-pill model-pill vendor-{v} is-vendor is-compact" aria-pressed="false" '
                f'data-model="vendor:{v}" title="Cases that name at least one {html_escape(title if v != "other" else "other")} model" '
                f'onclick="setModelFilter(this.dataset.model)"><span class="vendor-dot" aria-hidden="true"></span>'
                f'<span>{MODEL_FILTER_VENDOR_PILL[v]} ({vendor_cases[v]})</span></button>')
        pills += [_model_pill_html(n, v, counts[n], unverified_of[n], compact=True) for n in names]
        groups_html.append(
            f'<div class="model-group" role="group" aria-label="{html_escape(title)}">'
            f'<div class="model-group-label">{html_escape(title)}</div>'
            f'<div class="filter-pills">{"".join(pills)}</div></div>')

    n_models = len(counts)
    note = "A case appears under each model credited by its author."
    if any(unverified_of.values()):
        note += " A dashed outline marks a name the author used for a model the vendor had not announced."

    # The model dock (2026-12-13, maintainer request): the same choices in one select at the bottom of the
    # screen, shown once the filter card has scrolled away, so a reader deep in the gallery can switch model.
    def opt(value, label):
        return f'<option value="{html_escape(value)}">{html_escape(label)}</option>'
    dock_groups = [f'<optgroup label="Newest and most used">{"".join(opt(n, f"{n} ({counts[n]})") for n in featured)}</optgroup>']
    for v, title in MODEL_FILTER_GROUPS:
        names = sorted((n for n in counts if vendor_of[n] == v), key=lambda n: _model_filter_sort_key(n, v))
        if not names:
            continue
        opts = [opt(f"vendor:{v}", f"{MODEL_FILTER_VENDOR_PILL[v]} ({vendor_cases[v]})")] if v in MODEL_FILTER_VENDOR_PILL else []
        opts += [opt(n, f"{n} ({counts[n]})") for n in names]
        dock_groups.append(f'<optgroup label="{html_escape(title)}">{"".join(opts)}</optgroup>')
    dock_html = f"""
        <!-- Model dock: switch model from the bottom of the screen -->
        <div class="model-dock" id="model-dock" role="region" aria-label="Switch model" hidden>
          <label class="model-dock-label" for="model-dock-select">Model</label>
          <select id="model-dock-select" onchange="dockSetModel(this.value)">
            <option value="all">All models ({len(gallery_items):,})</option>
            {"".join(dock_groups)}
          </select>
          <span class="model-dock-count" aria-live="polite"><strong id="model-dock-count">{len(gallery_items)}</strong> <span id="model-dock-noun">cases</span></span>
          <button type="button" class="model-dock-filters" onclick="scrollToAnchor(document.querySelector('.gallery-controls-card'), true)">All filters ↑</button>
        </div>
"""
    row_html = f"""
          <!-- Row 3: Model Filter -->
          <div class="filter-row model-filter-row">
            <div class="filter-label">Model</div>
            <div class="model-filter-body">
              <div class="filter-pills model-featured" role="group" aria-label="Filter by model">
                <button type="button" class="filter-pill model-pill active" aria-pressed="true" data-model="all" onclick="setModelFilter('all')">
                  All models ({len(gallery_items):,})
                </button>
                {featured_html}
                <button type="button" class="filter-pill model-pill model-chosen" id="model-chosen-pill" aria-pressed="false" data-model="" onclick="setModelFilter(this.dataset.model)" hidden></button>
                <button type="button" class="filter-pill model-more-toggle" id="model-more-toggle" aria-expanded="false" aria-controls="model-more-panel" onclick="toggleModelMore()">
                  <span class="model-more-text" data-open="Show all {n_models} models" data-close="Hide the model list">Show all {n_models} models</span>
                  <span class="model-more-chev" aria-hidden="true">▾</span>
                </button>
              </div>
              <div class="model-more-panel" id="model-more-panel" hidden>
                {"".join(groups_html)}
                <p class="model-more-note">{note}</p>
              </div>
            </div>
          </div>
"""
    return row_html, dock_html


QUESTIONED_TITLE = "Please note: this result has been questioned. Open the case for the details."


def questioned_html(text):
    """A "Questioned:" line as HTML for the case viewer: Markdown links open in a new tab, the rest is escaped."""
    out, pos = [], 0
    for m in re.finditer(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", text):
        out.append(html_escape(text[pos:m.start()]))
        out.append(f'<a href="{html_escape(m.group(2))}" target="_blank" rel="noopener noreferrer">{html_escape(m.group(1))}</a>')
        pos = m.end()
    out.append(html_escape(text[pos:]))
    return re.sub(r"\[([^\]]+)\]\(#[^)]*\)", r"\1", "".join(out)).replace("**", "")


def questioned_badge_html(n_questioned=0, n_total=0):
    """The small label on a card ("? Questioned"); narrow phone cards keep the question mark only."""
    if n_total:
        title = f"Please note: {n_questioned} of the {n_total} cases in this stack have been questioned."
        words = f" {n_questioned} questioned"
    else:
        title, words = QUESTIONED_TITLE, " Questioned"
    return f'<span class="tile-badge-questioned" title="{html_escape(title)}">?<span class="q-detail">{words}</span></span>'


def rank_badge_html(item):
    """A card's rank badge. Narrow phone cards show the rank and hide the words after it."""
    head, sep, tail = item['rank_label'].partition(' · ')
    words = f'{head}<span class="rank-detail"> · {tail}</span>' if sep else head
    return f'<span class="tile-badge-rank {item["rank"]}">{words}</span>'


def render_tile_html(item, stack_id=""):
    domain_class = f"cat-{item['domain']}"
    source_url = item.get("source_url", "#")
    has_link = source_url and source_url != "#"
    code_url = item.get("code_url", "")
    code_label = item.get("code_label", "Code")
    code_url2 = item.get("code_url2", "")
    code_label2 = item.get("code_label2", "")
    demo_url = item.get("demo_url", "")
    video_url = item.get("video_url", "")
    rank_num = item["rank_num"]
    rank_class = item["rank"]
    sub_text = item.get("subsection", "")
    # Show exactly what the creator tested. The section name remains searchable.
    context = item.get("setting") or item.get("input")
    if context:
        sub_text = sub_text + " · " + context
    label = html_escape(context or sub_text)
    sub_badge = f'<span class="tile-subcat-badge" title="{html_escape(sub_text)}">{label}</span>' if sub_text else ""
    
    # &nbsp; keeps "· Platform" on the same line as the last word of the name.
    if has_link:
        author_html = f'<a href="{source_url}" target="_blank" rel="noopener noreferrer" class="tile-author-link" title="Open original post on {item["platform"]}">{item["author"]}&nbsp;<span class="tile-platform">· {item["platform"]} ↗</span></a>'
        desc_html = f'<a href="{source_url}" target="_blank" rel="noopener noreferrer" class="tile-desc-link" title="Open original post on {item["platform"]}">{item["title"]}</a>'
    else:
        author_html = f'{item["author"]}&nbsp;<span class="tile-platform">· {item["platform"]}</span>'
        desc_html = f'{item["title"]}'
    for co_name, co_url in item.get("coauthors", []):
        author_html += f' and <a href="{co_url}" target="_blank" rel="noopener noreferrer" class="tile-author-link" title="Open original post on {item["platform"]}">{co_name}&nbsp;<span class="tile-platform">· {item["platform"]} ↗</span></a>'

    if sub_badge:
        # Narrow phone cards keep this line only when it says what was tested.
        wrap_class = "tile-subcat-wrap has-context" if context else "tile-subcat-wrap"
        author_html = f'{author_html} <span class="{wrap_class}"><span class="tile-subcat-sep">·</span> {sub_badge}</span>'

    # A repository or a live demo may itself be the creator's original source.
    post_btn = (f'''<a href="{source_url}" target="_blank" rel="noopener noreferrer" class="tile-btn btn-post" title="Open source post on {item['platform']}">
            <span>Post</span> ↗
          </a>''' if source_url not in (code_url, code_url2, demo_url) else '')
    # Action Buttons per Rank
    if rank_num == 1:
        if code_url2:
            lbl1 = "TheOffice" if "TheOffice" in code_url else "Code 1"
            lbl2 = "SpongeBob" if "SpongeBob" in code_url2 else "Code 2"
            actions_html = f'''
        <div class="tile-action-btns">
          <a href="{code_url}" target="_blank" rel="noopener noreferrer" class="tile-btn btn-code" title="View {lbl1} repository on GitHub">
            <svg width="12" height="12" viewBox="0 0 16 16" fill="currentColor"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"></path></svg>
            <span>{lbl1}</span> ↗
          </a>
          <a href="{code_url2}" target="_blank" rel="noopener noreferrer" class="tile-btn btn-code" title="View {lbl2} repository on GitHub">
            <svg width="12" height="12" viewBox="0 0 16 16" fill="currentColor"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"></path></svg>
            <span>{lbl2}</span> ↗
          </a>
          {post_btn}
        </div>
        '''
        else:
            code_href = code_url or source_url
            code_host = urllib.parse.urlparse(code_href).netloc.replace('www.', '')
            code_title = ("View implementation code on GitHub" if code_host.endswith('github.com')
                          else f"View implementation code on {code_host}")
            demo_btn = (f'''
          <a href="{demo_url}" target="_blank" rel="noopener noreferrer" class="tile-btn btn-interactive" title="Open the interactive demo">
            <span>Demo</span> ↗
          </a>''' if demo_url else '')
            actions_html = f'''
        <div class="tile-action-btns">
          <a href="{code_href}" target="_blank" rel="noopener noreferrer" class="tile-btn btn-code" title="{code_title}">
            <svg width="12" height="12" viewBox="0 0 16 16" fill="currentColor"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"></path></svg>
            <span>Code</span> ↗
          </a>{demo_btn}
          {post_btn}
        </div>
        '''
    elif rank_num == 2:
        actions_html = f'''
        <div class="tile-action-btns">
          <a href="{demo_url or source_url}" target="_blank" rel="noopener noreferrer" class="tile-btn btn-interactive" title="Inspect interactive 3D web application / viewer">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/><line x1="2" y1="12" x2="22" y2="12"/></svg>
            <span><span class="btn-long">Interactive </span>Demo</span> ↗
          </a>
          {post_btn}
        </div>
        '''
    else:
        actions_html = f'''
        <div class="tile-action-btns">
          <a href="{source_url}" target="_blank" rel="noopener noreferrer" class="tile-btn btn-post" title="View recorded demonstration on {item['platform']}">
            <span><span class="btn-long">View </span>Post</span> ↗
          </a>
        </div>
        '''

    safe_title = item['title'].replace("'", "\\'").replace('"', '&quot;')
    safe_desc = item['desc'].replace("'", "\\'").replace('"', '&quot;')
    all_authors = " and ".join([item['author']] + [n for n, _ in item.get('coauthors', [])])
    safe_author = all_authors.replace("'", "\\'").replace('"', '&quot;')
    safe_source = source_url.replace("'", "\\'")
    safe_platform = item['platform'].replace("'", "\\'")
    safe_code = code_url.replace("'", "\\'")
    safe_demo = demo_url.replace("'", "\\'")
    safe_video = video_url.replace("'", "\\'")
    safe_rank_lbl = item['rank_label'].replace("'", "\\'")
    safe_model = item.get('model', '').replace("'", "\\'").replace('"', '&quot;')
    safe_tools = item.get('tools', '').replace("'", "\\'").replace('"', '&quot;')
    safe_sub = sub_text.replace("'", "\\'")

    safe_code2 = code_url2.replace("'", "\\'")
    safe_label2 = code_label2.replace("'", "\\'")
    video_badge = '<span class="tile-badge-video" title="Direct video playback available">▶ Video</span>' if video_url else ''
    q_text = item.get('questioned', '')
    q_badge = questioned_badge_html() if q_text else ''
    q_attr = f' data-questioned="{html_escape(questioned_html(q_text))}"' if q_text else ''
    animation_url = item.get("animation_url")
    animation_arg = f", '{animation_url}'" if animation_url else ""
    if animation_url and not video_url:
        video_badge = '<span class="tile-badge-video" title="Animated preview">GIF</span>'
    onclick_js = f"openShowcaseModal('{item['img_url']}', '{item['id']}', '{safe_title}', '{safe_author}', '{safe_source}', '{safe_platform}', '{safe_rank_lbl}', '{rank_class}', '{safe_code}', '{safe_demo}', '{safe_video}', '{safe_model}', '{safe_tools}', '{safe_sub}', '{safe_code2}', '{safe_label2}'{animation_arg})"

    remote_fallback = item.get('remote_img', '')
    rel_img_val = item.get('rel_img', '')
    onerror_attr = (f' onerror="this.onerror=null;if(this.src.indexOf(\'frank-zy-dou.github.io\')===-1){{this.src=\'{remote_fallback}\';}}"'
                    if rel_img_val and remote_fallback else '')

    if item['img_url']:
        media_wrap_html = f"""<div class="tile-img-wrap" role="button" tabindex="0" aria-label="Open preview of {item['id']}" onclick="{onclick_js}">
        <img src="{item['img_url']}" alt="{item['id']}" loading="lazy" decoding="async"{onerror_attr}>
        <div class="tile-badges-overlay">
          <span class="tile-badge-id">{item['id']}</span>
          {rank_badge_html(item)}
        </div>
        {video_badge}
        {q_badge}
      </div>"""
    else:
        media_wrap_html = f"""<div class="tile-img-wrap tile-img-text-only" role="button" tabindex="0" aria-label="Open preview of {item['id']}" onclick="{onclick_js}">
        <div class="tile-text-only-placeholder">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="opacity:0.6;margin-bottom:6px;"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line><polyline points="10 9 9 9 8 9"></polyline></svg>
          <span style="font-size:0.75rem;font-weight:600;letter-spacing:0.04em;text-transform:uppercase;color:var(--ink-muted,#888);">Text Commentary Only</span>
        </div>
        <div class="tile-badges-overlay">
          <span class="tile-badge-id">{item['id']}</span>
          {rank_badge_html(item)}
        </div>
        {q_badge}
      </div>"""

    # Only what data-id, data-author and data-desc do not already carry (the filter joins them on first use).
    search_blob = " ".join(str(v) for v in [
        all_authors if all_authors != item['author'] else '', item['platform'], sub_text,
        'games ' + item['game_category'] if 'game_category' in item else '',
        item.get('model', ''), item.get('tools', ''), 'questioned' if q_text else ''] if v).lower()

    game_attr = ""
    if "game_category" in item:
        game_attr = f' data-game-category="{html_escape(item["game_category"])}"'
        if demo_url:
            game_attr += ' data-has-demo="1"'
    stack_attr = f' data-stack="{stack_id}"' if stack_id else ""
    co_class = " has-coauthors" if item.get("coauthors") else ""
    labels = item.get("model_labels") or model_labels(item.get("model", ""), item["id"])
    # for the Model filter: the card's model names and their vendors, "|"-separated
    models_attr = (f' data-models="{html_escape("|".join(dict.fromkeys(l[0] for l in labels)))}"'
                   f' data-vendors="{"|".join(sorted({l[1] for l in labels}))}"'
                   + (f' data-mdate="{model_date(labels)}"' if model_date(labels) else ""))
    return f"""
    <div class="gallery-tile {domain_class} {rank_class}{co_class}" data-domain="{item['domain']}" data-rank="{item['rank']}" data-rank-num="{item['rank_num']}" data-order="{item['order_index']}" data-id="{item['id']}" data-author="{html_escape(item['author'])}" data-desc="{html_escape(item['title'] + ' ' + item['desc'])}" data-search="{html_escape(search_blob)}"{q_attr}{models_attr}{stack_attr}{game_attr}>
      {media_wrap_html}
      <div class="tile-meta">
        {model_chips_html(labels)}
        <div class="tile-author">{author_html}</div>
        <div class="tile-desc">{desc_html}</div>
        <div class="tile-footer">{actions_html}</div>
      </div>
    </div>
    """


# ---------------------------------------------------------------------------
# Series stacks (maintainer request, 2026-11-26): the cases one author has in one
# subsection are shown as a single stacked card; clicking it opens a viewer that lays
# out every case of the stack. The member tiles stay in the grid, hidden while the
# stack is shown, so filters, counts, sorting and links to a case keep working.
# ---------------------------------------------------------------------------
STACK_MIN = 2  # an author's cases in one subsection form a stack from this many on


def author_key(item):
    """Who a case belongs to, for stacking: the @handle when the name carries one."""
    m = re.search(r"\(@([A-Za-z0-9_]+)\)", item.get("author", ""))
    if m:
        return m.group(1).lower()
    m = re.match(r"https?://(?:www\.)?(?:x|twitter)\.com/([^/?#]+)/", item.get("source_url", ""))
    if m:
        return m.group(1).lower()
    return re.sub(r"\s+", " ", item.get("author", "")).strip().lower()


def author_profile_url(item):
    """The author's public profile when the source is an X post, else ''."""
    m = re.match(r"https?://(?:www\.)?(?:x|twitter)\.com/([A-Za-z0-9_]+)/status/", item.get("source_url", ""))
    return f"https://x.com/{m.group(1)}" if m else ""


STACK_ICON = ('<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
              'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="12 2 2 7 12 12 22 7 12 2"></polygon>'
              '<polyline points="2 17 12 22 22 17"></polyline><polyline points="2 12 12 17 22 12"></polyline></svg>')


def render_stack_html(stack_id, members, domain_title, subsection=None):
    """The stacked card for one author's cases in one subsection (members in archive order)."""
    first = members[0]
    n = len(members)
    sub_text = subsection or first.get("subsection", "")
    from html import unescape
    author = html_escape(unescape(first["author"]))  # README names may carry entities such as &#124;
    profile = author_profile_url(first)
    platform = first["platform"]
    if profile:
        author_html = (f'<a href="{profile}" target="_blank" rel="noopener noreferrer" class="tile-author-link" '
                       f'title="Open the author\'s profile on X">{author}&nbsp;<span class="tile-platform">· X ↗</span></a>')
    else:
        author_html = f'{author}&nbsp;<span class="tile-platform">· {platform}</span>'
    if sub_text:
        author_html += (f' <span class="tile-subcat-wrap"><span class="tile-subcat-sep">·</span> '
                        f'<span class="tile-subcat-badge" title="{sub_text}">{sub_text}</span></span>')

    def img_tag(it, cls, alt):
        if not it.get("img_url"):
            return ""
        fb = it.get("remote_img", "").replace("'", "%27").replace('"', "%22")
        onerr = (f' onerror="this.onerror=null;if(this.src.indexOf(\'frank-zy-dou.github.io\')===-1){{this.src=\'{fb}\';}}"'
                 if it.get("rel_img") and fb else "")
        src = it["img_url"].replace('"', "%22")
        return f'<img class="{cls}" src="{src}" alt="{alt}" loading="lazy"{onerr}>'

    cover = img_tag(first, "stack-cover-img", first["id"])
    if not cover:
        cover = '<div class="stack-cover-empty" aria-hidden="true"></div>'
    thumbs = "".join(img_tag(it, "stack-thumb", "") for it in members[1:4])
    more = f'<span class="stack-more">+{n - 4}</span>' if n > 4 else ""
    plain_author = unescape(first["author"])
    titles = "; ".join(html_escape(unescape(it["title"])) for it in members[:3])
    ranks = [sum(1 for it in members if it["rank_num"] == r) for r in (1, 2, 3)]
    rank_words = ("with code (Rank 1)", "with an interactive demo (Rank 2)", "with demonstration media only (Rank 3)")
    dots = "".join(
        f'<span class="stack-rank-dot rank-{r}" data-rank-dot="{r}" title="{c} {"case" if c == 1 else "cases"} {rank_words[r - 1]}"'
        f'{"" if c else " hidden"}>{c}</span>'
        for r, c in zip((1, 2, 3), ranks))
    ids = " ".join(it["id"] for it in members)
    stack_labels, seen_labels = [], set()
    for it in members:
        for lab in it.get("model_labels") or model_labels(it.get("model", ""), it["id"]):
            if lab[0] not in seen_labels:
                seen_labels.add(lab[0])
                stack_labels.append(lab)
    if len(stack_labels) > 1:  # "Model not named" only when no member names a model
        stack_labels = [lab for lab in stack_labels if lab[0] != "Model not named"] or stack_labels
    label = html_escape(f"Open the {n} cases by {plain_author} in {sub_text}")
    n_q = sum(1 for it in members if it.get("questioned"))
    return f"""
    <div class="gallery-stack cat-{first['domain']}" data-stack-id="{stack_id}" data-domain="{first['domain']}" data-domain-title="{html_escape(domain_title)}" data-sub="{html_escape(sub_text)}" data-author-name="{html_escape(plain_author)}" data-author-url="{profile}" data-members="{ids}" data-painted="{ids}">
      <span class="stack-sheet stack-sheet-2" aria-hidden="true"></span>
      <span class="stack-sheet stack-sheet-1" aria-hidden="true"></span>
      <div class="stack-front">
        <div class="tile-img-wrap stack-cover" role="button" tabindex="0" aria-haspopup="dialog" aria-label="{label}" onclick="openStackModal(this.closest('.gallery-stack'))">
          {cover}
          <div class="tile-badges-overlay">
            <span class="stack-count-badge">{STACK_ICON}<span class="stack-count">{n} cases</span></span>
            {questioned_badge_html(n_q, n) if n_q else ""}
          </div>
          <div class="stack-strip" aria-hidden="true">{thumbs}{more}</div>
        </div>
        <div class="tile-meta">
          {model_chips_html(stack_labels)}
          <div class="tile-author">{author_html}</div>
          <div class="tile-desc stack-titles">{titles}</div>
          <div class="tile-footer stack-footer">
            <button type="button" class="tile-btn btn-stack" onclick="openStackModal(this.closest('.gallery-stack'))">{STACK_ICON}<span class="stack-open-label">View all {n}</span></button>
            <span class="stack-rank-dots">{dots}</span>
          </div>
        </div>
      </div>
    </div>
    """

# ---------------------------------------------------------------------------
# LLM tools: the archive's tool table, CAD and BIM and 2D tooling lists and Resources,
# shown as their own gallery category. Tools are not cases: no rank, not counted.
# ---------------------------------------------------------------------------
ARCHIVE_PAGES = "https://frank-zy-dou.github.io/awesome-ai-3d-modeling-robotics/"
# The same files straight from the repository. The page falls back to this when the
# archive's Pages site does not serve a file (for example while a deploy is pending).
ARCHIVE_RAW = "https://raw.githubusercontent.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics/main/"
TOOL_GROUPS = [
    # (group title, sidebar label, kinds from the README tool table)
    ("MCP servers", "MCP Servers", ["MCP server"]),
    ("Coding agents, CLIs and skills", "Coding Agents & Skills", ["coding agent, CLI or skills"]),
    ("Application plug-ins and add-ins", "Plug-ins & Add-ins", ["application plug-in or add-in"]),
    ("Computer use", "Computer Use", ["computer use"]),
    ("Robot harnesses and operating layers", "Robot Harnesses", ["robot harness or operating layer"]),
    ("Physics and robot simulators", "Robot Simulators", ["physics or robot simulator"]),
    ("3D, CAD and game applications", "3D, CAD & Game Apps", ["3D, CAD or game application"]),
    ("Generative 3D, video and reconstruction models", "Generative Models", ["generative 3D, video or reconstruction model"]),
    ("Vendor agentic modes", "Vendor Agentic Modes", ["vendor agentic mode"]),
    ("AI design applications", "AI Design Apps", ["AI-native CAD application", "vendor AI design platform"]),
    ("CAD and BIM tooling", "CAD & BIM Tooling", ["CAD and BIM tooling"]),
    ("Resources", "Resources", ["Resources"]),
]
# Tools shown first in their group, ahead of table rows and earlier bullets (maintainer request)
PINNED_TOOLS = {"MIT-CDFG/scandium"}
# 2D image, video and design tools get their own gallery section, apart from the LLM tools
# (maintainer request); its categories are the README's "####" headings in that list
DESIGN2D_KIND = "2D image, video and design tooling"
DESIGN2D_TITLE = "2D Image, Video & Design"
DESIGN2D_SHORT = {
    "Image and photo editors": "Image & Photo Editors",
    "Creative app suites and connectors": "App Suites & Connectors",
    "Shaders and graphics components": "Shaders & Graphics",
    "Video and motion": "Video & Motion",
    "UI and diagram design skills": "UI & Diagram Skills",
    "Design agents": "Design Agents",
}
# Tools-table rows of that kind have no "####" heading: vendor agents shown working in design
# apps (ego lite drawing in Canva). Their group comes after the README's categories.
DESIGN2D_TABLE_GROUP = "Design agents"


def md_inline_html(text):
    """Escape a README cell and turn its inline markdown (links, `code`, **bold**) into HTML."""
    out, pos = [], 0
    for m in re.finditer(r'\[([^\]]+)\]\(([^)\s]+)\)', text):
        out.append(html_escape(text[pos:m.start()]))
        label, url = m.group(1), m.group(2)
        if url.startswith("assets/"):
            url = ARCHIVE_PAGES + url
        if url.startswith("#"):
            out.append(f'<span class="tool-inline-ref">{html_escape(label)}</span>')
        else:
            out.append(f'<a href="{html_escape(url)}" target="_blank" rel="noopener noreferrer">{html_escape(label)}</a>')
        pos = m.end()
    out.append(html_escape(text[pos:]))
    s = "".join(out)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    return re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)


def parse_llm_tools(readme_text, gallery_items):
    """Tools for LLM agents from the archive README, grouped by kind."""
    lines = readme_text.split("\n")
    case_domain = {str(it['id']).upper(): it['domain'] for it in gallery_items}

    def block(head):
        if head not in lines:
            return []
        a = lines.index(head)
        b = next((k for k in range(a + 1, len(lines)) if lines[k].startswith("## ") or
                  (head.startswith("### ") and lines[k].startswith("### "))), len(lines))
        return lines[a + 1:b]

    def links(cell):
        return re.findall(r'\[([^\]]+)\]\(([^)\s]+)\)', cell)

    tools = []
    for l in block("### Agentic tools and integrations"):
        if not l.startswith("| ") or l.startswith("| Tool |"):
            continue
        cells = [c.strip() for c in l.strip().strip("|").split(" | ")]
        if len(cells) < 5:
            continue
        tool_cell, kind, exposes, cases_cell, code_cell = cells[:5]
        parts = [p.strip() for p in tool_cell.split("<br>")]
        name = re.sub(r'<a id="[^"]*"></a>', '', parts[0]).strip()
        name_links = links(name)
        name_url = name_links[0][1] if name_links else ""
        name = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', name)
        announce = next((u for t, u in links(tool_cell) if t.lower().startswith("vendor announcement")), "")
        still = next((u for t, u in links(tool_cell) if t in ("still", "image") and u.startswith("assets/")), "")
        code_links = links(code_cell)
        code_url = next((u for t, u in code_links if "github.com" in u or "gitlab.com" in u), "")
        page_url = name_url or next((u for t, u in code_links if u != code_url and u.startswith("http")), "")
        tools.append({
            "name": name, "kind": kind, "desc_html": md_inline_html(exposes), "desc_text": exposes,
            "cases": [m.upper() for m in re.findall(r'\(#case-([a-z]+\d+)\)', cases_cell)],
            "code_note_html": md_inline_html(code_cell) if code_cell.lower() != "none" else "",
            "code_url": code_url, "page_url": page_url, "announce_url": announce,
            "img_url": ARCHIVE_PAGES + still if still else "",
        })

    def bullet_tools(head, kind, skip=lambda s: False):
        category = ""
        for l in block(head):
            if l.startswith("#### "):
                category = l[5:].strip()
                continue
            m = re.match(r'- \[([^\]]+)\]\(([^)\s]+)\):?\s*(.*)', l)
            if not m or skip(l):
                continue
            name, url, desc = m.groups()
            tools.append({
                "name": name, "kind": kind, "desc_html": md_inline_html(desc), "desc_text": desc,
                "cases": [c.upper() for c in re.findall(r'\(#case-([a-z]+\d+)\)', desc)],
                "code_note_html": "",
                "code_url": url if ("github.com" in url or "gitlab.com" in url) else "",
                "page_url": "" if ("github.com" in url or "gitlab.com" in url) else url,
                "announce_url": "", "img_url": "", "category": category,
            })

    # OpenTheme and similar entries are FreeCAD resources, not tools for agents
    bullet_tools("### CAD and BIM tooling", "CAD and BIM tooling", skip=lambda s: "rather than agent tooling" in s)
    bullet_tools("### 2D image, video and design tooling", DESIGN2D_KIND)
    bullet_tools("## Resources", "Resources")

    kind_to_group = {k: g for g, _, ks in TOOL_GROUPS for k in ks}
    tools.sort(key=lambda t: t["name"] not in PINNED_TOOLS)  # stable: pinned first, README order otherwise
    for i, t in enumerate(tools):
        if t["kind"] == DESIGN2D_KIND:
            t["domain"] = "design2d"
            t["group"] = t.get("category") or DESIGN2D_TABLE_GROUP
            t["short"] = DESIGN2D_SHORT.get(t["group"], t["group"])
        else:
            t["domain"] = "tools"
            t["group"] = kind_to_group.get(t["kind"], t["kind"][:1].upper() + t["kind"][1:])
            t["short"] = next((s for g, s, _ in TOOL_GROUPS if g == t["group"]), t["group"])
        t["order_index"] = 10000 + i
        t["case_links"] = [(c, case_domain[c]) for c in t["cases"] if c in case_domain]
        # A product image from the tool's own page (assets/tools/<slug>.jpg, sources in
        # assets/tools/SOURCES.md) for tools with no archived still (maintainer request)
        local_img = f"assets/tools/{slugify(t['name'])}.jpg"
        if not t["img_url"] and os.path.exists(os.path.join(WEBSITE_DIR, local_img)):
            t["img_url"] = local_img
    return tools


def render_tool_tile_html(tool):
    short = tool["short"]
    name_html = (f'<a href="{html_escape(tool["page_url"] or tool["code_url"])}" target="_blank" rel="noopener noreferrer" class="tile-desc-link">{html_escape(tool["name"])}</a>'
                 if (tool["page_url"] or tool["code_url"]) else html_escape(tool["name"]))
    if tool["img_url"]:
        media = f'''<div class="tile-img-wrap tool-img-wrap">
        <img src="{html_escape(tool["img_url"])}" alt="{html_escape(tool["name"])}" loading="lazy">
        <div class="tile-badges-overlay"><span class="tile-badge-id">Tool</span><span class="tile-badge-rank tool-kind-badge">{html_escape(short)}</span></div>
      </div>'''
    else:
        media = f'<div class="tool-head-strip"><span class="tile-badge-id">Tool</span><span class="tool-kind-badge">{html_escape(short)}</span></div>'
    cases_html = ""
    if tool["case_links"]:
        chips = "".join(f'<a href="#" class="tool-case-chip" onclick="openArchiveCase(\'{c}\', \'{d}\'); return false;" title="Open case {c}">{c}</a>'
                        for c, d in tool["case_links"])
        cases_html = f'<div class="tool-cases"><span class="tool-cases-label">Used in</span>{chips}</div>'
    btns = []
    if tool["code_url"]:
        btns.append(f'<a href="{html_escape(tool["code_url"])}" target="_blank" rel="noopener noreferrer" class="tile-btn btn-code" title="Open the source repository"><span>Code</span> ↗</a>')
    if tool["page_url"] and tool["page_url"] != tool["code_url"]:
        btns.append(f'<a href="{html_escape(tool["page_url"])}" target="_blank" rel="noopener noreferrer" class="tile-btn btn-interactive" title="Open the tool\'s page"><span>Page</span> ↗</a>')
    if tool["announce_url"]:
        btns.append(f'<a href="{html_escape(tool["announce_url"])}" target="_blank" rel="noopener noreferrer" class="tile-btn btn-post" title="Open the vendor announcement"><span>Announcement</span> ↗</a>')
    note_html = f'<div class="tool-code-note">{tool["code_note_html"]}</div>' if tool["code_note_html"] else ""
    search_blob = " ".join([tool["group"], " ".join(tool["cases"])]).lower()  # name, kind and text are in data-id, data-author, data-desc
    return f"""
    <div class="gallery-tile tool-tile cat-tools" data-domain="{tool['domain']}" data-rank="tool" data-rank-num="9" data-order="{tool['order_index']}" data-id="{html_escape(tool['name'])}" data-author="{html_escape(tool['kind'])}" data-desc="{html_escape(tool['name'] + ' ' + tool['desc_text'])}" data-search="{html_escape(search_blob)}">
      {media}
      <div class="tile-meta">
        <div class="tile-author tool-name">{name_html}</div>
        <div class="tile-desc tool-desc">{tool['desc_html']}</div>
        {cases_html}
        {note_html}
        <div class="tile-footer"><div class="tile-action-btns">{''.join(btns)}</div></div>
      </div>
    </div>
    """


def group_llm_tools(llm_tools):
    """LLM tools in TOOL_GROUPS order; 2D tools (no TOOL_GROUPS entry) in README category order,
    with the tools-table group last."""
    grouped = {}
    for t in llm_tools:
        grouped.setdefault(t["group"], []).append(t)
    known = {x for x, _, _ in TOOL_GROUPS}
    rest = sorted((g for g in grouped if g not in known),
                  key=lambda g: (g == DESIGN2D_TABLE_GROUP, min(t["order_index"] for t in grouped[g])))
    order = [g for g, _, _ in TOOL_GROUPS] + rest
    return [(g, grouped[g]) for g in order if g in grouped]


def tool_section_slug(domain, g_title):
    return ("tools-" if domain == "tools" else domain + "-") + slugify(g_title)


def game_groups(items):
    """Project cases into the collection without changing the survey's domain counts."""
    groups = {category: [] for category in GAME_CATEGORIES}
    for item in items:
        category = item.get("game_category")
        if category:
            groups.setdefault(category, []).append(item)
    return {title: rows for title, rows in groups.items() if rows}


def game_links(groups, sidebar=False):
    links = []
    for title, cases in groups.items():
        slug = "sub-games-" + slugify(title)
        short_title = title.replace(" and ", " & ")
        label = html_escape(short_title.title() if sidebar else short_title)
        if sidebar:
            links.append(f"""<li><a href="#{slug}" class="sidebar-sub-link" data-sub-slug="{slug}" data-domain="games" onclick="handleSidebarJump(event, '{slug}')">
              <span class="sub-name">{label}</span><span class="sub-cnt" id="badge-{slug}" data-category="{html_escape(title)}">{len(cases)}</span>
            </a></li>""")
        else:
            links.append(f"""<a href="#{slug}" onclick="handleSidebarJump(event, '{slug}')">{label} <span id="jump-{slug}">{len(cases)}</span></a>""")
    return "\n".join(links)


def build_gallery_sidebar_html(gallery_items, games, llm_tools=None, n_suites=None, design_tools=None):
    grouped = {}
    for item in gallery_items:
        d = item['domain']
        sub = item['subsection']
        grouped.setdefault(d, {}).setdefault(sub, []).append(item)

    sidebar_html = []
    sidebar_html.append('''
    <aside class="gallery-toc-sidebar" id="gallery-toc-sidebar">
      <div class="sidebar-header">
        <div class="sidebar-tag">Case archive</div>
        <div class="sidebar-title">Browse by domain</div>
      </div>
      <a href="#view-gallery" class="sidebar-overview-link" onclick="jumpToGalleryOverview(event)" title="Jump to top filters and overview">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline></svg>
        <span>Overview &amp; Filters</span>
      </a>
      <nav class="sidebar-nav">
    ''')

    for d_cfg in DOMAINS_CONFIG:
        d_id = d_cfg['id']
        d_title = d_cfg['short_title']
        sub_dict = grouped.get(d_id, {})
        d_total = sum(len(items) for items in sub_dict.values())

        sidebar_html.append(f'''
        <div class="sidebar-domain-group" data-domain="{d_id}" id="nav-group-{d_id}">
          <a href="#domain-{d_id}" class="sidebar-domain-head" data-domain="{d_id}" onclick="handleSidebarJump(event, 'domain-{d_id}')">
            <span>{d_title}</span>
            <span class="sidebar-domain-count" id="badge-domain-{d_id}">{d_total}</span>
          </a>
          <ul class="sidebar-sub-list">
        ''')

        for sub_title, items in sub_dict.items():
            slug = slugify(sub_title)
            short_label = d_cfg['sub_short_names'].get(sub_title, sub_title)
            count = len(items)
            sidebar_html.append(f'''
            <li>
              <a href="#sub-{slug}" class="sidebar-sub-link" data-sub-slug="sub-{slug}" data-domain="{d_id}" onclick="handleSidebarJump(event, 'sub-{slug}')">
                <span class="sub-name" title="{sub_title}">{short_label}</span>
                <span class="sub-cnt" id="badge-sub-{slug}">{count}</span>
              </a>
            </li>
            ''')

        sidebar_html.append('''
          </ul>
        </div>
        ''')

    sidebar_html.append(f"""
        <div class="sidebar-domain-group games-nav" data-domain="games" id="nav-group-games">
          <a class="sidebar-domain-head" data-domain="games" href="#domain-games" onclick="browseGames(event)" title="Browse games across the survey">
            <span>Games</span>
            <span class="sidebar-domain-count" id="badge-domain-games">{sum(map(len, games.values()))}</span>
          </a>
          <ul class="sidebar-sub-list">{game_links(games, sidebar=True)}</ul>
          <a class="games-exit" href="#view-gallery" onclick="leaveGames(event)">← All domains</a>
        </div>
    """)

    for d_id, d_title, d_tools in (("design2d", DESIGN2D_TITLE, design_tools), ("tools", "LLM Tools", llm_tools)):  # LLM Tools last
        if not d_tools:
            continue
        sidebar_html.append(f'''
        <div class="sidebar-domain-group" data-domain="{d_id}" id="nav-group-{d_id}">
          <a href="#domain-{d_id}" class="sidebar-domain-head" data-domain="{d_id}" onclick="handleSidebarJump(event, 'domain-{d_id}')">
            <span>{d_title}</span>
            <span class="sidebar-domain-count" id="badge-domain-{d_id}">{len(d_tools)}</span>
          </a>
          <ul class="sidebar-sub-list">
        ''')
        for g_title, items in group_llm_tools(d_tools):
            slug = tool_section_slug(d_id, g_title)
            short = items[0]["short"]
            sidebar_html.append(f'''
            <li>
              <a href="#sub-{slug}" class="sidebar-sub-link" data-sub-slug="sub-{slug}" data-domain="{d_id}" onclick="handleSidebarJump(event, 'sub-{slug}')">
                <span class="sub-name" title="{g_title}">{short}</span>
                <span class="sub-cnt" id="badge-sub-{slug}">{len(items)}</span>
              </a>
            </li>
            ''')
        sidebar_html.append('''
          </ul>
        </div>
        ''')

    sidebar_html.append('''
      </nav>
      <div class="sidebar-extra-section" style="margin-top: 1.25rem; padding-top: 0.85rem; border-top: 1px solid var(--border-subtle);">
        <a href="#benchmarks" class="sidebar-domain-head" onclick="openBenchmarks(event)" style="color: var(--mit-red); display: flex; align-items: center; justify-content: space-between; text-decoration: none; font-weight: 600;">
          <span>Benchmarks ↗</span>
          <span class="sidebar-domain-count">@@NSUITES@@</span>
        </a>
      </div>
    </aside>
    ''')
    return "\n".join(sidebar_html).replace("@@NSUITES@@", str(n_suites if n_suites is not None else ""))

def build_gallery_sections_html(gallery_items, llm_tools=None, design_tools=None):
    html = [build_case_sections_html(gallery_items)]
    sections = [  # LLM Tools last
        ("design2d", "2D Image, Video &amp; Design Tools", design_tools,
         "{n} applications, agent connectors and components for 2D image, video and design work, as listed in the companion archive. Tools are listed separately and excluded from the case counts."),
        ("tools", "Tools for LLM Agents", llm_tools,
         "{n} MCP servers, coding agents, plug-ins, robot harnesses, simulators, design applications and resources that models use in the archived cases, as listed in the companion archive. Tools are listed separately and excluded from the case counts."),
    ]
    for d_id, d_title, d_tools, d_desc in sections:
        if not d_tools:
            continue
        n = len(d_tools)
        html.append(f'''
        <section class="gallery-domain-section tools-domain-section" id="domain-{d_id}" data-domain="{d_id}">
          <div class="gallery-domain-header">
            <div class="domain-header-left">
              <span class="domain-label-badge">Tools</span>
              <h3 class="gallery-domain-title">{d_title}</h3>
            </div>
            <span class="domain-count-badge" id="domain-head-cnt-{d_id}">
              <span class="domain-visible-cnt" id="cnt-domain-{d_id}">{n}</span> Tools
            </span>
          </div>
          <p class="domain-header-desc">{d_desc.format(n=n)}</p>
        ''')
        for g_title, items in group_llm_tools(d_tools):
            slug = tool_section_slug(d_id, g_title)
            html.append(f'''
          <div class="gallery-subsection-block" id="sub-{slug}" data-domain="{d_id}" data-sub-slug="sub-{slug}" data-sub="{g_title}">
            <div class="gallery-subsection-header">
              <h4 class="gallery-subsection-title">{g_title}</h4>
              <span class="gallery-subsection-badge">
                <span class="sub-visible-cnt" id="cnt-sub-{slug}">{len(items)}</span> <span class="sub-noun" data-one="tool" data-many="tools">{"tool" if len(items) == 1 else "tools"}</span>
              </span>
            </div>
            <div class="gallery-tiles-grid" id="grid-sub-{slug}">
              {"".join(render_tool_tile_html(t) for t in items)}
            </div>
          </div>
            ''')
        html.append('''
        </section>
        ''')
    return "\n".join(html)


def build_case_sections_html(gallery_items, games=None):
    grouped = {}
    for item in gallery_items:
        d = item['domain']
        sub = item['subsection']
        grouped.setdefault(d, {}).setdefault(sub, []).append(item)

    html = []
    configs = DOMAINS_CONFIG
    if games is not None:
        grouped = {"games": games}
        configs = [dict(id="games", title="Games", badge="Collection",
                        desc="Explore games, worlds and the work behind them. Each case also appears in its original domain.")]
    for d_cfg in configs:
        d_id = d_cfg['id']
        d_badge = d_cfg['badge']
        d_title = d_cfg['title']
        sub_dict = grouped.get(d_id, {})
        d_total = sum(len(items) for items in sub_dict.values())
        d_desc = d_cfg['desc'].format(count=d_total)

        html.append(f'''
        <section class="gallery-domain-section" id="domain-{d_id}" data-domain="{d_id}">
          <div class="gallery-domain-header">
            <div class="domain-header-left">
              <span class="domain-label-badge">{d_badge}</span>
              <h3 class="gallery-domain-title">{d_title}</h3>
            </div>
            <span class="domain-count-badge" id="domain-head-cnt-{d_id}">
              <span class="domain-visible-cnt" id="cnt-domain-{d_id}">{d_total}</span> <span class="domain-count-noun">cases</span>
            </span>
          </div>
          <p class="domain-header-desc">{d_desc}</p>
        ''')

        if games is not None:
            html.append(f'<nav class="games-jumps" aria-label="Game categories">{game_links(games)}</nav>')
        for sub_title, items in sub_dict.items():
            slug = ("games-" if games is not None else "") + slugify(sub_title)
            # default order: rank 1, 2, 3; within a rank the newest model first, then archive order
            items = sorted(items, key=gallery_order_key)
            # one stack per author with STACK_MIN or more cases here, placed where the
            # author's first case sits; the member tiles follow in the same order
            by_author = {}
            for it in items:
                by_author.setdefault(author_key(it), []).append(it)
            stack_of = {}
            for key, members in by_author.items():
                if len(members) >= STACK_MIN:
                    key_slug = (slugify(key) or "author") + "-" + hashlib.md5(key.encode("utf-8")).hexdigest()[:6]
                    for it in members:
                        stack_of[it["id"]] = (f"stack-{slug}-{key_slug}", members)
            tiles_html = []
            emitted = set()
            for it in items:
                sid, members = stack_of.get(it["id"], ("", None))
                if sid and sid not in emitted:
                    tiles_html.append(render_stack_html(sid, members, d_cfg.get("short_title", d_title),
                                                        subsection=sub_title))
                    emitted.add(sid)
                if games is None:
                    tiles_html.append(render_tile_html(it, stack_id=sid))
                else:
                    # Slots use the original cards, so case IDs and source links stay unique.
                    tiles_html.append(f'<template data-game-case="{it["id"]}" data-stack="{sid}"></template>')
            html.append(f'''
          <div class="gallery-subsection-block" id="sub-{slug}" data-domain="{d_id}" data-sub-slug="sub-{slug}" data-sub="{sub_title}">
            <div class="gallery-subsection-header">
              <h4 class="gallery-subsection-title">{sub_title}</h4>
              <span class="gallery-subsection-badge">
                <span class="sub-visible-cnt" id="cnt-sub-{slug}">{len(items)}</span> <span class="sub-noun" data-one="case" data-many="cases">{"case" if len(items) == 1 else "cases"}</span>
              </span>
            </div>
            <div class="gallery-tiles-grid" id="grid-sub-{slug}">
              {"".join(tiles_html)}
            </div>
          </div>
            ''')

        html.append('''
        </section>
        ''')

    return "\n".join(html)

PAPER_TOC_ENTRIES = [
    ("abstract", "Abstract"),
    ("sec:summary", "Executive Summary"),
    ("sec:intro", "1. Introduction"),
    ("sec:related", "2. Related Work"),
    ("sec:technology", "3. Harnesses, Tool Interfaces, and Feedback"),
    ("sec:capabilities", "4. Capabilities"),
    ("sec:evaluation", "5. Evaluation"),
    ("sec:opportunities", "6. Opportunities"),
    ("sec:risks", "7. Risks and Limitations"),
    ("sec:recommendations", "8. Recommendations"),
    ("sec:conclusion", "9. Conclusion"),
    ("sec:intro-methods", "10. Materials and Methods"),
    ("app:eval-protocols", "Appendix A: Evaluation Protocols and Linked Components"),
    ("app:archive-notes", "Appendix B: Notes on the Archive"),
    ("app:cases", "Appendix C: Index of Archived Posts"),
    ("references", "References"),
    ("acknowledgements", "Acknowledgements"),
    ("citation-box", "BibTeX Citation"),
]


def build_paper_toc_html(paper_html):
    """Two-level TOC: the curated top-level labels above, plus every numbered
    subsection (h2) found under each section in the rendered paper."""
    subsections = {}
    current = None
    for m in re.finditer(r'<h([12])\b([^>]*)>(.*?)</h\1>', paper_html, re.S):
        idm = re.search(r'\bid="([^"]+)"', m.group(2))
        if m.group(1) == '1':
            current = idm.group(1) if idm else None
        elif current and idm:
            label = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', m.group(3))).strip()
            subsections.setdefault(current, []).append((idm.group(1), label))

    items = []
    for sec_id, label in PAPER_TOC_ENTRIES:
        subs = subsections.get(sec_id, [])
        sub_html = ''
        if subs:
            sub_html = '<ul class="toc-sub-list">' + ''.join(
                f'<li><a href="#{sid}" class="toc-sub-link">{html_escape(text)}</a></li>' for sid, text in subs
            ) + '</ul>'
        items.append(
            f'<li class="toc-section{" has-subs" if subs else ""}" data-section="{sec_id}">'
            f'<a href="#{sec_id}" class="toc-sec-link">{html_escape(label)}</a>{sub_html}</li>'
        )
    return '<ul class="toc-links">\n' + '\n'.join(items) + '\n</ul>'

def case_id_ranges(gallery_items, domain, prefixes):
    """'M01–M112, X01–X24' for the given domain, computed from the archive so the
    Benchmark overview never lists stale case ranges."""
    parts = []
    for prefix in prefixes:
        nums = sorted(int(m.group(1)) for it in gallery_items if it.get('domain') == domain
                      for m in [re.fullmatch(prefix + r'(\d+)', str(it.get('id', '')))] if m)
        if nums:
            parts.append(f"{prefix}{nums[0]:02d}–{prefix}{nums[-1]:02d}")
    return ", ".join(parts)


def build_full_html():
    readme_text = fetch_awesome_readme()
    if not readme_text:
        cached_path = os.path.join(WEBSITE_DIR, "awesome_readme.md")
        if os.path.exists(cached_path):
            with open(cached_path, 'r', encoding='utf-8') as f:
                readme_text = f.read()

    bib_urls = parse_bib_urls()
    cases = parse_case_index(bib_urls)
    gallery_items = get_gallery_items(cases, readme_text)
    all_tools = parse_llm_tools(readme_text, gallery_items)
    llm_tools = [t for t in all_tools if t["domain"] == "tools"]
    design_tools = [t for t in all_tools if t["domain"] == "design2d"]
    tools_count = len(all_tools)  # both tool sections; the domain pills count each one
    llm_count, design_count = len(llm_tools), len(design_tools)
    n_suites = sum(count_benchmark_rows(readme_text))
    games = game_groups(gallery_items)
    game_count = sum(map(len, games.values()))
    game_demo_count = sum(bool(item["demo_url"]) for group in games.values() for item in group)
    game_ranks = collections.Counter(item["rank_num"] for group in games.values() for item in group)
    game_sections_html = build_case_sections_html([], games=games)
    gallery_sidebar_html = build_gallery_sidebar_html(gallery_items, games, llm_tools, n_suites=n_suites, design_tools=design_tools)
    gallery_sections_html = build_gallery_sections_html(gallery_items, llm_tools, design_tools)
    paper_html = add_intrinsic_image_sizes(convert_paper_html(bib_urls))
    paper_toc_html = build_paper_toc_html(paper_html)
    benchmarks_section_html = build_benchmarks_section_html(readme_text)
    coverage_html = archive_coverage_html(gallery_items)
    examples_html = featured_cases_html(gallery_items)
    
    total_count = len(gallery_items)
    r1_count = len([x for x in gallery_items if x["rank"] == "rank-1"])
    r2_count = len([x for x in gallery_items if x["rank"] == "rank-2"])
    r3_count = len([x for x in gallery_items if x["rank"] == "rank-3"])
    m_count = len([x for x in gallery_items if x["domain"] == "3d"])
    cad_count = len([x for x in gallery_items if x["domain"] == "cad"])
    robot_count = len([x for x in gallery_items if x["domain"] == "robotics"])
    anim_count = len([x for x in gallery_items if x["domain"] == "animation"])
    re_count = len([x for x in gallery_items if x["domain"] == "reverse"])
    audio_count = len([x for x in gallery_items if x["domain"] == "audio"])
    video_count = len([x for x in gallery_items if x["domain"] == "video"])
    model_filter_html, model_dock_html = build_model_filter_html(gallery_items)

    pdf_pages, pdf_size_str = read_pdf_info()
    latest_date_iso = get_latest_update_date()
    latest_date_slash = latest_date_iso.replace("-", "/")
    pdf_meta_label = f"{pdf_pages} pp" if pdf_pages else "PDF"
    pdf_detail_parts = []
    if pdf_pages:
        pdf_detail_parts.append(f"{pdf_pages} pages")
    if pdf_size_str:
        pdf_detail_parts.append(pdf_size_str)
    pdf_detail_parts.append(f"Updated {format_month_year(latest_date_iso)}")
    pdf_detail_str = " · ".join(pdf_detail_parts)

    meta_description = (
        f"A living survey from MIT CSAIL CDFG covering {int(CORPUS['posts']):,} public posts across "
        f"{total_count:,} cases and {n_suites} evaluations of frontier models in "
        f"3D modeling, parametric CAD, robotics, animation, reverse engineering, audio, and video generation."
    )

    scholarly_json_ld = build_scholarly_json_ld(
        page_url=SITE_URL,
        description=meta_description,
        date_modified=latest_date_iso,
        include_pdf=ENABLE_PDF_DOWNLOAD,
    )

    meta_pdf_citation = (
        f'<meta name="citation_online_date" content="{latest_date_slash}">\n'
        f'  <meta name="citation_technical_report_institution" content="MIT CSAIL, Computational Design and Fabrication Group">\n'
        f'  <meta name="citation_abstract_html_url" content="{PAPER_LANDING_URL}">\n'
        f'  <meta name="citation_fulltext_html_url" content="{SITE_URL}">\n'
        f'  <meta name="citation_pdf_url" content="{PDF_URL}">'
    ) if ENABLE_PDF_DOWNLOAD else ''

    nav_pdf_tab = f'''<button class="view-tab-btn" id="tab-view-pdf" aria-controls="view-pdf" data-view="view-pdf" role="tab" aria-selected="false">
          {ICON_PDF}
          <span class="tab-label-text"><span class="tab-label-full">PDF</span><span class="tab-label-short">PDF</span></span>
        </button>''' if ENABLE_PDF_DOWNLOAD else ''

    nav_pdf_download = f'''<a href="{PDF_FILENAME}" target="_blank" rel="noopener noreferrer" class="btn-nav-download" title="Open Survey Paper PDF ({pdf_detail_str})">
          {ICON_DOWNLOAD}
          <span class="nav-btn-text">PDF</span>
        </a>''' if ENABLE_PDF_DOWNLOAD else ''

    hero_pdf_pill = f'''<a href="{PDF_FILENAME}" target="_blank" rel="noopener noreferrer" class="pill-btn" title="Open full paper PDF ({pdf_detail_str})">
            {ICON_DOWNLOAD}
            <span>PDF · {pdf_meta_label}</span>
          </a>''' if ENABLE_PDF_DOWNLOAD else ''

    hero_read_pill_class = "pill-btn primary"

    pdf_section_view = f'''    <!-- ====================================================================
         VIEW 4: PDF READER
         ==================================================================== -->
    <section id="view-pdf" class="view-panel" role="tabpanel" aria-labelledby="tab-view-pdf">
      <div class="pdf-container">
        <h2 class="panel-section-title">Full Paper PDF</h2>
        <div class="pdf-download-bar">
          <div>
            <strong>{PDF_FILENAME}</strong>
            <span style="color: var(--ink-muted); margin-left: 0.5rem;">({pdf_detail_str})</span>
          </div>
          <div style="display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap;">
            <a href="{PAPER_LANDING_FILENAME}" class="pill-btn" style="font-size: 0.85rem; padding: 0.45rem 0.85rem;">
              <span>Summary Page</span>
            </a>
            <a href="{PDF_FILENAME}" target="_blank" rel="noopener noreferrer" class="pill-btn" style="font-size: 0.85rem; padding: 0.45rem 0.85rem;">
              <span>Open in New Tab</span>
            </a>
            <a href="{PDF_FILENAME}" download="{PDF_DOWNLOAD_NAME}" class="btn-pill btn-pill-primary">
              {ICON_DOWNLOAD}
              <span>Download PDF</span>
            </a>
          </div>
        </div>

        <div class="pdf-frame-wrapper">
          <iframe id="paper-pdf-iframe" data-src="{PDF_FILENAME}" title="Survey Paper PDF Viewer" class="pdf-iframe"></iframe>
        </div>
      </div>
    </section>''' if ENABLE_PDF_DOWNLOAD else ''

    footer_pdf_link = f'<a href="{PAPER_LANDING_FILENAME}">Paper Summary</a> · <a href="{PDF_FILENAME}" target="_blank" rel="noopener noreferrer">Paper PDF</a> · ' if ENABLE_PDF_DOWNLOAD else ''

    html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#750014">
  <meta name="referrer" content="same-origin">
  <link rel="icon" href="assets/logos/mit_favicon.svg" type="image/svg+xml">
  <link rel="canonical" href="https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="MIT CSAIL CDFG">
  <meta property="og:title" content="On the Opportunities and Risks of Frontier Models for 3D Modeling, Computational Design and Robotics">
  <meta property="og:description" content="{html_escape(meta_description)}">
  <meta property="og:url" content="https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/">
  <meta name="twitter:card" content="summary">
  <title>On the Opportunities and Risks of Frontier Models for 3D Modeling, Computational Design and Robotics | MIT CSAIL</title>
  
  <!-- Academic Citation Metadata -->
  <meta name="citation_title" content="{PAPER_TITLE}">
  <meta name="citation_author" content="Dou, Zhiyang">
  <meta name="citation_author" content="Meindl, Jamison">
  <meta name="citation_author" content="Watanabe, Akihisa">
  <meta name="citation_author" content="Deng, Anna">
  <meta name="citation_author" content="Huang, Tianyu">
  <meta name="citation_author" content="Sadalski, Igor">
  <meta name="citation_author" content="Liang, Harrison">
  <meta name="citation_author" content="Guo, Minghao">
  <meta name="citation_author" content="Jones, Benjamin Tod">
  <meta name="citation_author" content="Matusik, Wojciech">
  <meta name="citation_publication_date" content="{PAPER_PUB_DATE}">
  {meta_pdf_citation}
  
  <meta name="description" content="{html_escape(meta_description)}">
  <script type="application/ld+json">
{scholarly_json_ld}
  </script>

  <!-- Archive media fallback: an image or video that the archive's Pages site does not serve
       is loaded from the archive repository instead. Registered in the head, before any image loads. -->
  <script>
    (function() {{
      var PAGES = '{ARCHIVE_PAGES}';
      var RAW = '{ARCHIVE_RAW}';
      window.addEventListener('error', function(e) {{
        var el = e.target;
        if (!el || (el.tagName !== 'IMG' && el.tagName !== 'VIDEO')) return;
        var src = el.src || '';
        if (src.indexOf(PAGES) !== 0) return;
        el.onerror = null;
        el.src = RAW + src.slice(PAGES.length);
        if (el.tagName === 'VIDEO' && el.style.display !== 'none') {{
          var p = el.play();
          if (p && p.catch) p.catch(function() {{}});
        }}
      }}, true);
    }})();
  </script>

  <!-- Live Readers & Visitor Counter -->
  <script src="js/reads-counter.js?v=20261001-d1" defer></script>
  
  <!-- SIGGRAPH Font Set (ACM SIGGRAPH / acmart style: Linux Libertine, Linux Biolinum, Inconsolata) -->
  <link rel="preload" href="fonts/LibertinusSerif-Regular.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="fonts/LibertinusSans-Regular.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="fonts/LibertinusSans-Bold.woff2" as="font" type="font/woff2" crossorigin>

  <link rel="stylesheet" href="css/style.css?v=20261219-phone">
  <link rel="stylesheet" href="css/survey.css?v=20261224-video">
  <script src="js/benchmarks.js?v=20261214" defer></script>
  <script src="js/case-notes.js?v=20261215" defer></script>
</head>
<body id="top">

  <!-- Subtle Reading Progress Bar -->
  <div id="reading-progress"></div>

  <!-- Sticky Top Navigation Bar -->
  <header class="top-nav-bar">
    <div class="nav-inner">
      <div class="nav-brand">
        <a href="#view-html" class="brand-link" onclick="switchView('view-html'); return false;" title="MIT CSAIL CDFG · Frontier 3D &amp; Robotics Survey">
          <svg class="mit-brand-logo" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 353.728 187.268" role="img" aria-label="MIT">
            <path fill="#750014" transform="translate(-160 -160)" d="M160,347.268h41.615V160H160Z M222.422,305.653h41.615V160H222.422Z M284.845,347.268H326.46V160H284.845Z M347.268,160h41.615v41.615H347.268Z M347.268,347.267h41.617V222.423H347.268Z M409.691,160h104.037v41.614H409.691Z M409.691,347.268h41.615V222.423H409.691Z"/>
          </svg>
          <img src="assets/logos/csail_logo_cropped.png" alt="CSAIL" class="csail-brand-logo" height="24">
          <span class="brand-divider"></span>
          <div class="brand-text-lockup">
            <span class="brand-lab-badge">CDFG RESEARCH</span>
            <span class="brand-site-title">Frontier 3D &amp; Robotics Survey</span>
          </div>
        </a>
      </div>

      <!-- Main View Tabs (PDF / HTML / Statistics / Gallery) -->
      <nav class="view-switcher" role="tablist" aria-label="Site sections">
        <button class="view-tab-btn active" id="tab-view-html" aria-controls="view-html" data-view="view-html" role="tab" aria-selected="true">
          {ICON_PAPER}
          <span class="tab-label-text"><span class="tab-label-full">Full Paper</span><span class="tab-label-short">Paper</span></span>
        </button>
        <button class="view-tab-btn" id="tab-view-stats" aria-controls="view-stats" data-view="view-stats" role="tab" aria-selected="false">
          {ICON_STATS}
          <span class="tab-label-text"><span class="tab-label-full">Benchmarks</span><span class="tab-label-short">Benchmarks</span></span>
        </button>
        <button class="view-tab-btn" id="tab-view-gallery" aria-controls="view-gallery" data-view="view-gallery" role="tab" aria-selected="false">
          {ICON_GALLERY}
          <span class="tab-label-text"><span class="tab-label-full">Case Archive</span><span class="tab-label-short">Archive</span></span> <span class="badge-count">{len(gallery_items):,}</span>
        </button>
        {nav_pdf_tab}
      </nav>

      <div class="nav-right">
        <div class="nav-reads-badge" id="nav-reads-badge" data-reads-state="loading" title="Loading shared read count">
          <span class="reads-num" id="nav-reads-count">&mdash;</span>
          <span class="reads-label">Reads</span>
        </div>
        <a href="https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics" target="_blank" rel="noopener noreferrer" class="btn-nav-github" title="Awesome AI for 3D Modeling & Robotics (GitHub)">
          <svg height="15" width="15" viewBox="0 0 16 16" fill="currentColor"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"></path></svg>
          <span class="nav-btn-text">GitHub</span>
        </a>
        {nav_pdf_download}
      </div>
    </div>
  </header>

  <!-- Page Main Container -->
  <main class="page-body">

    <!-- ====================================================================
         VIEW 1: HTML FULL PAPER (Unabridged LaTeX Content in HTML5)
         ==================================================================== -->
    <section id="view-html" class="view-panel active" role="tabpanel" aria-labelledby="tab-view-html">
      <div class="html-reader-layout">

      <!-- Paper Header Block (Scoped strictly to Full Paper View) -->
      <header class="academic-header">
        <div class="header-pre-tag">Living survey <span aria-hidden="true">·</span> Updated <time datetime="{latest_date_iso}">{latest_date_iso}</time></div>
        <h1 class="main-paper-title">{PAPER_TITLE}</h1>
        <div class="affiliation-row"><strong>Computational Design and Fabrication Group</strong> · MIT CSAIL</div>
        <p class="survey-intro">Since September 2026, we have tracked how people use frontier models to build, animate and control physical and virtual systems. Explore <strong>{int(CORPUS['posts']):,} public posts</strong> grouped by project, then check the evidence behind each result.</p>
        <div class="action-pills-row">
          <button type="button" class="{hero_read_pill_class}" onclick="readFullPaper()">{ICON_PAPER}<span>Read the paper</span></button>
          <button type="button" class="pill-btn" onclick="switchView('view-gallery')">{ICON_GALLERY}<span>{total_count:,} cases</span></button>
          <button type="button" class="pill-btn" onclick="switchView('view-stats')">{ICON_STATS}<span>{n_suites} evaluations</span></button>
          {hero_pdf_pill}
          <button type="button" class="pill-btn" onclick="copyBibtex()">{ICON_BIBTEX}<span>Copy BibTeX</span></button>
          <button type="button" class="section-menu pill-btn" aria-controls="contents-drawer" aria-expanded="false" onclick="openContentsDrawer()">Contents</button>
        </div>
        <section class="featured-work" aria-label="One case from each of the seven domains">
          <div class="example-strip">{examples_html}</div>
          <div class="research-links">
            <div><a href="{PAPER_LANDING_FILENAME}">Paper summary</a><a href="{SURVEY_GITHUB_URL}" target="_blank" rel="noopener noreferrer">Site repository ↗</a></div>
            <a class="submit-case" href="{ARCHIVE_GITHUB_URL}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener noreferrer">Submit a case or correction on GitHub ↗</a>
          </div>
        </section>
      </header>

        <!-- Sticky Table of Contents (same geometry and style as the Case Archive directory) -->
        <aside class="toc-pane" id="paper-toc-sidebar" aria-label="Table of contents">
          <div class="sidebar-header">
            <div class="sidebar-tag">Full paper</div>
            <div class="sidebar-title">Contents</div>
          </div>
          {paper_toc_html}
        </aside>

        <!-- Main Full Paper Body (Strictly Centered Measure) -->
        <article class="paper-article">
          <div class="latex-content-body">
            {paper_html}
          </div>
        </article>
      </div>
    </section>

    <!-- ====================================================================
         VIEW 2: STATISTICS DASHBOARD
         ==================================================================== -->
    <section id="view-stats" class="view-panel" role="tabpanel" aria-labelledby="tab-view-stats">
      <div class="stats-container">
        {benchmarks_section_html}
        {coverage_html}
      </div>
    </section>

    <!-- ====================================================================
         VIEW 3: VISUAL CASE ARCHIVE ({total_count} Cases)
         ==================================================================== -->
    <section id="view-gallery" class="view-panel" role="tabpanel" aria-labelledby="tab-view-gallery">
      <div class="gallery-page-layout">
        <!-- Sticky Showcase Directory Sidebar (目录侧栏) -->
        {gallery_sidebar_html}

        <div class="gallery-container">
          <div class="survey-section-head">
            <button type="button" class="section-menu" aria-controls="contents-drawer" aria-expanded="false" onclick="openContentsDrawer()">Directory</button>
            <h2 class="panel-section-title">Case archive <span>{total_count:,}</span></h2>
            <p>Find a project, then follow its links to the original post, code or demo. Rank describes the evidence available. <a href="{ARCHIVE_GITHUB_URL}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener noreferrer">Submit a case ↗</a></p>
          </div>
        <!-- Dual Filter & Instant Search Control Card -->
        <div class="gallery-controls-card">
          <!-- Row 1: Evidence Ranking Hierarchy Filter -->
          <div class="filter-row" style="margin-bottom: 0.85rem; padding-bottom: 0.85rem; border-bottom: 1px solid var(--border-subtle);">
            <div class="filter-label">Evidence</div>
            <div class="filter-pills" role="group" aria-label="Filter by evidence rank">
              <button class="filter-pill rank-pill active" aria-pressed="true" data-rank="all" onclick="setRankFilter('all')">
                <span>All ranks (<span data-games-total="{game_count}">{total_count:,}</span>)</span>
              </button>
              <button class="filter-pill rank-pill pill-r1" aria-pressed="false" data-rank="rank-1" onclick="setRankFilter('rank-1')">
                <span class="rank-dot dot-r1"></span>
                <span>Rank 1 · Code (<span data-games-total="{game_ranks[1]}">{r1_count}</span>)</span>
              </button>
              <button class="filter-pill rank-pill pill-r2" aria-pressed="false" data-rank="rank-2" onclick="setRankFilter('rank-2')">
                <span class="rank-dot dot-r2"></span>
                <span>Rank 2 · Interactive (<span data-games-total="{game_ranks[2]}">{r2_count}</span>)</span>
              </button>
              <button class="filter-pill rank-pill pill-r3" aria-pressed="false" data-rank="rank-3" onclick="setRankFilter('rank-3')">
                <span class="rank-dot dot-r3"></span>
                <span>Rank 3 · Media only (<span data-games-total="{game_ranks[3]}">{r3_count}</span>)</span>
              </button>
            </div>
          </div>

          <!-- Row 2: Research Domain Filter -->
          <div class="filter-row">
            <div class="filter-label">Domain</div>
            <div class="filter-pills" role="group" aria-label="Filter by domain">
              <button class="filter-pill domain-pill active" aria-pressed="true" data-domain="all" onclick="setDomainFilter('all')">
                All domains ({total_count:,})
              </button>
              <button class="filter-pill domain-pill" aria-pressed="false" data-domain="3d" onclick="setDomainFilter('3d')">
                3D modeling ({m_count})
              </button>
              <button class="filter-pill domain-pill" aria-pressed="false" data-domain="cad" onclick="setDomainFilter('cad')">
                Design &amp; CAD ({cad_count})
              </button>
              <button class="filter-pill domain-pill" aria-pressed="false" data-domain="robotics" onclick="setDomainFilter('robotics')">
                Robot control ({robot_count})
              </button>
              <button class="filter-pill domain-pill" aria-pressed="false" data-domain="animation" onclick="setDomainFilter('animation')">
                Animation ({anim_count})
              </button>
              <button class="filter-pill domain-pill" aria-pressed="false" data-domain="reverse" onclick="setDomainFilter('reverse')">
                Reverse engineering ({re_count})
              </button>
              <button class="filter-pill domain-pill" aria-pressed="false" data-domain="audio" onclick="setDomainFilter('audio')">
                Audio ({audio_count})
              </button>
              <button class="filter-pill domain-pill" aria-pressed="false" data-domain="video" onclick="setDomainFilter('video')">
                Video generation ({video_count})
              </button>
              <button type="button" class="filter-pill domain-pill" aria-pressed="false" data-domain="games" onclick="setDomainFilter('games')" title="Games across all seven domains">
                Games ({game_count})
              </button>
              <button class="filter-pill domain-pill tools-pill" aria-pressed="false" data-domain="design2d" onclick="setDomainFilter('design2d')" title="Applications, agent connectors and components for 2D image, video and design work; not cases">
                2D Image, Video &amp; Design ({design_count})
              </button>
              <button class="filter-pill domain-pill tools-pill" aria-pressed="false" data-domain="tools" onclick="setDomainFilter('tools')" title="Tools that models use in the archived cases; not cases">
                LLM Tools ({llm_count})
              </button>
            </div>
          </div>
          <div class="games-options" id="games-options" hidden>
            <label><input type="checkbox" id="games-demos" onchange="applyGalleryFilters()"> Has a demo link (<span id="games-demo-count">{game_demo_count}</span>)</label>
            <span>Includes Rank 1 cases with demos.</span>
          </div>
{model_filter_html}
          <!-- Search Input, Sort Selector & Live Counter Row -->
          <div class="gallery-search-wrap">
            <div class="search-input-wrap">
              <input type="search" id="gallery-search" aria-label="Search the case archive" placeholder="Search by ID, author, platform or keyword" oninput="searchGallery()">
            </div>
            <div class="gallery-sort-wrap" style="display: flex; align-items: center; gap: 0.5rem; font-family: var(--font-sans); font-size: 0.85rem;">
              <label for="gallery-sort" style="color: var(--ink-secondary); font-weight: 600;">Sort:</label>
              <select id="gallery-sort" onchange="sortGallery()" style="padding: 0.35rem 0.65rem; border-radius: 4px; border: 1px solid var(--border-subtle); background: var(--bg-surface); color: var(--ink-primary); font-family: var(--font-sans); font-size: 0.85rem; cursor: pointer;">
                <option value="rank">Rank 1 → 2 → 3, newest models first in each rank</option>
                <option value="newest">Newest models first, any rank</option>
                <option value="default">Archive order</option>
                <option value="id">Case ID (A–Z)</option>
              </select>
            </div>
            <div class="filter-status-text" aria-live="polite">
              Showing <strong id="gallery-visible-count">{total_count}</strong> of <span data-games-total="{game_count}">{total_count}</span> cases<span class="tools-count-text"> · <strong id="gallery-visible-tools">{tools_count}</strong> of {tools_count} tools</span>
            </div>
          </div>
        </div>

        <div class="gallery-empty-state" id="gallery-empty-state" hidden>
          <p>No cases match the current filters.</p>
          <button type="button" class="filter-pill" onclick="resetGalleryFilters()">Reset filters</button>
        </div>

        <!-- Archival Sections Grouped by Domain and Subsection -->
        <template id="games-layout">{game_sections_html}</template>
        {gallery_sections_html}
{model_dock_html}
      </div>
    </div>
  </section>

{pdf_section_view}

    <!-- BibTeX Citation Card -->
    <section class="citation-section" id="citation-box">
      <div class="bibtex-box">
        <div class="bibtex-header">
          <span class="bibtex-label">astra_paper_mit_2026.bib</span>
          <button class="btn-copy" onclick="copyBibtex()">Copy BibTeX Citation</button>
        </div>
        <pre class="bibtex-code" id="bibtex-code">@misc{{dou2026frontier3drobotics,
  title={{On the Opportunities and Risks of Frontier Models for {{3D}} Modeling, Computational Design and Robotics}},
  author={{Dou, Zhiyang and Meindl, Jamison and Watanabe, Akihisa and Deng, Anna and Huang, Tianyu and Sadalski, Igor and Liang, Harrison and Guo, Minghao and Jones, Benjamin Tod and Matusik, Wojciech}},
  year={{2026}},
  month={{September}},
  howpublished={{Computational Design and Fabrication Group (CDFG), MIT CSAIL}},
  url={{{SITE_URL}}},
  note={{Living survey, updated {format_month_year(latest_date_iso)}}}
}}</pre>
      </div>
    </section>

    <!-- Minimalist Academic Footer -->
    <footer class="academic-footer">
      <p>
        <strong>Computational Design and Fabrication Group (CDFG)</strong> · MIT CSAIL · Cambridge, MA, USA
      </p>
      <p style="margin-top: 0.4rem;">
        <a href="https://cdfg.csail.mit.edu/" target="_blank" rel="noopener noreferrer">Group Homepage</a> · 
        {footer_pdf_link}<a href="{SURVEY_GITHUB_URL}" target="_blank" rel="noopener noreferrer">Survey GitHub</a> · 
        <a href="{ARCHIVE_GITHUB_URL}" target="_blank" rel="noopener noreferrer">Case Archive GitHub</a> · 
        <a href="#top" onclick="window.scrollTo({{top: 0, behavior: 'smooth'}}); return false;">Back to Top</a>
      </p>
      <div class="footer-stats-strip" id="footer-reads-badge" data-reads-state="loading" title="Loading shared read count">
        <span>Survey Reads: <strong id="footer-reads-count" class="reads-num">&mdash;</strong></span>
        <span style="opacity: 0.35;">·</span>
        <span>MIT CSAIL CDFG Living Survey</span>
      </div>
    </footer>

  </main>

  <!-- Series viewer: lays out every case of one author's stack -->
  <div class="stack-modal" id="stack-modal" role="dialog" aria-modal="true" aria-labelledby="stack-modal-title" aria-hidden="true">
    <div class="stack-modal-panel" id="stack-modal-panel">
      <div class="stack-modal-head">
        <div class="stack-modal-heading">
          <div class="stack-modal-kicker" id="stack-modal-kicker"></div>
          <h3 class="stack-modal-title" id="stack-modal-title"></h3>
          <div class="stack-modal-sub" id="stack-modal-sub"></div>
        </div>
        <button class="stack-modal-close" type="button" aria-label="Close" onclick="closeStackModal()">&times;</button>
      </div>
      <div class="stack-modal-body">
        <div class="stack-modal-grid" id="stack-modal-grid"></div>
      </div>
    </div>
  </div>

  <!-- Fullscreen Lightbox Modal -->
  <div class="modal" id="lightbox-modal" role="dialog" aria-modal="true" aria-label="Case preview" aria-hidden="true">
    <button class="modal-close" type="button" aria-label="Close preview" onclick="closeLightbox()">&times;</button>
    <div class="modal-inner">
      <video id="lightbox-video" class="modal-media" controls autoplay loop playsinline style="display: none;"></video>
      <img src="" alt="" id="lightbox-img" class="modal-media">
      <div id="lightbox-unavailable" class="modal-meta" role="status" hidden>Video unavailable. Open the original source below.</div>
      <div id="lightbox-textonly" class="modal-textonly" hidden>Text commentary only: open the original post to read it.</div>
      <div style="display: flex; align-items: center; justify-content: center; gap: 0.5rem; margin-top: 0.75rem;">
        <span class="tile-badge-id" id="lightbox-id-badge" style="display: none;"></span>
        <span class="tile-badge-rank" id="lightbox-rank-badge" style="display: none;"></span>
      </div>
      <div class="modal-caption" id="lightbox-caption" style="text-align: center; margin-top: 0.5rem;"></div>
      <div class="modal-meta" id="lightbox-meta"></div>
      <div class="modal-questioned" id="lightbox-questioned" role="note" hidden></div>
      <div class="modal-actions" id="lightbox-actions">
        <a id="lightbox-code-link" href="#" target="_blank" rel="noopener noreferrer" class="btn-lightbox-code" style="display:none;" title="View Implementation Code on GitHub">
          <svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"></path></svg>
          <span id="lightbox-code-label">View Implementation Code ↗</span>
        </a>
        <a id="lightbox-code-link2" href="#" target="_blank" rel="noopener noreferrer" class="btn-lightbox-code" style="display:none;" title="View Secondary Code Repository on GitHub">
          <svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"></path></svg>
          <span id="lightbox-code-label2">View Secondary Code ↗</span>
        </a>
        <a id="lightbox-demo-link" href="#" target="_blank" rel="noopener noreferrer" class="btn-lightbox-source btn-interactive" style="display:none;" title="Open Interactive Demo">
          <span>Launch Interactive Demo ↗</span>
        </a>
        <a id="lightbox-source-link" href="#" target="_blank" rel="noopener noreferrer" class="btn-lightbox-source">
          <span>Open Original Post ↗</span>
        </a>
      </div>
      <details class="modal-notes" id="lightbox-notes" hidden>
        <summary>Case notes &amp; sources</summary>
        <p tabindex="0"></p>
      </details>
    </div>
  </div>

  <!-- Tablet / phone contents button and drawer -->
  <button type="button" class="contents-fab" id="contents-fab" aria-controls="contents-drawer" aria-expanded="false" hidden>
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><line x1="8" y1="6" x2="21" y2="6"></line><line x1="8" y1="12" x2="21" y2="12"></line><line x1="8" y1="18" x2="21" y2="18"></line><line x1="3" y1="6" x2="3.01" y2="6"></line><line x1="3" y1="12" x2="3.01" y2="12"></line><line x1="3" y1="18" x2="3.01" y2="18"></line></svg>
    <span class="contents-fab-label">Contents</span>
  </button>
  <div class="contents-drawer" id="contents-drawer" role="dialog" aria-modal="true" aria-labelledby="contents-drawer-title" hidden>
    <div class="contents-drawer-backdrop" data-close-drawer></div>
    <div class="contents-drawer-sheet">
      <div class="contents-drawer-head">
        <div>
          <div class="sidebar-tag" id="contents-drawer-tag"></div>
          <div class="sidebar-title" id="contents-drawer-title">Contents</div>
        </div>
        <button type="button" class="contents-drawer-close" aria-label="Close" data-close-drawer>&times;</button>
      </div>
      <div class="contents-drawer-body" id="contents-drawer-body"></div>
    </div>
  </div>

  <!-- Toast Notification -->
  <div id="toast" role="status" aria-live="polite">BibTeX copied to clipboard!</div>

  <!-- Main View Switcher & Gallery Search Logic -->
  <script>
    // Jump without animation even though the page sets scroll-behavior: smooth.
    // Older Safari rejects behavior:'instant', so fall back to a plain scrollTo.
    function jumpTo(y) {{
      try {{
        window.scrollTo({{ top: y, behavior: 'instant' }});
      }} catch (err) {{
        var root = document.documentElement;
        var prev = root.style.scrollBehavior;
        root.style.scrollBehavior = 'auto';
        window.scrollTo(0, y);
        root.style.scrollBehavior = prev;
      }}
    }}

    var viewScroll = {{}};
    var visiblePanel = document.querySelector('.view-panel.active');
    function currentViewId() {{
      return visiblePanel.id;
    }}

    function switchView(viewId, updateHash, skipScrollTop) {{
      var target = document.getElementById(viewId);
      if (!target || !target.classList.contains('view-panel')) return;
      var prev = currentViewId();
      var nextHash = viewId === 'view-stats' && window.benchmarkHash ? window.benchmarkHash() : '#' + viewId;
      if (viewId === 'view-gallery' && activeDomain === 'games') nextHash = '#domain-games';
      if (updateHash !== false && location.hash !== nextHash) pushHistory(nextHash);
      if (prev !== viewId) viewScroll[prev] = window.pageYOffset;
      if (target !== visiblePanel) {{
        visiblePanel.classList.remove('active');
        target.classList.add('active');
        visiblePanel = target;
      }}
      if (viewId === 'view-pdf') {{
        var pdfFrame = document.getElementById('paper-pdf-iframe');
        if (pdfFrame && !pdfFrame.getAttribute('src') && pdfFrame.dataset.src) {{
          pdfFrame.setAttribute('src', pdfFrame.dataset.src);
        }}
      }}

      document.querySelectorAll('.view-tab-btn').forEach(function(btn) {{
        if (btn.getAttribute('data-view') === viewId) {{
          btn.classList.add('active');
          btn.setAttribute('aria-selected', 'true');
        }} else {{
          btn.classList.remove('active');
          btn.setAttribute('aria-selected', 'false');
        }}
      }});

      if (!skipScrollTop) {{
        // return to where the reader left this view (top when re-selecting the current one);
        // never animate through the other view's content
        jumpTo(prev === viewId ? 0 : (viewScroll[viewId] || 0));
      }}
      if (viewId === 'view-gallery') requestAnimationFrame(updateModelDock);
      closeContentsDrawer();
      setTimeout(updateScrollspy, 60);
    }}

    document.querySelectorAll('.view-tab-btn').forEach(function(btn) {{
      btn.addEventListener('click', function() {{
        var v = this.getAttribute('data-view');
        switchView(v);
      }});
    }});
    (function() {{
      var tablist = document.querySelector('.view-switcher');
      if (!tablist) return;
      tablist.addEventListener('keydown', function(e) {{
        var tabs = Array.from(tablist.querySelectorAll('.view-tab-btn'));
        var i = tabs.indexOf(document.activeElement);
        if (i < 0) return;
        var n = null;
        if (e.key === 'ArrowRight') n = (i + 1) % tabs.length;
        else if (e.key === 'ArrowLeft') n = (i - 1 + tabs.length) % tabs.length;
        else if (e.key === 'Home') n = 0;
        else if (e.key === 'End') n = tabs.length - 1;
        if (n === null) return;
        e.preventDefault();
        tabs[n].focus();
        tabs[n].click();
      }});
    }})();

    var activeDomain = 'all';
    var activeRank = 'all';
    var activeModel = 'all';  // a model name from the cards, 'vendor:<id>', or 'all'

    function setRankFilter(rank) {{
      activeRank = rank;
      syncRankPills();
      applyGalleryFilters();
    }}

    function syncRankPills() {{
      document.querySelectorAll('.filter-pill.rank-pill').forEach(function(p) {{
        var on = p.getAttribute('data-rank') === activeRank;
        p.classList.toggle('active', on);
        p.setAttribute('aria-pressed', on ? 'true' : 'false');
      }});
    }}

    // Keep one card per case. When Games is open, its category grids borrow
    // the original cards so the preview, links and model filters stay intact.
    var gamesLayout = document.getElementById('games-layout');
    var gamesSection = gamesLayout.content.firstElementChild;
    var gameCards;
    function syncGameModels(enabled) {{
      // One case can name several models, but each vendor counts it only once.
      var counts = new Map([['all', gameCards.length]]);
      gameCards.forEach(function(card) {{
        function tally(value) {{ if (value) counts.set(value, (counts.get(value) || 0) + 1); }}
        (card.tile.dataset.models || '').split('|').forEach(tally);
        (card.tile.dataset.vendors || '').split('|').forEach(function(v) {{ if (v) tally('vendor:' + v); }});
      }});
      var list = document.querySelectorAll('.model-pill:not(.model-chosen), #model-dock-select option');
      list.forEach(function(el) {{
        var key = el.dataset.model || el.value;
        var count = counts.get(key) || 0;
        var label = el.querySelector('span:last-child') || el;
        if (!label.dataset.original) label.dataset.original = label.textContent.trim();
        if (el.title && !el.dataset.originalTitle) el.dataset.originalTitle = el.title;
        label.textContent = enabled ? label.dataset.original.replace(/\\([\\d,]+\\)$/, '(' + count + ')') : label.dataset.original;
        if (el.dataset.originalTitle) {{
          el.title = enabled && /^\\d+ cases? names? /.test(el.dataset.originalTitle)
            ? count + (count === 1 ? ' case names ' : ' cases name ') + key : el.dataset.originalTitle;
        }}
        el.hidden = enabled && !count && key !== activeModel;
      }});
      document.querySelectorAll('#model-more-panel .model-group, #model-dock-select optgroup').forEach(function(group) {{
        group.hidden = !group.querySelector('button:not([hidden]), option:not([hidden])');
      }});
      var more = document.querySelector('.model-more-text');
      if (!more.dataset.original) more.dataset.original = more.dataset.open;
      var total = Array.from(counts.keys()).filter(function(k) {{ return k !== 'all' && !k.startsWith('vendor:'); }}).length;
      more.dataset.open = enabled ? 'Show all ' + total + ' models' : more.dataset.original;
      if (document.getElementById('model-more-panel').hidden) more.textContent = more.dataset.open;
      syncModelPills();
    }}


    function showGames(enabled) {{
      if (enabled === gamesSection.isConnected) return;
      if (!gameCards) {{
        var cards = new Map();
        document.querySelectorAll('.gallery-domain-section .gallery-tile:not(.tool-tile)').forEach(function(tile) {{
          cards.set(tile.dataset.id, tile);
        }});
        gameCards = Array.from(gamesSection.querySelectorAll('[data-game-case]'), function(slot) {{
          var tile = cards.get(slot.dataset.gameCase);
          return {{ tile: tile, home: tile.parentNode, stack: tile.dataset.stack, slot: slot }};
        }});
      }}
      if (enabled) gamesLayout.after(gamesSection);
      else gamesLayout.content.appendChild(gamesSection);
      var grids = new Set();
      gameCards.forEach(function(card) {{
        var grid = enabled ? card.slot.parentNode : card.home;
        var stack = enabled ? card.slot.dataset.stack : card.stack;
        if (stack) card.tile.dataset.stack = stack;
        else delete card.tile.dataset.stack;
        card.tile.style.display = card.tile.dataset.match === '0' ? 'none' : '';
        grid.appendChild(card.tile);
        grids.add(grid);
      }});
      sortGallery(grids);
      var nav = document.getElementById('nav-group-games');
      nav.querySelector('.sidebar-domain-head').setAttribute('aria-current', enabled ? 'true' : 'false');
      nav.classList.toggle('selected', enabled);
      document.getElementById('games-options').hidden = !enabled;
      document.querySelectorAll('[data-games-total]').forEach(function(el) {{
        if (!el.dataset.archiveTotal) el.dataset.archiveTotal = el.textContent;
        el.textContent = enabled ? el.dataset.gamesTotal : el.dataset.archiveTotal;
      }});
      document.querySelector('.tools-count-text').hidden = enabled;
      syncGameModels(enabled);
      if (!enabled) document.getElementById('games-demos').checked = false;
    }}

    function leaveGames(e) {{
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      setDomainFilter('all');
      jumpToGalleryOverview(e);
    }}

    function browseGames(e) {{
      if (e && (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) return;
      if (e) e.preventDefault();
      setDomainFilter('games');
      if (location.hash !== '#domain-games') pushHistory('#domain-games');
      var target = gamesSection.style.display === 'none' ? document.querySelector('.gallery-controls-card') : gamesSection;
      scrollToAnchor(target, false);
      updateScrollspy();
    }}

    function setDomainFilter(domain, fromRoute) {{
      var remember = !fromRoute && domain !== activeDomain && (domain === 'games' || activeDomain === 'games');
      if (remember) {{
        pushHistory(domain === 'all' ? '#view-gallery' : '#domain-' + domain);
      }}
      showGames(domain === 'games');
      activeDomain = domain;
      document.querySelectorAll('.filter-pill.domain-pill').forEach(function(p) {{
        var on = p.getAttribute('data-domain') === domain;
        p.classList.toggle('active', on);
        p.setAttribute('aria-pressed', on ? 'true' : 'false');
      }});
      applyGalleryFilters();
      if (remember) saveHistoryState();
    }}

    function syncModelPills() {{
      // a model picked from the full list also shows in the short row, so it stays in view when the list is closed
      var chosen = document.getElementById('model-chosen-pill');
      if (chosen) {{
        var featured = false, src = null;
        document.querySelectorAll('.model-featured .model-pill:not(.model-chosen)').forEach(function(p) {{
          if (p.getAttribute('data-model') === activeModel) featured = true;
        }});
        if (activeModel !== 'all' && !featured) {{
          document.querySelectorAll('#model-more-panel .model-pill').forEach(function(p) {{
            if (p.getAttribute('data-model') === activeModel) src = p;
          }});
        }}
        if (src) {{
          chosen.className = src.className.replace(/\\bis-compact\\b/, '').replace(/\\s+/g, ' ').trim() + ' model-chosen';
          chosen.innerHTML = src.innerHTML;
          chosen.title = src.title;
          chosen.setAttribute('data-model', activeModel);
          chosen.hidden = false;
        }} else {{
          chosen.hidden = true;
          chosen.setAttribute('data-model', '');
        }}
      }}
      document.querySelectorAll('.filter-pill.model-pill').forEach(function(p) {{
        var on = p.getAttribute('data-model') === activeModel;
        p.classList.toggle('active', on);
        p.setAttribute('aria-pressed', on ? 'true' : 'false');
      }});
      var dockSel = document.getElementById('model-dock-select');
      if (dockSel) {{
        dockSel.value = activeModel;
        if (dockSel.value !== activeModel) dockSel.value = 'all';
      }}
    }}

    function setModelFilter(model) {{
      activeModel = model || 'all';
      syncModelPills();
      applyGalleryFilters();
    }}

    function toggleModelMore(open) {{
      var panel = document.getElementById('model-more-panel');
      var tog = document.getElementById('model-more-toggle');
      if (!panel || !tog) return;
      if (typeof open !== 'boolean') open = panel.hidden;
      panel.hidden = !open;
      tog.setAttribute('aria-expanded', open ? 'true' : 'false');
      var label = tog.querySelector('.model-more-text');
      if (label) label.textContent = label.getAttribute(open ? 'data-close' : 'data-open');
    }}

    // The dock at the bottom of the screen: switch model, then show the results from their start
    function dockSetModel(value) {{
      setModelFilter(value);
      var first = null;
      document.querySelectorAll('.gallery-domain-section').forEach(function(s) {{
        if (!first && s.style.display !== 'none') first = s;
      }});
      var target = first || document.querySelector('.gallery-controls-card');
      if (target) scrollToAnchor(target, true);
    }}

    // Match the observer boundary to the area covered by the fixed header.
    // A direct jump back to the gallery can skip the intersection entirely.
    function updateModelDock() {{
      var dock = document.getElementById('model-dock');
      var card = document.querySelector('.gallery-controls-card');
      if (!card || !dock) return;
      var rect = card.getBoundingClientRect();
      var header = document.querySelector('.top-nav-bar');
      var edge = header ? header.getBoundingClientRect().bottom : 0;
      dock.hidden = !rect.height || rect.bottom >= edge;
    }}

    (function() {{
      var card = document.querySelector('.gallery-controls-card');
      if (!card) return;
      var header = document.querySelector('.top-nav-bar');
      var observer;
      function watch() {{
        if (observer) observer.disconnect();
        var height = header ? header.getBoundingClientRect().bottom : 0;
        observer = new IntersectionObserver(updateModelDock, {{
          rootMargin: (-height) + 'px 0px 0px 0px'
        }});
        observer.observe(card);
        updateModelDock();
      }}
      if (!('IntersectionObserver' in window)) {{
        window.addEventListener('scroll', updateModelDock, {{ passive: true }});
        return;
      }}
      if (header && 'ResizeObserver' in window) {{
        new ResizeObserver(watch).observe(header);
      }} else {{
        window.addEventListener('resize', watch);
      }}
      watch();
    }})();

    function tileMatchesModel(t) {{
      if (activeModel === 'all') return true;
      var isVendor = activeModel.indexOf('vendor:') === 0;
      var list = t.getAttribute(isVendor ? 'data-vendors' : 'data-models');
      if (!list) return false;  // tools name no model
      return list.split('|').indexOf(isVendor ? activeModel.slice(7) : activeModel) !== -1;
    }}

    var searchTimer;
    function searchGallery() {{
      clearTimeout(searchTimer);
      searchTimer = setTimeout(applyGalleryFilters, 110);
    }}

    function sortGallery(grids) {{
      var sortBy = document.getElementById('gallery-sort').value;
      (grids || document.querySelectorAll('.gallery-tiles-grid')).forEach(function(grid) {{
        var tiles = Array.from(grid.querySelectorAll('.gallery-tile'));
        var isGameGrid = gamesSection.contains(grid);

        tiles.sort(function(a, b) {{
          if (sortBy === 'rank' || sortBy === 'newest') {{
            // by evidence rank and by the release date of the newest model on the card; ties keep the archive order
            var rankDiff = Number(a.dataset.rankNum || 3) - Number(b.dataset.rankNum || 3);
            var dateDiff = Number(b.dataset.mdate || 0) - Number(a.dataset.mdate || 0);
            var diff = sortBy === 'rank' ? (rankDiff || dateDiff) : (dateDiff || rankDiff);
            if (diff) return diff;
            if (isGameGrid) {{
              var demoDiff = Number(b.hasAttribute('data-has-demo')) - Number(a.hasAttribute('data-has-demo'));
              if (demoDiff) return demoDiff;
            }}
            return parseInt(a.getAttribute('data-order') || '0', 10) - parseInt(b.getAttribute('data-order') || '0', 10);
          }} else if (sortBy === 'id') {{
            var idA = a.getAttribute('data-id') || '';
            var idB = b.getAttribute('data-id') || '';
            return idA.localeCompare(idB, undefined, {{ numeric: true, sensitivity: 'base' }});
          }} else {{
            var oA = parseInt(a.getAttribute('data-order') || '0', 10);
            var oB = parseInt(b.getAttribute('data-order') || '0', 10);
            return oA - oB;
          }}
        }});

        tiles.forEach(function(t) {{
          grid.appendChild(t);
        }});
        // a stack sits where its first case now sits
        grid.querySelectorAll('.gallery-stack').forEach(function(s) {{
          var first = grid.querySelector('.gallery-tile[data-stack="' + s.getAttribute('data-stack-id') + '"]');
          if (first) grid.insertBefore(s, first);
        }});
      }});
      if (!grids) refreshStacks();
    }}

    // Series stacks: one author's cases in one subsection share a stacked card, which
    // stands in for the cases that match the filters whenever two or more of them match.
    var RANK_WORDS = {{1: 'with code (Rank 1)', 2: 'with an interactive demo (Rank 2)', 3: 'with demonstration media only (Rank 3)'}};
    function stackMembers(stack) {{
      var sid = stack.getAttribute('data-stack-id');
      return Array.from(stack.parentNode.querySelectorAll('.gallery-tile[data-stack="' + sid + '"]'));
    }}
    function stackVisibleMembers(stack) {{
      return stackMembers(stack).filter(function(m) {{
        return m.getAttribute('data-match') !== '0';
      }});
    }}
    function tileImg(t) {{
      return t.querySelector('.tile-img-wrap img');
    }}
    function tileTitle(t) {{
      var d = t.querySelector('.tile-desc');
      return d ? d.textContent.replace(/\\s+/g, ' ').trim() : '';
    }}
    function rankCount(members, r) {{
      return members.filter(function(m) {{ return m.getAttribute('data-rank-num') === String(r); }}).length;
    }}
    function paintStack(s, vis) {{
      var sig = vis.map(function(m) {{ return m.getAttribute('data-id'); }}).join(' ');
      if (s.getAttribute('data-painted') === sig) return;
      s.setAttribute('data-painted', sig);
      var n = vis.length;
      var cnt = s.querySelector('.stack-count');
      if (cnt) cnt.textContent = n + ' cases';
      var lbl = s.querySelector('.stack-open-label');
      if (lbl) lbl.textContent = 'View all ' + n;
      var cover = s.querySelector('.stack-cover');
      if (cover) cover.setAttribute('aria-label', 'Open the ' + n + ' cases by ' +
        s.getAttribute('data-author-name') + ' in ' + s.getAttribute('data-sub'));
      var img = s.querySelector('.stack-cover-img');
      var src = tileImg(vis[0]);
      if (cover) cover.classList.toggle('stack-cover-blank', !src);
      if (img && src && img.getAttribute('src') !== src.getAttribute('src')) {{
        img.setAttribute('onerror', src.getAttribute('onerror') || '');
        img.setAttribute('src', src.getAttribute('src'));
        img.alt = vis[0].getAttribute('data-id');
      }}
      var strip = s.querySelector('.stack-strip');
      if (strip) {{
        strip.textContent = '';
        vis.slice(1, 4).forEach(function(m) {{
          var u = tileImg(m);
          if (!u) return;
          var t = document.createElement('img');
          t.className = 'stack-thumb';
          t.alt = '';
          t.loading = 'lazy';
          t.src = u.getAttribute('src');
          strip.appendChild(t);
        }});
        if (n > 4) {{
          var more = document.createElement('span');
          more.className = 'stack-more';
          more.textContent = '+' + (n - 4);
          strip.appendChild(more);
        }}
      }}
      var titles = s.querySelector('.stack-titles');
      if (titles) titles.textContent = vis.slice(0, 3).map(tileTitle).join('; ');
      var mrow = s.querySelector('.tile-models');
      if (mrow) {{
        var seenModel = {{}}, labs = [];
        vis.forEach(function(m) {{
          var r = m.querySelector('.tile-models');
          JSON.parse((r && r.getAttribute('data-labels')) || '[]').forEach(function(l) {{
            if (!seenModel[l[0]]) {{ seenModel[l[0]] = 1; labs.push(l); }}
          }});
        }});
        if (labs.length > 1) labs = labs.filter(function(l) {{ return l[0] !== 'Model not named'; }});
        if (labs.length) renderModelRow(mrow, labs);
      }}
      [1, 2, 3].forEach(function(r) {{
        var dot = s.querySelector('[data-rank-dot="' + r + '"]');
        if (!dot) return;
        var c = rankCount(vis, r);
        dot.textContent = c;
        dot.hidden = !c;
        dot.title = c + (c === 1 ? ' case ' : ' cases ') + RANK_WORDS[r];
      }});
    }}
    function refreshStacks() {{
      document.querySelectorAll('.gallery-domain-section .gallery-stack').forEach(function(s) {{
        var vis = stackVisibleMembers(s);
        if (vis.length >= 2) {{
          vis.forEach(function(m) {{ m.style.display = 'none'; }});
          if (s.nextElementSibling !== vis[0]) s.parentNode.insertBefore(s, vis[0]);
          s.style.display = '';
          paintStack(s, vis);
        }} else {{
          s.style.display = 'none';
          vis.forEach(function(m) {{ m.style.display = 'flex'; }});
        }}
      }});
    }}

    var stackReturnFocus = null;
    function isStackModalOpen() {{
      var sm = document.getElementById('stack-modal');
      return !!(sm && sm.classList.contains('active'));
    }}

    /* Model labels (2026-12-12): each card has one row of model names of the same height.
       The row keeps the first names that fit whole (at most three) and "+N" counts the rest;
       it is fitted when it comes into view, after a resize, and when the stack viewer copies a card. */
    var modelRowObserver = null;
    function fitModelRow(row) {{
      var w = row.clientWidth;
      if (!w || row.getAttribute('data-fit-w') === String(w)) return;
      var chips = Array.prototype.slice.call(row.querySelectorAll('.model-chip:not(.model-chip-more)'));
      var more = row.querySelector('.model-chip-more');
      var restAttr = more ? (more.getAttribute('data-rest') || '') : '';
      var rest = restAttr ? restAttr.split('|') : [];
      row.classList.add('measuring');
      chips.forEach(function(c) {{ c.style.display = ''; }});
      var gap = parseFloat(getComputedStyle(row).columnGap) || 4;
      var widths = chips.map(function(c) {{ return c.offsetWidth; }});
      function moreWidth(k) {{
        if (!more || k <= 0) return 0;
        more.hidden = false;
        more.textContent = '+' + k;
        return more.offsetWidth + gap;
      }}
      var shown = chips.length;
      while (shown > 1) {{
        var used = gap * (shown - 1);
        for (var i = 0; i < shown; i++) used += widths[i];
        if (used + moreWidth(chips.length - shown + rest.length) <= w - 2) break;
        shown--;
      }}
      var left = chips.slice(shown).map(function(c) {{ return c.textContent; }}).concat(rest);
      chips.forEach(function(c, i) {{ c.style.display = i < shown ? '' : 'none'; }});
      if (more) {{
        more.hidden = left.length === 0;
        more.textContent = '+' + left.length;
        if (left.length) more.title = 'Also: ' + left.join(', ');
        else more.removeAttribute('title');
      }}
      row.classList.remove('measuring');
      row.setAttribute('data-fit-w', String(w));
    }}
    function renderModelRow(row, labels) {{
      row.textContent = '';
      labels.slice(0, 3).forEach(function(l) {{
        var c = document.createElement('span');
        c.className = 'model-chip vendor-' + l[1] + (l[2] ? ' is-unverified' : '');
        c.textContent = l[0];
        c.title = l[1] === 'none' ? (l[0] === 'Model not named' ? 'The post names no model' : 'The work is not tied to one model')
          : (l[2] ? l[0] + ': the name the author gives; the vendor had not announced or released a model by that name' : l[0]);
        row.appendChild(c);
      }});
      var rest = labels.slice(3).map(function(l) {{ return l[0]; }});
      var more = document.createElement('span');
      more.className = 'model-chip model-chip-more';
      more.setAttribute('data-rest', rest.join('|'));
      more.textContent = '+' + rest.length;
      if (rest.length) more.title = 'Also: ' + rest.join(', ');
      else more.hidden = true;
      row.appendChild(more);
      row.setAttribute('aria-label', 'Models: ' + labels.map(function(l) {{ return l[0]; }}).join(', '));
      row.setAttribute('data-labels', JSON.stringify(labels));
      row.removeAttribute('data-fit-w');
      if (modelRowObserver) {{
        modelRowObserver.unobserve(row);
        if (labels.length > 1) modelRowObserver.observe(row);
      }} else if (!('IntersectionObserver' in window)) fitModelRow(row);
    }}
    function observeModelRows(root) {{
      // A single chip always fits or truncates in CSS. Only groups need measuring.
      var rows = (root || document).querySelectorAll('.tile-models');
      rows = Array.from(rows).filter(function(row) {{ return row.childElementCount > 2; }});
      if (!('IntersectionObserver' in window)) {{
        Array.prototype.forEach.call(rows, fitModelRow);
        return;
      }}
      if (!modelRowObserver) {{
        modelRowObserver = new IntersectionObserver(function(entries) {{
          entries.forEach(function(e) {{ if (e.isIntersecting) fitModelRow(e.target); }});
        }}, {{ rootMargin: '300px 0px' }});
      }}
      Array.prototype.forEach.call(rows, function(r) {{ modelRowObserver.observe(r); }});
    }}
    var modelRowResizeTimer = null;
    var modelRowWidth = window.innerWidth;
    window.addEventListener('resize', function() {{
      if (window.innerWidth === modelRowWidth) return;
      modelRowWidth = window.innerWidth;
      clearTimeout(modelRowResizeTimer);
      modelRowResizeTimer = setTimeout(function() {{
        if (modelRowObserver) modelRowObserver.disconnect();
        observeModelRows(document);
      }}, 150);
    }});
    if (document.readyState === 'loading') {{
      document.addEventListener('DOMContentLoaded', function() {{ observeModelRows(document); }});
    }} else {{
      observeModelRows(document);
    }}
    if (document.fonts && document.fonts.ready) {{
      // names measured before the web fonts arrived are measured again
      document.fonts.ready.then(function() {{
        Array.prototype.forEach.call(document.querySelectorAll('.tile-models[data-fit-w]'), function(r) {{ r.removeAttribute('data-fit-w'); }});
        if (modelRowObserver) modelRowObserver.disconnect();
        observeModelRows(document);
      }});
    }}

    function openStackModal(stack, focusId) {{
      if (!stack) return;
      var modal = document.getElementById('stack-modal');
      var grid = document.getElementById('stack-modal-grid');
      var members = stackVisibleMembers(stack);
      if (members.length < 2) members = stackMembers(stack);
      grid.textContent = '';
      members.forEach(function(m, i) {{
        var c = m.cloneNode(true);
        c.removeAttribute('data-stack');
        c.classList.remove('tile-flash');
        c.style.display = 'flex';
        c.classList.add('stack-dealt');
        c.style.setProperty('--deal-i', String(Math.min(i, 18)));
        var im = c.querySelector('.tile-img-wrap img');
        if (im) im.setAttribute('loading', 'eager');
        grid.appendChild(c);
      }});
      observeModelRows(grid);
      var n = members.length;
      var name = stack.getAttribute('data-author-name') || '';
      var url = stack.getAttribute('data-author-url') || '';
      var titleEl = document.getElementById('stack-modal-title');
      titleEl.textContent = '';
      if (url) {{
        var a = document.createElement('a');
        a.href = url;
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
        a.title = "Open the author's profile on X";
        a.textContent = name;
        var arrow = document.createElement('span');
        arrow.className = 'stack-modal-title-arrow';
        arrow.textContent = ' · X ↗';
        a.appendChild(arrow);
        titleEl.appendChild(a);
      }} else {{
        titleEl.textContent = name;
      }}
      document.getElementById('stack-modal-kicker').textContent =
        (stack.getAttribute('data-domain-title') || '') + ' · ' + (stack.getAttribute('data-sub') || '');
      var sub = document.getElementById('stack-modal-sub');
      sub.textContent = '';
      var lead = document.createElement('strong');
      lead.textContent = n + ' cases by this author';
      sub.appendChild(lead);
      [1, 2, 3].forEach(function(r) {{
        var c = rankCount(members, r);
        if (!c) return;
        var item = document.createElement('span');
        item.className = 'stack-sub-item';
        var sw = document.createElement('span');
        sw.className = 'stack-rank-swatch rank-' + r;
        item.appendChild(sw);
        item.appendChild(document.createTextNode(c + ' ' + RANK_WORDS[r]));
        sub.appendChild(item);
      }});
      if (!isStackModalOpen()) {{
        var ae = document.activeElement;
        // opened from the paper, the old focus is hidden: return to the stack instead
        stackReturnFocus = (ae && ae !== document.body && ae.offsetParent !== null) ? ae : stack.querySelector('.stack-cover');
        document.documentElement.classList.add('modal-open');
        // phone back gesture should close the viewer, not leave the page
        saveHistoryState();
        try {{
          history.pushState({{ view: currentViewId(), y: Math.round(window.pageYOffset), overlay: 'stack' }}, '', location.href);
        }} catch (err) {{}}
      }}
      modal.classList.add('active');
      modal.setAttribute('aria-hidden', 'false');
      var panel = document.getElementById('stack-modal-panel');
      if (panel) panel.scrollTop = 0;
      var target = focusId ? grid.querySelector('.gallery-tile[data-id="' + String(focusId).toUpperCase() + '"]') : null;
      if (target) {{
        setTimeout(function() {{
          target.scrollIntoView({{ block: 'center' }});
          target.classList.add('tile-flash');
          var op = target.querySelector('.tile-img-wrap');
          if (op) op.focus({{ preventScroll: true }});
        }}, 80);
      }} else {{
        var closeBtn = modal.querySelector('.stack-modal-close');
        if (closeBtn) closeBtn.focus({{ preventScroll: true }});
      }}
    }}

    function closeStackModal() {{
      var modal = document.getElementById('stack-modal');
      if (!modal || !modal.classList.contains('active')) return;
      modal.classList.remove('active');
      modal.setAttribute('aria-hidden', 'true');
      document.getElementById('stack-modal-grid').textContent = '';
      var lb = document.getElementById('lightbox-modal');
      if (!(lb && lb.classList.contains('active'))) document.documentElement.classList.remove('modal-open');
      if (history.state && history.state.overlay === 'stack') history.back();
      if (stackReturnFocus && stackReturnFocus.focus) stackReturnFocus.focus({{ preventScroll: true }});
      stackReturnFocus = null;
    }}

    function applyGalleryFilters() {{
      clearTimeout(searchTimer);
      var q = (document.getElementById('gallery-search').value || '').toLowerCase().trim();
      var terms = q ? q.split(/\\s+/) : [];
      var tiles = document.querySelectorAll('.gallery-domain-section .gallery-tile');
      var visibleCount = 0;
      var toolCount = 0;  // tools are not cases: counted apart
      var subCounts = {{}};
      var domainCounts = {{}};
      var inGames = activeDomain === 'games';
      var demosOnly = inGames && document.getElementById('games-demos').checked;
      var gameCount = 0, demoCount = 0;
      var gameCounts = new Map();

      tiles.forEach(function(t) {{
        var d = inGames && t.hasAttribute('data-game-category') ? 'games' : t.dataset.domain;
        var r = t.getAttribute('data-rank');
        var matchesDomain = activeDomain === 'all' || d === activeDomain;
        var eligible = (activeRank === 'all' || r === activeRank) && tileMatchesModel(t);
        if (eligible && q) {{
          var haystack = t._haystack || (t._haystack =
            [t.dataset.id, t.dataset.author, t.dataset.desc, t.getAttribute('data-search') || ''].join(' ').toLowerCase());
          eligible = terms.every(function(term) {{ return haystack.includes(term); }});
        }}
        var hasDemo = t.hasAttribute('data-has-demo');
        var matches = matchesDomain && eligible && (!demosOnly || hasDemo);
        if (eligible && t.hasAttribute('data-game-category')) {{
          if (hasDemo) demoCount++;
          if (matches) {{
            var category = t.dataset.gameCategory;
            gameCounts.set(category, (gameCounts.get(category) || 0) + 1);
            gameCount++;
          }}
        }}
        // A stack decides which one of its members (if any) needs a card.
        if (matches !== (t.dataset.match !== '0')) {{
          t.dataset.match = matches ? '1' : '0';
          if (!t.hasAttribute('data-stack') || !matches) t.style.display = matches ? '' : 'none';
        }}
        if (matches) {{
          if (r === 'tool') toolCount++; else visibleCount++;
          var parentBlock = t.closest('.gallery-subsection-block');
          if (parentBlock) {{
            var slug = parentBlock.getAttribute('data-sub-slug');
            subCounts[slug] = (subCounts[slug] || 0) + 1;
          }}
          domainCounts[d] = (domainCounts[d] || 0) + 1;
        }}
      }});
      // stacked cases still count above; only their cards are folded into the stack
      refreshStacks();

      // Update subsection blocks & sidebar links
      document.querySelectorAll('.gallery-subsection-block').forEach(function(block) {{
        var slug = block.getAttribute('data-sub-slug');
        var blockDomain = block.getAttribute('data-domain');
        var count = subCounts[slug] || 0;
        var badge = document.getElementById('cnt-' + slug);
        var sideBadge = document.getElementById('badge-' + slug);
        if (blockDomain === 'games') {{
          var jump = document.getElementById('jump-' + slug);
          jump.textContent = count;
          jump.parentNode.hidden = !count;
        }}

        if (activeDomain !== 'all' && blockDomain !== activeDomain) {{
          block.style.display = 'none';
        }} else if (count > 0) {{
          block.style.display = '';
        }} else {{
          block.style.display = 'none';
        }}

        if (badge) {{
          badge.innerText = count;
          var noun = badge.parentElement && badge.parentElement.querySelector('.sub-noun');
          if (noun) noun.innerText = count === 1 ? noun.getAttribute('data-one') : noun.getAttribute('data-many');
        }}
        if (sideBadge && blockDomain !== 'games') {{
          sideBadge.innerText = count;
          var link = sideBadge.closest('.sidebar-sub-link');
          if (link) {{
            if (count === 0) {{
              link.style.opacity = '0.35';
              link.style.pointerEvents = 'none';
            }} else {{
              link.style.opacity = '1';
              link.style.pointerEvents = 'auto';
            }}
          }}
        }}
      }});

      // Update domain sections & sidebar domain groups
      document.querySelectorAll('.gallery-domain-section').forEach(function(sec) {{
        var d = sec.getAttribute('data-domain');
        var dCount = domainCounts[d] || 0;
        var dBadge = document.getElementById('cnt-domain-' + d);
        var sideGroup = document.getElementById('nav-group-' + d);
        var sideDomainBadge = document.getElementById('badge-domain-' + d);

        if (activeDomain !== 'all' && d !== activeDomain) {{
          sec.style.display = 'none';
          if (sideGroup) sideGroup.style.display = 'none';
        }} else if (dCount > 0) {{
          sec.style.display = '';
          if (sideGroup) sideGroup.style.display = '';
        }} else {{
          sec.style.display = 'none';
          if (sideGroup) sideGroup.style.display = 'none';
        }}

        if (dBadge) dBadge.innerText = dCount;
        var countNoun = sec.querySelector('.domain-count-noun');
        if (countNoun) countNoun.textContent = dCount === 1 ? 'case' : 'cases';
        if (sideDomainBadge) sideDomainBadge.innerText = dCount;
      }});

      // In All domains the game cards still live in their original sections.
      var gameNav = document.getElementById('nav-group-games');
      gameNav.style.display = inGames || (activeDomain === 'all' && gameCount) ? '' : 'none';
      gameNav.querySelectorAll('.sub-cnt').forEach(function(badge) {{
        var count = gameCounts.get(badge.dataset.category) || 0;
        badge.textContent = count;
        badge.closest('li').hidden = !count;
      }});
      document.getElementById('badge-domain-games').textContent = gameCount;
      document.getElementById('games-demo-count').textContent = demoCount;
      var countEl = document.getElementById('gallery-visible-count');
      if (countEl) {{
        countEl.innerText = visibleCount;
      }}
      var dockCount = document.getElementById('model-dock-count');
      if (dockCount) {{
        dockCount.innerText = visibleCount;
        var dockNoun = document.getElementById('model-dock-noun');
        if (dockNoun) dockNoun.innerText = visibleCount === 1 ? 'case' : 'cases';
      }}
      var toolsEl = document.getElementById('gallery-visible-tools');
      if (toolsEl) toolsEl.innerText = toolCount;
      var emptyEl = document.getElementById('gallery-empty-state');
      if (emptyEl) emptyEl.hidden = (visibleCount + toolCount) !== 0;
    }}

    function resetGalleryFilters(domain, fromRoute) {{
      document.getElementById('games-demos').checked = false;
      var search = document.getElementById('gallery-search');
      if (search) search.value = '';
      activeRank = 'all';
      syncRankPills();
      activeModel = 'all';
      syncModelPills();
      setDomainFilter(domain || 'all', fromRoute);
    }}

    // Entry points from the paper's archived-case figure panels
    function openArchiveDomain(domain) {{
      pushHistory('#domain-' + domain);
      switchView('view-gallery', false, true);
      resetGalleryFilters(domain, true);
      setTimeout(function() {{
        var sec = document.getElementById('domain-' + domain);
        if (!sec) return;
        highlightSidebarTarget('domain-' + domain);
        settleOnAnchor(sec);
      }}, 30);
    }}

    function openArchiveCase(caseId, domain) {{
      var hash = '#case-' + String(caseId).toLowerCase();
      if (location.hash.toLowerCase() !== hash) pushHistory(hash);
      switchView('view-gallery', false, true);
      resetGalleryFilters(domain, true);
      var tile = document.querySelector('.gallery-domain-section .gallery-tile[data-id="' + CSS.escape(String(caseId).toUpperCase()) + '"]');
      if (!tile) {{
        openArchiveDomain(domain);
        return;
      }}
      // a case folded into a stack: show the stack, then open it at that case
      var stack = null;
      var sid = tile.getAttribute('data-stack');
      if (sid && tile.style.display === 'none') {{
        var s = tile.parentNode.querySelector('.gallery-stack[data-stack-id="' + sid + '"]');
        if (s && s.style.display !== 'none') stack = s;
      }}
      var target = stack || tile;
      setTimeout(function() {{
        var r = target.getBoundingClientRect();
        jumpTo(Math.max(0, Math.round(r.top + window.pageYOffset - (window.innerHeight - r.height) / 2)));
        target.classList.remove('tile-flash');
        void target.offsetWidth;
        target.classList.add('tile-flash');
        if (stack) {{
          openStackModal(stack, caseId);
        }} else {{
          var opener = tile.querySelector('.tile-img-wrap');
          if (opener) opener.focus({{ preventScroll: true }});
        }}
        updateScrollspy();
      }}, 60);
    }}
    var filterGallery = openArchiveDomain; // legacy name kept for old links

    function readFullPaper() {{
      switchView('view-html', true, true);
      var start = document.getElementById('abstract');
      if (start) scrollToAnchor(start, true);
    }}

    function openShowcaseModal(imgUrl, id, title, author, sourceUrl, platform, rankLabel, rankClass, codeUrl, demoUrl, videoUrl, model, tools, subsection, codeUrl2, codeLabel2, animationUrl) {{
      var m = document.getElementById('lightbox-modal');
      var img = document.getElementById('lightbox-img');
      var video = document.getElementById('lightbox-video');
      var cap = document.getElementById('lightbox-caption');
      var meta = document.getElementById('lightbox-meta');
      var badge = document.getElementById('lightbox-rank-badge');
      var idBadge = document.getElementById('lightbox-id-badge');
      var codeLink = document.getElementById('lightbox-code-link');
      var demoLink = document.getElementById('lightbox-demo-link');
      var sourceLink = document.getElementById('lightbox-source-link');

      var textOnly = document.getElementById('lightbox-textonly');
      if (textOnly) textOnly.hidden = !!(videoUrl || imgUrl);
      img.onerror = null;
      img.alt = title ? String(title).replace(/<[^>]+>/g, '') : '';
      var unavailable = document.getElementById('lightbox-unavailable');
      unavailable.hidden = true;
      video.onerror = null;
      if (videoUrl && videoUrl !== '') {{
        video.poster = imgUrl || '';
        video.onerror = function() {{
          if (!video.error || !m.classList.contains('active')) return;
          video.style.display = 'none';
          unavailable.hidden = false;
          if (imgUrl) {{
            img.src = imgUrl;
            img.style.display = 'block';
          }}
        }};
        video.src = videoUrl;
        video.style.display = 'block';
        img.style.display = 'none';
        video.play().catch(function(e) {{
          console.log('Video autoplay deferred:', e);
        }});
      }} else {{
        if (video) {{
          video.pause();
          video.src = '';
          video.style.display = 'none';
        }}
        if (imgUrl) {{
          if (animationUrl && !matchMedia('(prefers-reduced-motion: reduce)').matches) {{
            img.onerror = function() {{
              img.onerror = null;
              img.src = imgUrl;
            }};
            img.src = animationUrl;
          }} else {{
            img.src = imgUrl;
          }}
          img.style.display = 'block';
        }} else {{
          img.removeAttribute('src');
          img.style.display = 'none';
        }}
      }}

      if (badge) {{
        badge.innerText = rankLabel || '';
        badge.className = 'tile-badge-rank ' + (rankClass || '');
        badge.style.display = rankLabel ? 'inline-block' : 'none';
      }}
      if (idBadge) {{
        idBadge.innerText = id || '';
        idBadge.style.display = id ? 'inline-block' : 'none';
      }}

      var authorLine = author || '';
      if (platform) authorLine += (authorLine ? ' · ' : '') + platform;
      if (subsection) authorLine += ' · <span class="modal-caption-subsection">' + subsection + '</span>';

      cap.innerHTML = '<strong style="font-size:1.05rem;">' + title + '</strong>' +
        (authorLine ? '<div class="modal-caption-sub">' + authorLine + '</div>' : '');
      
      var metaStr = '';
      if (model) metaStr += '<span><strong>Model:</strong> ' + model + '</span>';
      if (tools) metaStr += (metaStr ? ' · ' : '') + '<span><strong>Tools:</strong> ' + tools + '</span>';
      if (meta) {{
        meta.innerHTML = metaStr;
        meta.style.display = metaStr ? 'block' : 'none';
      }}
      // a result challenged in public: remind the reader before the links (see questioned_html in the build)
      var qBox = document.getElementById('lightbox-questioned');
      if (qBox) {{
        var qTile = /^[A-Z]\\d+$/.test(id || '') ? document.querySelector('.gallery-domain-section .gallery-tile[data-id="' + id + '"]') : null;
        var qHtml = qTile ? (qTile.getAttribute('data-questioned') || '') : '';
        qBox.innerHTML = qHtml ? '<strong>Please note: this result has been questioned.</strong> ' + qHtml : '';
        qBox.hidden = !qHtml;
      }}

      if (codeLink) {{
        if (codeUrl && codeUrl !== '') {{
          codeLink.href = codeUrl;
          codeLink.style.display = 'inline-flex';
        }} else {{
          codeLink.style.display = 'none';
        }}
      }}

      var codeLink2 = document.getElementById('lightbox-code-link2');
      var codeLabel2El = document.getElementById('lightbox-code-label2');
      if (codeLink2) {{
        if (codeUrl2) {{
          codeLink2.href = codeUrl2;
          if (codeLabel2El) codeLabel2El.textContent = (codeLabel2 || 'Secondary Code') + ' ↗';
          codeLink2.style.display = 'inline-flex';
        }} else {{
          codeLink2.style.display = 'none';
        }}
      }}

      if (demoLink) {{
        if (demoUrl && demoUrl !== '') {{
          demoLink.href = demoUrl;
          demoLink.style.display = 'inline-flex';
        }} else {{
          demoLink.style.display = 'none';
        }}
      }}

      if (sourceLink) {{
        if (sourceUrl && sourceUrl !== '#' && sourceUrl !== '') {{
          sourceLink.href = sourceUrl;
          sourceLink.innerHTML = '<span>Open Original Post on ' + (platform || 'Source') + ' ↗</span>';
          sourceLink.style.display = [codeUrl, codeUrl2, demoUrl].includes(sourceUrl) ? 'none' : 'inline-flex';
        }} else {{
          sourceLink.style.display = 'none';
        }}
      }}

      if (window.setCaseNotes) window.setCaseNotes(id, title);
      m.scrollTop = 0;
      if (!m.classList.contains('active')) {{
        lightboxReturnFocus = document.activeElement;
        document.documentElement.classList.add('modal-open');
        // phone back gesture should close the viewer, not leave the page
        saveHistoryState();
        try {{
          history.pushState({{ view: currentViewId(), y: Math.round(window.pageYOffset), overlay: 'lightbox' }}, '', location.href);
        }} catch (err) {{}}
      }}
      m.classList.add('active');
      m.setAttribute('aria-hidden', 'false');
      var closeBtn = m.querySelector('.modal-close');
      if (closeBtn) closeBtn.focus({{ preventScroll: true }});
    }}
    var lightboxReturnFocus = null;

    function openLightbox(src, caption, url, platform, rankLabel, codeUrl, rankClass) {{
      openShowcaseModal(src, '', caption, '', url, platform, rankLabel, rankClass, codeUrl, '', '', '', '', '', '', '');
    }}

    function closeLightbox() {{
      var m = document.getElementById('lightbox-modal');
      if (!m.classList.contains('active')) return;
      var preview = document.getElementById('lightbox-img');
      preview.onerror = null;
      preview.removeAttribute('src');
      var v = document.getElementById('lightbox-video');
      if (v) {{
        v.onerror = null;
        v.pause();
        v.removeAttribute('src');
        v.load();
        v.style.display = 'none';
      }}
      m.classList.remove('active');
      m.setAttribute('aria-hidden', 'true');
      if (!isStackModalOpen()) document.documentElement.classList.remove('modal-open');
      if (history.state && history.state.overlay === 'lightbox') history.back();
      if (lightboxReturnFocus && lightboxReturnFocus.focus) lightboxReturnFocus.focus({{ preventScroll: true }});
      lightboxReturnFocus = null;
    }}

    document.getElementById('lightbox-modal').addEventListener('click', function(e) {{
      if (e.target === this) closeLightbox();
    }});
    document.getElementById('stack-modal').addEventListener('click', function(e) {{
      if (e.target === this) closeStackModal();
    }});

    document.addEventListener('keydown', function(e) {{
      var m = document.getElementById('lightbox-modal');
      var open = m && m.classList.contains('active');
      if (open && e.key === 'Escape') {{
        closeLightbox();
        return;
      }}
      // the series viewer sits under the case viewer: it takes keys only on its own
      var stackOpen = !open && isStackModalOpen();
      if (stackOpen && e.key === 'Escape') {{
        closeStackModal();
        return;
      }}
      var dialog = open ? m : (stackOpen ? document.getElementById('stack-modal') : null);
      if (dialog && e.key === 'Tab') {{
        // keep keyboard focus inside the dialog
        var f = Array.from(dialog.querySelectorAll('button, a[href], video[controls], summary, #lightbox-notes p, [role="button"][tabindex="0"]')).filter(function(x) {{
          return x.offsetParent !== null;
        }});
        if (!f.length) return;
        var first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) {{ e.preventDefault(); last.focus(); }}
        else if (!e.shiftKey && document.activeElement === last) {{ e.preventDefault(); first.focus(); }}
        return;
      }}
      // Enter / Space on div-based controls (tiles, ranking cards)
      if ((e.key === 'Enter' || e.key === ' ') && e.target.getAttribute &&
          e.target.getAttribute('role') === 'button' && e.target.tagName !== 'BUTTON') {{
        e.preventDefault();
        e.target.click();
      }}
    }});

    // Paper figures open in the same viewer
    document.querySelectorAll('.academic-figure:not(.figure-gallery-figure) img.zoomable').forEach(function(im) {{
      im.setAttribute('tabindex', '0');
      im.setAttribute('role', 'button');
      im.addEventListener('click', function() {{
        openLightbox(im.currentSrc || im.src, im.getAttribute('alt') || '', '', '', '', '', '');
      }});
    }});

    // Precise Anchor Navigation & Scrollspy Management
    var isManualJumping = false;

    function highlightSidebarTarget(targetId) {{
      var targetEl = document.getElementById(targetId);
      var slug = targetId;
      var domain = null;

      if (targetEl) {{
        if (targetEl.classList.contains('gallery-subsection-block')) {{
          slug = targetEl.getAttribute('data-sub-slug');
          domain = targetEl.getAttribute('data-domain');
        }} else if (targetEl.classList.contains('gallery-domain-section')) {{
          domain = targetEl.getAttribute('data-domain');
          var firstSub = targetEl.querySelector('.gallery-subsection-block');
          if (firstSub) slug = firstSub.getAttribute('data-sub-slug');
        }}
      }}

      document.querySelectorAll('.sidebar-sub-link').forEach(function(link) {{
        if (slug && link.getAttribute('data-sub-slug') === slug) {{
          link.classList.add('active');
        }} else {{
          link.classList.remove('active');
        }}
      }});

      document.querySelectorAll('.sidebar-domain-head').forEach(function(head) {{
        if (domain && head.getAttribute('data-domain') === domain) {{
          head.classList.add('active');
        }} else {{
          head.classList.remove('active');
        }}
      }});
    }}

    function handleSidebarJump(e, targetId) {{
      if (e && (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) return;
      if (e && e.preventDefault) e.preventDefault();
      if (targetId.startsWith('sub-games-') && activeDomain !== 'games') {{
        // Open the group directly, keeping one history entry for this jump.
        pushHistory('#' + targetId);
        setDomainFilter('games', true);
      }}
      var el = document.getElementById(targetId);
      if (!el) return;

      if (location.hash !== '#' + targetId) pushHistory('#' + targetId);
      isManualJumping = true;
      highlightSidebarTarget(targetId);

      // A long animated jump can pass hundreds of offscreen cards. Re-align
      // at the destination after the newly visible grid rows have their size.
      if (drawerQuery.matches) settleOnAnchor(el);
      else scrollToAnchor(el, true);

      setTimeout(function() {{
        isManualJumping = false;
        highlightSidebarTarget(targetId);
      }}, 750);
    }}

    function jumpToGalleryOverview(e) {{
      if (e && e.preventDefault) e.preventDefault();
      var container = document.querySelector('.gallery-container');
      var nav = document.querySelector('.top-nav-bar');
      var navHeight = nav ? nav.offsetHeight : 54;
      var targetY = container ? Math.round(container.getBoundingClientRect().top + window.pageYOffset - navHeight - 12) : 0;
      if (targetY < 0) targetY = 0;

      isManualJumping = true;
      document.querySelectorAll('.sidebar-sub-link, .sidebar-domain-head').forEach(function(el) {{
        el.classList.remove('active');
      }});
      var ov = document.querySelector('.sidebar-overview-link');
      if (ov) ov.classList.add('active');

      if (drawerQuery.matches) jumpTo(targetY);
      else window.scrollTo({{ top: targetY, behavior: scrollBehavior(true) }});

      var galleryHash = activeDomain === 'games' ? '#domain-games' : '#view-gallery';
      if (location.hash !== galleryHash) pushHistory(galleryHash);

      setTimeout(function() {{
        isManualJumping = false;
        updateScrollspy();
      }}, 750);
    }}

    // Dual Scrollspy for Showcase Directory Sidebar and Paper TOC Sidebar
    var scrollspyTicking = false;

    // Scroll a sidebar (not the window) so its active entry stays in view
    function keepSidebarLinkVisible(link) {{
      if (!link) return;
      var pane = link.closest('.toc-pane, .gallery-toc-sidebar');
      if (!pane || pane.scrollHeight <= pane.clientHeight + 1) return;
      var pr = pane.getBoundingClientRect();
      var lr = link.getBoundingClientRect();
      if (lr.top < pr.top + 8) {{
        pane.scrollTop -= (pr.top + 8 - lr.top);
      }} else if (lr.bottom > pr.bottom - 8) {{
        pane.scrollTop += (lr.bottom - pr.bottom + 8);
      }}
    }}

    var readingProgress = document.getElementById('reading-progress');
    function updateScrollspy(mode) {{
      scrollspyTicking = false;
      var distance = document.documentElement.scrollHeight - window.innerHeight;
      var progress = distance > 0 ? Math.min(1, Math.max(0, window.scrollY / distance)) : 0;
      readingProgress.style.transform = 'scaleX(' + progress + ')';
      updateContentsFab();
      // On small screens the directory is hidden. Compute its active entry
      // once when opening the drawer, instead of walking all sections per frame.
      if (mode !== 'drawer' && (isManualJumping || drawerQuery.matches)) return;

      var nav = document.querySelector('.top-nav-bar');
      var navHeight = nav ? nav.offsetHeight : 54;
      var refY = navHeight + 50; // Reference reading focus line

      // 1. Showcase Directory Sidebar in Gallery View
      var galleryView = document.getElementById('view-gallery');
      if (galleryView && galleryView.classList.contains('active')) {{
        var allVisibleSubs = Array.from(document.querySelectorAll('.gallery-subsection-block')).filter(function(b) {{
          return b.style.display !== 'none';
        }});

        if (allVisibleSubs.length === 0) return;

        var activeSub = null;
        var activeDomain = null;

        // Check if scrolled near the very bottom of page
        var atBottom = (window.innerHeight + window.pageYOffset >= document.documentElement.scrollHeight - 60);

        if (atBottom) {{
          activeSub = allVisibleSubs[allVisibleSubs.length - 1];
          activeDomain = activeSub.getAttribute('data-domain');
        }} else {{
          // Find the active domain section first
          var domainSections = Array.from(document.querySelectorAll('.gallery-domain-section')).filter(function(ds) {{
            return ds.style.display !== 'none';
          }});

          var curDomainSec = null;
          for (var d = 0; d < domainSections.length; d++) {{
            var ds = domainSections[d];
            var dr = ds.getBoundingClientRect();
            // A domain section is active if its bottom is below refY and its top is <= refY + 40
            if (dr.top <= refY + 40 && dr.bottom > refY) {{
              curDomainSec = ds;
              break;
            }}
          }}

          if (curDomainSec) {{
            activeDomain = curDomainSec.getAttribute('data-domain');
            var subsInDomain = Array.from(curDomainSec.querySelectorAll('.gallery-subsection-block')).filter(function(b) {{
              return b.style.display !== 'none';
            }});

            if (subsInDomain.length > 0) {{
              // Default to the first subsection in this domain when viewing domain header
              activeSub = subsInDomain[0];

              // Check if any subsequent subsection header has scrolled past refY
              for (var s = 0; s < subsInDomain.length; s++) {{
                var sb = subsInDomain[s];
                var sr = sb.getBoundingClientRect();
                if (sr.top <= refY + 10) {{
                  activeSub = sb;
                }} else {{
                  break;
                }}
              }}
            }}
          }} else {{
            // Check if above all domain sections (at overview / ranking criteria)
            var firstSec = domainSections[0];
            if (firstSec && firstSec.getBoundingClientRect().top > refY) {{
              document.querySelectorAll('.sidebar-sub-link, .sidebar-domain-head').forEach(function(el) {{
                el.classList.remove('active');
              }});
              var overviewLink = document.querySelector('.sidebar-overview-link');
              if (overviewLink) overviewLink.classList.add('active');
              return;
            }}
          }}
        }}

        if (activeSub) {{
          var slug = activeSub.getAttribute('data-sub-slug');
          var dId = activeDomain || activeSub.getAttribute('data-domain');

          document.querySelectorAll('.sidebar-sub-link').forEach(function(link) {{
            if (link.getAttribute('data-sub-slug') === slug) {{
              link.classList.add('active');
              keepSidebarLinkVisible(link);
            }} else {{
              link.classList.remove('active');
            }}
          }});

          document.querySelectorAll('.sidebar-domain-head').forEach(function(head) {{
            if (head.getAttribute('data-domain') === dId) {{
              head.classList.add('active');
            }} else {{
              head.classList.remove('active');
            }}
          }});

          var ov = document.querySelector('.sidebar-overview-link');
          if (ov) ov.classList.remove('active');
        }}
      }}

      // 2. Paper Reader TOC Sidebar in Full Paper View (sections + subsections)
      var htmlView = document.getElementById('view-html');
      if (htmlView && htmlView.classList.contains('active')) {{
        var line = navHeight + 80;
        var atEnd = (window.innerHeight + window.pageYOffset >= document.documentElement.scrollHeight - 4);
        var secLinks = Array.from(document.querySelectorAll('.toc-pane .toc-sec-link'));
        var activeSec = null;
        secLinks.forEach(function(a) {{
          var t = document.getElementById((a.getAttribute('href') || '').slice(1));
          if (!t) return;
          var top = t.getBoundingClientRect().top;
          // at the very end of the page, short trailing sections never reach the line
          if (top <= line || (atEnd && top < window.innerHeight)) activeSec = a;
        }});
        var activeSubLink = null;
        if (activeSec) {{
          activeSec.parentElement.querySelectorAll('.toc-sub-link').forEach(function(a) {{
            var t = document.getElementById((a.getAttribute('href') || '').slice(1));
            if (t && t.getBoundingClientRect().top <= line) activeSubLink = a;
          }});
        }}
        document.querySelectorAll('.toc-pane .toc-section').forEach(function(li) {{
          li.classList.toggle('expanded', !!activeSec && li === activeSec.parentElement);
        }});
        secLinks.forEach(function(a) {{ a.classList.toggle('active', a === activeSec); }});
        document.querySelectorAll('.toc-pane .toc-sub-link').forEach(function(a) {{
          a.classList.toggle('active', a === activeSubLink);
        }});
        document.querySelectorAll('.toc-pane a').forEach(function(a) {{
          if (a === (activeSubLink || activeSec)) a.setAttribute('aria-current', 'location');
          else a.removeAttribute('aria-current');
        }});
        keepSidebarLinkVisible(activeSubLink || activeSec);
      }}
    }}

    // Hash routing: #view-*, #benchmarks, archive anchors (#domain-*, #sub-*) and any
    // element inside a view panel (paper sections, figures, references ...)
    var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    function scrollBehavior(smooth) {{
      return smooth && !reduceMotion.matches ? 'smooth' : 'auto';
    }}

    function scrollToAnchor(el, smooth) {{
      var nav = document.querySelector('.top-nav-bar');
      var navHeight = nav ? nav.offsetHeight : 54;
      // reference entries sit a little lower so the highlighted item has context above it
      var offset = el.classList.contains('csl-entry') ? Math.max(navHeight + 12, Math.round(window.innerHeight * 0.3)) : navHeight + 12;
      var y = Math.max(0, Math.round(el.getBoundingClientRect().top + window.pageYOffset - offset));
      if (smooth && !reduceMotion.matches) window.scrollTo({{ top: y, behavior: 'smooth' }});
      else jumpTo(y);
    }}

    // Reference highlighting: the entry a citation points to stays highlighted (with a short
    // pulse on arrival) until another citation is followed, plus a link back to the citation.
    var highlightedRefs = [];
    function clearReferenceHighlight() {{
      highlightedRefs.forEach(function(el) {{
        el.classList.remove('ref-highlight', 'ref-pulse');
        var back = el.querySelector('.ref-backlink');
        if (back) back.parentNode.removeChild(back);
      }});
      highlightedRefs = [];
    }}

    function highlightReferences(ids, sourceLink) {{
      clearReferenceHighlight();
      ids.forEach(function(id) {{
        var el = document.getElementById(id);
        if (el && el.classList.contains('csl-entry')) highlightedRefs.push(el);
      }});
      highlightedRefs.forEach(function(el, i) {{
        el.classList.add('ref-highlight');
        void el.offsetWidth;
        el.classList.add('ref-pulse');
        if (sourceLink && i === 0) {{
          var back = document.createElement('button');
          back.type = 'button';
          back.className = 'ref-backlink';
          back.textContent = '\u21A9 Back to text';
          back.setAttribute('aria-label', 'Back to the citation in the text');
          back.addEventListener('click', function(ev) {{
            ev.preventDefault();
            ev.stopPropagation();
            returnToCitation(sourceLink);
          }});
          el.appendChild(back);
        }}
      }});
    }}

    function returnToCitation(link) {{
      var r = link.getBoundingClientRect();
      jumpTo(Math.max(0, Math.round(r.top + window.pageYOffset - window.innerHeight / 3)));
      link.classList.remove('cite-return-flash');
      void link.offsetWidth;
      link.classList.add('cite-return-flash');
      link.focus({{ preventScroll: true }});
    }}

    // Content above a deep-link target can still shift while the page finishes loading;
    // re-align a few times unless the reader has started scrolling on their own.
    var userInteractedSinceRoute = false;
    ['wheel', 'touchstart', 'keydown', 'mousedown'].forEach(function(evt) {{
      window.addEventListener(evt, function() {{ userInteractedSinceRoute = true; }}, {{ passive: true }});
    }});
    var anchorSequence = 0;
    function settleOnAnchor(el) {{
      var sequence = ++anchorSequence;
      var view = visiblePanel;
      var targetHash = location.hash;
      userInteractedSinceRoute = false;
      [0, 250, 800, 1600].forEach(function(delay) {{
        setTimeout(function() {{
          if (!userInteractedSinceRoute && sequence === anchorSequence && view === visiblePanel &&
              targetHash === location.hash && el.isConnected) scrollToAnchor(el, false);
        }}, delay);
      }});
    }}

    function routeToHash(hash, fromLoad) {{
      var id = (hash || '').replace(/^#/, '');
      try {{ id = decodeURIComponent(id); }} catch (err) {{}}
      if (!id || id === 'top') return;

      if (id === 'benchmarks' || id === 'benchmark' || id.startsWith('benchmarks?')) {{
        if (window.applyBenchmarkLocation) window.applyBenchmarkLocation(hash);
        switchView('view-stats', false, true);
        setTimeout(function() {{
          var bench = document.getElementById('benchmarks-section') || document.getElementById('view-stats');
          if (bench) scrollToAnchor(bench, !fromLoad);
        }}, 60);
        return;
      }}

      if (id === 'domain-games' || (id.startsWith('sub-games-') && gamesSection.querySelector('#' + CSS.escape(id)))) {{
        resetGalleryFilters('games', true);
      }} else if (activeDomain === 'games' && (id === 'view-gallery' || id.startsWith('domain-') || id.startsWith('sub-'))) {{
        resetGalleryFilters('all', true);
      }}

      if (/^case-[a-z][0-9]+$/i.test(id)) {{
        var tile = document.querySelector('.gallery-tile[data-id="' + id.slice(5).toUpperCase() + '"]');
        if (tile) {{
          openArchiveCase(id.slice(5).toUpperCase(), tile.dataset.domain || 'all');
          return;
        }}
      }}
      var el = document.getElementById(id);
      if (!el) return;

      if (el.classList.contains('view-panel')) {{
        if (id === 'view-stats' && window.applyBenchmarkLocation) window.applyBenchmarkLocation(hash);
        switchView(id, false, true);
        if (fromLoad) {{
          // the browser's own fragment scroll runs after this; keep the view at its top
          userInteractedSinceRoute = false;
          [0, 120, 400].forEach(function(delay) {{
            setTimeout(function() {{
              if (!userInteractedSinceRoute) jumpTo(0);
            }}, delay);
          }});
        }}
        return;
      }}

      if (id.indexOf('sub-') === 0 || id.indexOf('domain-') === 0) {{
        switchView('view-gallery', false, true);
        // A deep link can point outside the currently filtered set of cases.
        if (!el.getClientRects().length && el.dataset.domain) {{
          resetGalleryFilters(el.dataset.domain, true);
        }}
        if (fromLoad) {{
          highlightSidebarTarget(id);
          settleOnAnchor(el);
        }} else {{
          setTimeout(function() {{ handleSidebarJump(null, id); }}, 60);
        }}
        return;
      }}

      var panel = el.closest('.view-panel');
      var needsSwitch = panel && !panel.classList.contains('active');
      if (needsSwitch) switchView(panel.id, false, true);
      if (el.classList.contains('csl-entry')) highlightReferences([id], null);
      if (fromLoad) {{
        settleOnAnchor(el);
      }} else if (needsSwitch) {{
        setTimeout(function() {{ scrollToAnchor(el, false); }}, 60);
      }}
    }}

    // In-page links (TOC, cross-references, citations): a long smooth scroll through a
    // 100k px paper is slow and lets lazy content shift the target, so jump directly
    // when the target is far away, animate only short hops, then re-align.
    document.addEventListener('click', function(e) {{
      if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      var a = e.target.closest ? e.target.closest('a[href^="#"]') : null;
      if (!a || a.hasAttribute('onclick')) return;
      var id = a.getAttribute('href').slice(1);
      try {{ id = decodeURIComponent(id); }} catch (err) {{}}
      if (!id || id === 'top') return;
      var el = document.getElementById(id);
      if (!el || el.classList.contains('view-panel')) return;
      var panel = el.closest('.view-panel');
      e.preventDefault();
      if (location.hash !== '#' + id) pushHistory('#' + id);
      if (panel && !panel.classList.contains('active')) {{
        // link into another view (e.g. the brand logo or an archive note pointing at the paper)
        switchView(panel.id, false, true);
        if (el.classList.contains('csl-entry')) highlightReferences([id], null);
        settleOnAnchor(el);
        return;
      }}
      var far = Math.abs(el.getBoundingClientRect().top) > window.innerHeight * 1.5;
      scrollToAnchor(el, !far);
      if (far) settleOnAnchor(el);
      if (el.classList.contains('csl-entry')) {{
        highlightReferences((a.getAttribute('data-refs') || id).split(/\\s+/), a);
      }}
    }});

    // Browser history: every view switch and in-page jump is an entry, and each entry
    // remembers its view and scroll offset so Back/Forward return to the same spot.
    if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
    function saveHistoryState() {{
      try {{
        var overlay = history.state && history.state.overlay;
        var st = {{ view: currentViewId(), y: Math.round(window.pageYOffset) }};
        if (st.view === 'view-gallery') {{
          st.gallery = {{ domain: activeDomain, rank: activeRank, model: activeModel,
                         search: document.getElementById('gallery-search').value,
                         demos: document.getElementById('games-demos').checked }};
        }}
        if (overlay) st.overlay = overlay;
        history.replaceState(st, '', location.href);
      }} catch (err) {{}}
    }}
    function pushHistory(hash) {{
      saveHistoryState();
      try {{ history.pushState({{ view: null, y: null }}, '', hash); }} catch (err) {{}}
    }}
    var historySaveTimer = null;
    window.addEventListener('scroll', function() {{
      clearTimeout(historySaveTimer);
      historySaveTimer = setTimeout(saveHistoryState, 400);
    }}, {{ passive: true }});

    var lastPopstateAt = 0;
    window.addEventListener('popstate', function(e) {{
      lastPopstateAt = Date.now();
      closeLightbox();
      var st = e.state;
      // back from a case opened inside the series viewer returns to the viewer
      if (!(st && st.overlay === 'stack')) closeStackModal();
      else if (!isStackModalOpen()) {{
        // an entry left by a viewer that is already closed (Back, then Forward) must not hold the next Back
        try {{ history.replaceState({{ view: st.view, y: st.y }}, '', location.href); }} catch (err) {{}}
        st = history.state;
      }}
      closeContentsDrawer();
      if (st && st.view) {{
        if (st.view === 'view-stats' && window.applyBenchmarkLocation) window.applyBenchmarkLocation(location.hash);
        if (st.view !== currentViewId()) switchView(st.view, false, true);
        if (st.gallery) {{
          var g = st.gallery;
          document.getElementById('gallery-search').value = g.search;
          document.getElementById('games-demos').checked = g.demos;
          activeModel = g.model;
          syncModelPills();
          activeRank = g.rank;
          syncRankPills();
          setDomainFilter(g.domain, true);
        }}
        jumpTo(st.y || 0);
        var hid = location.hash.slice(1);
        var hel = hid && document.getElementById(hid);
        if (hel && hel.classList.contains('csl-entry')) highlightReferences([hid], null);
      }} else if (location.hash && location.hash !== '#top') {{
        routeToHash(location.hash, true);
      }} else {{
        switchView('view-html', false, true);
        jumpTo(0);
      }}
      setTimeout(updateScrollspy, 60);
    }});

    window.addEventListener('DOMContentLoaded', function() {{
      routeToHash(window.location.hash, true);
      saveHistoryState();
      setTimeout(updateScrollspy, 100);
    }});

    window.addEventListener('hashchange', function() {{
      // fragment navigations also fire popstate, which already routed them
      if (Date.now() - lastPopstateAt < 300) return;
      routeToHash(window.location.hash, false);
    }});

    function openBenchmarks(e) {{
      if (e) e.preventDefault();
      pushHistory('#benchmarks');
      if (window.applyBenchmarkLocation) window.applyBenchmarkLocation('#benchmarks');
      switchView('view-stats', false, true);
      var bench = document.getElementById('benchmarks-section');
      if (bench) settleOnAnchor(bench);
    }}

    // Tablet / phone: once the in-flow table of contents (paper) or directory (archive) has
    // scrolled away, a floating button reopens it as a drawer.
    var drawerQuery = window.matchMedia('(max-width: 1200px)');
    function activeSidebar() {{
      var v = currentViewId();
      if (v === 'view-html') return document.getElementById('paper-toc-sidebar');
      if (v === 'view-gallery') return document.getElementById('gallery-toc-sidebar');
      return null;
    }}
    var contentsFab = document.getElementById('contents-fab');
    var paperMenu = document.querySelector('#view-html .section-menu');
    var archiveMenu = document.querySelector('#view-gallery .section-menu');
    function updateContentsFab() {{
      if (!contentsFab) return;
      var menu = visiblePanel.id === 'view-html' ? paperMenu :
        visiblePanel.id === 'view-gallery' ? archiveMenu : null;
      var show = drawerQuery.matches && menu && menu.getBoundingClientRect().bottom < 0;
      if (contentsFab.hidden !== !show) contentsFab.hidden = !show;
      if (show) {{
        var text = menu === paperMenu ? 'Contents' : 'Directory';
        var label = contentsFab.querySelector('.contents-fab-label');
        if (label.textContent !== text) label.textContent = text;
      }}
    }}
    var drawerOpener = null;
    function openContentsDrawer() {{
      var side = activeSidebar();
      var drawer = document.getElementById('contents-drawer');
      if (!side || !drawer) return;
      updateScrollspy('drawer');
      var body = document.getElementById('contents-drawer-body');
      body.innerHTML = '';
      Array.from(side.children).forEach(function(child) {{
        if (child.classList.contains('sidebar-header')) return;
        var c = child.cloneNode(true);
        c.removeAttribute('id');
        c.querySelectorAll('[id]').forEach(function(x) {{ x.removeAttribute('id'); }});
        body.appendChild(c);
      }});
      var tag = side.querySelector('.sidebar-tag');
      var title = side.querySelector('.sidebar-title');
      document.getElementById('contents-drawer-tag').textContent = tag ? tag.textContent : '';
      document.getElementById('contents-drawer-title').textContent = title ? title.textContent : 'Contents';
      drawerOpener = document.activeElement;
      if (drawerOpener && drawerOpener.matches('.section-menu')) drawerOpener.setAttribute('aria-expanded', 'true');
      drawer.hidden = false;
      document.documentElement.classList.add('modal-open');
      document.getElementById('contents-fab').setAttribute('aria-expanded', 'true');
      var act = body.querySelector('.toc-sub-link.active, .toc-sec-link.active, .sidebar-sub-link.active');
      if (act) body.scrollTop = Math.max(0, act.offsetTop - body.clientHeight / 3);
      var closeBtn = drawer.querySelector('.contents-drawer-close');
      if (closeBtn) closeBtn.focus({{ preventScroll: true }});
    }}
    function closeContentsDrawer(restoreFocus) {{
      var drawer = document.getElementById('contents-drawer');
      if (!drawer || drawer.hidden) return;
      drawer.hidden = true;
      if (drawerOpener) {{
        if (drawerOpener.matches('.section-menu')) drawerOpener.setAttribute('aria-expanded', 'false');
        if (restoreFocus && drawerOpener.isConnected) drawerOpener.focus({{ preventScroll: true }});
        drawerOpener = null;
      }}
      if (!document.getElementById('lightbox-modal').classList.contains('active')) {{
        document.documentElement.classList.remove('modal-open');
      }}
      var fab = document.getElementById('contents-fab');
      if (fab) fab.setAttribute('aria-expanded', 'false');
    }}
    (function() {{
      var fab = document.getElementById('contents-fab');
      var drawer = document.getElementById('contents-drawer');
      if (!fab || !drawer) return;
      document.documentElement.classList.add('has-section-drawers');
      fab.addEventListener('click', openContentsDrawer);
      // capture phase: close before the link's own handler scrolls the page
      drawer.addEventListener('click', function(e) {{
        if (e.target.closest('[data-close-drawer]')) closeContentsDrawer(true);
        else if (e.target.closest('a')) closeContentsDrawer();
      }}, true);
      document.addEventListener('keydown', function(e) {{
        if (drawer.hidden) return;
        if (e.key === 'Escape') closeContentsDrawer(true);
        if (e.key === 'Tab') {{
          var links = Array.from(drawer.querySelectorAll('a[href], button')).filter(function(node) {{ return node.offsetWidth; }});
          var first = links[0], last = links[links.length - 1];
          if (e.shiftKey && document.activeElement === first) {{ e.preventDefault(); last.focus(); }}
          else if (!e.shiftKey && document.activeElement === last) {{ e.preventDefault(); first.focus(); }}
        }}
      }});
      window.addEventListener('resize', updateContentsFab);
      if (drawerQuery.addEventListener) drawerQuery.addEventListener('change', function() {{
        closeContentsDrawer();
        updateContentsFab();
      }});
    }})();

    function showToast(msg) {{
      var toast = document.getElementById('toast');
      if (!toast) return;
      toast.textContent = msg;
      toast.classList.add('show');
      clearTimeout(showToast._t);
      showToast._t = setTimeout(function() {{ toast.classList.remove('show'); }}, 2500);
    }}

    function copyBibtex() {{
      var code = document.getElementById('bibtex-code').innerText;
      function legacyCopy() {{
        var ta = document.createElement('textarea');
        ta.value = code;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.top = '-1000px';
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try {{ ok = document.execCommand('copy'); }} catch (err) {{}}
        document.body.removeChild(ta);
        showToast(ok ? 'BibTeX copied to clipboard!' : 'Copy failed. Please select the BibTeX text manually.');
      }}
      if (navigator.clipboard && window.isSecureContext) {{
        navigator.clipboard.writeText(code).then(function() {{
          showToast('BibTeX copied to clipboard!');
        }}, legacyCopy);
      }} else {{
        legacyCopy();
      }}
    }}

    // Reading progress bar and scrollspy throttle
    window.addEventListener('scroll', function() {{
      if (!scrollspyTicking) {{
        window.requestAnimationFrame(updateScrollspy);
        scrollspyTicking = true;
      }}
    }}, {{ passive: true }});
  </script>
</body>
</html>
"""

    out_file = os.path.join(WEBSITE_DIR, "index.html")
    with open(out_file, "w", encoding="utf-8") as f:
        # Indentation on empty lines from repeated templates adds up across the archive.
        f.write(re.sub(r"(?m)^[ \t]+$", "", html_template))
    print("index.html successfully written!")
    write_paper_landing_page(
        total_count=total_count,
        n_suites=n_suites,
        r1_count=r1_count,
        r2_count=r2_count,
        r3_count=r3_count,
        domain_counts=(m_count, cad_count, robot_count, anim_count, re_count, audio_count, video_count),
        pdf_pages=pdf_pages,
        pdf_size_str=pdf_size_str,
        latest_date_iso=latest_date_iso,
        meta_description=meta_description,
    )
    write_sitemap(latest_date_iso)
    write_robots()


def read_pdf_info():
    """Return (page_count, human_size_str) for paper.pdf in WEBSITE_DIR."""
    pdf_path = os.path.join(WEBSITE_DIR, PDF_FILENAME)
    if not os.path.exists(pdf_path):
        return None, ""
    size_bytes = os.path.getsize(pdf_path)
    size_str = f"{size_bytes / 1_000_000:.1f} MB"
    pages = None
    try:
        out = subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True, timeout=15).stdout
        m = re.search(r"^Pages:\s*(\d+)", out, re.M)
        if m:
            pages = int(m.group(1))
    except Exception:
        pass
    return pages, size_str


def get_latest_update_date():
    """Newest YYYY-MM-DD date from the paper repo, archive repo, or paper.pdf."""
    dates = []
    for repo in (WORKSPACE, os.path.dirname(archive_readme_path())):
        try:
            d = subprocess.run(["git", "-C", repo, "log", "-1", "--format=%cs"],
                               capture_output=True, text=True, timeout=30).stdout.strip()
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
                dates.append(d)
        except Exception:
            pass
    pdf_path = os.path.join(WEBSITE_DIR, PDF_FILENAME)
    if os.path.exists(pdf_path):
        dates.append(time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(pdf_path))))
    return max(dates) if dates else "2026-12-11"


def format_month_year(iso_date):
    months = [
        "", "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ]
    m = re.fullmatch(r"(\d{4})-(\d{2})-\d{2}", iso_date or "")
    if not m:
        return "December 2026"
    return f"{months[int(m.group(2))]} {m.group(1)}"


def read_abstract_html():
    """Read sec/0_abstract.tex and convert it into clean HTML for paper.html."""
    path = os.path.join(WORKSPACE, "sec", "0_abstract.tex")
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        text = f.read().strip()
    text = text.replace(r"\numposts{}", CORPUS["posts"]).replace(r"\numposts", CORPUS["posts"])
    text = text.replace(r"\numgroups{}", CORPUS["groups"]).replace(r"\numgroups", CORPUS["groups"])
    text = text.replace(r"\astra{}", "GPT-6 Astra").replace(r"\astra", "GPT-6 Astra")
    text = html_escape(text)
    text = re.sub(r"\\textit\{([^}]*)\}", r"<em>\1</em>", text)
    text = re.sub(r"\\emph\{([^}]*)\}", r"<em>\1</em>", text)
    return text


def build_scholarly_json_ld(page_url, description, date_modified, include_pdf=True):
    data = {
        "@context": "https://schema.org",
        "@type": "ScholarlyArticle",
        "headline": PAPER_TITLE,
        "name": PAPER_TITLE,
        "description": description,
        "url": page_url,
        "mainEntityOfPage": page_url,
        "datePublished": PAPER_PUB_DATE_ISO,
        "dateModified": date_modified,
        "inLanguage": "en",
        "author": [{"@type": "Person", "name": display} for _, display in PAPER_AUTHORS],
        "publisher": {
            "@type": "Organization",
            "name": "Computational Design and Fabrication Group (CDFG), MIT CSAIL",
            "url": "https://cdfg.csail.mit.edu/",
        },
        "sameAs": [SURVEY_GITHUB_URL, ARCHIVE_GITHUB_URL],
    }
    if include_pdf:
        data["encoding"] = {
            "@type": "MediaObject",
            "contentUrl": PDF_URL,
            "encodingFormat": "application/pdf",
            "name": PDF_DOWNLOAD_NAME,
        }
    return json.dumps(data, indent=2, ensure_ascii=False)


def write_paper_landing_page(total_count, n_suites, r1_count, r2_count, r3_count,
                             domain_counts, pdf_pages, pdf_size_str, latest_date_iso,
                             meta_description):
    """Lightweight (< 20 KB) static abstract landing page in the same directory as paper.pdf
    so Google Search (2 MB HTML limit) and Google Scholar (5 MB file limit, same-directory
    citation_pdf_url rule) always parse the complete citation metadata and abstract."""
    if not ENABLE_PDF_DOWNLOAD:
        return
    m_count, cad_count, robot_count, anim_count, re_count, audio_count, video_count = domain_counts
    abstract_html = read_abstract_html()
    latest_slash = latest_date_iso.replace("-", "/")
    month_year = format_month_year(latest_date_iso)
    author_meta_tags = "\n".join(
        f'  <meta name="citation_author" content="{html_escape(scholar_name)}">'
        for scholar_name, _ in PAPER_AUTHORS
    )
    authors_display = ", ".join(display for _, display in PAPER_AUTHORS)
    json_ld = build_scholarly_json_ld(
        page_url=PAPER_LANDING_URL,
        description=meta_description,
        date_modified=latest_date_iso,
        include_pdf=True,
    )
    pdf_info_bits = []
    if pdf_pages:
        pdf_info_bits.append(f"{pdf_pages} pages")
    if pdf_size_str:
        pdf_info_bits.append(pdf_size_str)
    pdf_info_text = ", ".join(pdf_info_bits)

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#750014">
  <link rel="icon" href="assets/logos/mit_favicon.svg" type="image/svg+xml">
  <link rel="canonical" href="{PAPER_LANDING_URL}">
  <title>{PAPER_TITLE} (PDF) | MIT CSAIL CDFG</title>
  <meta name="description" content="{html_escape(meta_description)}">

  <meta property="og:type" content="article">
  <meta property="og:site_name" content="MIT CSAIL CDFG">
  <meta property="og:title" content="{PAPER_TITLE}">
  <meta property="og:description" content="{html_escape(meta_description)}">
  <meta property="og:url" content="{PAPER_LANDING_URL}">
  <meta name="twitter:card" content="summary">

  <!-- Google Scholar / Highwire Press Citation Metadata -->
  <meta name="citation_title" content="{PAPER_TITLE}">
{author_meta_tags}
  <meta name="citation_publication_date" content="{PAPER_PUB_DATE}">
  <meta name="citation_online_date" content="{latest_slash}">
  <meta name="citation_technical_report_institution" content="MIT CSAIL, Computational Design and Fabrication Group">
  <meta name="citation_abstract_html_url" content="{PAPER_LANDING_URL}">
  <meta name="citation_fulltext_html_url" content="{SITE_URL}">
  <meta name="citation_pdf_url" content="{PDF_URL}">

  <script type="application/ld+json">
{json_ld}
  </script>

  <style>
    :root {{
      --mit-red: #750014;
      --mit-red-dark: #58000f;
      --ink: #212326;
      --ink-muted: #596068;
      --bg: #ffffff;
      --box: #f4f6f9;
      --border: #dfe3e8;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: "Libertinus Serif", Georgia, "Times New Roman", serif;
      line-height: 1.65;
    }}
    .wrap {{
      max-width: 820px;
      margin: 0 auto;
      padding: 2.2rem 1.25rem 3.5rem;
    }}
    .topbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 0.75rem;
      padding-bottom: 1rem;
      margin-bottom: 1.5rem;
      border-bottom: 1px solid var(--border);
      font-family: "Libertinus Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-size: 0.88rem;
    }}
    .topbar a {{
      color: var(--mit-red);
      text-decoration: none;
      font-weight: 600;
    }}
    .topbar a:hover {{ text-decoration: underline; }}
    section a {{ color: var(--mit-red); text-underline-offset: .15em; }}
    .paper-card {{
      background: var(--box);
      border-left: 4px solid var(--mit-red);
      border-radius: 8px;
      padding: 1.6rem 1.75rem;
    }}
    h1 {{
      margin: 0 0 0.75rem;
      color: var(--mit-red);
      font-family: "Libertinus Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-size: 1.85rem;
      line-height: 1.25;
    }}
    .authors {{
      margin: 0 0 0.35rem;
      font-family: "Libertinus Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-weight: 600;
      font-size: 1rem;
    }}
    .affil, .meta-line {{
      margin: 0 0 0.4rem;
      color: var(--ink-muted);
      font-size: 0.94rem;
    }}
    .actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.65rem;
      margin: 1.25rem 0 0.25rem;
      font-family: "Libertinus Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    .btn {{
      display: inline-block;
      padding: 0.52rem 1.05rem;
      border-radius: 999px;
      border: 1.5px solid var(--border);
      background: #fff;
      color: var(--ink);
      text-decoration: none;
      font-size: 0.9rem;
      font-weight: 600;
    }}
    .btn:hover {{ border-color: var(--mit-red); color: var(--mit-red); }}
    .btn-primary {{
      background: var(--mit-red);
      border-color: var(--mit-red);
      color: #fff;
    }}
    .btn-primary:hover {{ background: var(--mit-red-dark); border-color: var(--mit-red-dark); color: #fff; }}
    h2 {{
      margin: 1.85rem 0 0.6rem;
      font-family: "Libertinus Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-size: 1.2rem;
      color: var(--ink);
    }}
    p {{ margin: 0 0 0.9rem; }}
    .links-list {{
      padding-left: 1.2rem;
      margin: 0.4rem 0 0;
    }}
    .links-list li {{ margin-bottom: 0.35rem; }}
    .links-list a {{ color: var(--mit-red); }}
    pre {{
      background: var(--box);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 1rem;
      overflow-x: auto;
      font-family: "Inconsolata", ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 0.85rem;
      line-height: 1.45;
    }}
    footer {{
      margin-top: 2.25rem;
      padding-top: 1rem;
      border-top: 1px solid var(--border);
      color: var(--ink-muted);
      font-size: 0.88rem;
    }}
    footer a {{ color: var(--mit-red); }}
    h1 {{ text-wrap: balance; line-height: 1.18; }}
    @media(max-width: 540px) {{
      .wrap {{ padding: 1.1rem .95rem 2rem; }}
      .topbar {{ margin-bottom: 1rem; padding-bottom: .8rem; gap: .45rem; }}
      .paper-card {{ padding: 1rem; }}
      h1 {{ font-size: clamp(1.35rem,5.8vw,1.64rem); }}
      .authors {{ font-size: .95rem; line-height: 1.46; }}
      .btn {{ padding: .55rem .76rem; font-size: .86rem; }}
    }}
  </style>
</head>
<body>
  <main class="wrap">
    <nav class="topbar" aria-label="Primary links">
      <span><strong>MIT CSAIL CDFG</strong> · Living survey</span>
      <span>
        <a href="index.html#view-html">Paper</a> ·
        <a href="index.html#view-stats">Benchmarks</a> ·
        <a href="index.html#view-gallery">Cases</a>
      </span>
    </nav>

    <article class="paper-card">
      <h1>{PAPER_TITLE}</h1>
      <p class="authors">{html_escape(authors_display)}</p>
      <p class="affil">Computational Design and Fabrication Group (CDFG), MIT CSAIL</p>
      <p class="meta-line">First published in September 2026 · Updated <time datetime="{latest_date_iso}">{latest_date_iso}</time></p>

      <div class="actions">
        <a class="btn btn-primary" href="{PDF_FILENAME}">Open PDF · {html_escape(pdf_info_text)}</a>
        <a class="btn" href="index.html#abstract">Read online</a>
        <a class="btn" href="{PDF_FILENAME}" download="{PDF_DOWNLOAD_NAME}">Download PDF</a>
      </div>
    </article>

    <section aria-labelledby="abstract-heading">
      <h2 id="abstract-heading">Abstract</h2>
      <p>{abstract_html}</p>
    </section>

    <section aria-labelledby="coverage-heading">
      <h2 id="coverage-heading">Explore the evidence</h2>
      <p>We group {int(CORPUS['posts']):,} public posts into <a href="index.html#view-gallery">{total_count:,} cases</a>. The archive covers 3D modeling ({m_count}), industrial design and CAD ({cad_count}), robot control ({robot_count}), animation ({anim_count}), reverse engineering ({re_count}), audio ({audio_count}) and video generation ({video_count}).</p>
      <p>Readers can inspect code for {r1_count} cases, try {r2_count} interactive demos and view recordings or images for the other {r3_count}. The <a href="index.html#view-stats">{n_suites} evaluations</a> include benchmarks, live leaderboards and smaller studies.</p>
      <ul class="links-list">
        <li><a href="index.html#benchmarks?model=gpt-6.3">Browse evaluations with GPT-6.3 results</a></li>
        <li><a href="{ARCHIVE_GITHUB_URL}/blob/main/CONTRIBUTING.md">Submit a case or correction</a> · <a href="{SURVEY_GITHUB_URL}">Site repository</a></li>
      </ul>
    </section>

    <section aria-labelledby="bibtex-heading">
      <h2 id="bibtex-heading">BibTeX</h2>
      <pre>@misc{{dou2026frontier3drobotics,
  title={{On the Opportunities and Risks of Frontier Models for {{3D}} Modeling, Computational Design and Robotics}},
  author={{Dou, Zhiyang and Meindl, Jamison and Watanabe, Akihisa and Deng, Anna and Huang, Tianyu and Sadalski, Igor and Liang, Harrison and Guo, Minghao and Jones, Benjamin Tod and Matusik, Wojciech}},
  year={{2026}},
  month={{September}},
  howpublished={{Computational Design and Fabrication Group (CDFG), MIT CSAIL}},
  url={{{SITE_URL}}},
  note={{Living survey, updated {html_escape(month_year)}}}
}}</pre>
    </section>

    <footer>
      Computational Design and Fabrication Group (CDFG), MIT CSAIL ·
      <a href="https://cdfg.csail.mit.edu/">Group Homepage</a> ·
      <a href="./">Project Page</a> ·
      <a href="{PDF_FILENAME}">Paper PDF</a> ·
      <a href="{SURVEY_GITHUB_URL}">GitHub</a>
    </footer>
  </main>
</body>
</html>
"""
    out_path = os.path.join(WEBSITE_DIR, PAPER_LANDING_FILENAME)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page_html)
    print(f"{PAPER_LANDING_FILENAME} written ({len(page_html.encode('utf-8')):,} bytes)")


def write_sitemap(latest_date_iso=None):
    """sitemap.xml for search engines covering the portal, paper landing page, and PDF."""
    date_str = latest_date_iso or get_latest_update_date()
    lastmod = f"\n    <lastmod>{date_str}</lastmod>" if date_str else ""
    urls = [SITE_URL]
    if ENABLE_PDF_DOWNLOAD:
        urls.extend([PAPER_LANDING_URL, PDF_URL])
    entries = "".join(f"  <url>\n    <loc>{u}</loc>{lastmod}\n  </url>\n" for u in urls)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}"
        '</urlset>\n'
    )
    with open(os.path.join(WEBSITE_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(xml)
    print(f"sitemap.xml written ({len(urls)} URLs, lastmod {date_str})")


def write_robots():
    content = (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"Sitemap: {SITE_URL}sitemap.xml\n"
    )
    with open(os.path.join(WEBSITE_DIR, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(content)
    print("robots.txt written")

if __name__ == "__main__":
    build_full_html()
