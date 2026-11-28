"""Shared normalisation helpers."""
import re, unicodedata
from pylatexenc.latex2text import LatexNodes2Text

_l2t = LatexNodes2Text(math_mode='verbatim', strict_latex_spaces=False)


def detex(s):
    s = s or ''
    try:
        s = _l2t.latex_to_text(s)
    except Exception:
        s = re.sub(r'\\[a-zA-Z]+|[{}\\]', '', s)
    return s


def fold(s):
    """ASCII-fold (Forstnerič → Forstneric, ø → o, ß → ss, ł → l)."""
    s = s.replace('ß', 'ss').replace('ø', 'o').replace('Ø', 'O').replace('ł', 'l').replace('Ł', 'L') \
         .replace('æ', 'ae').replace('Æ', 'AE').replace('đ', 'd').replace('ı', 'i')
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()


_MARKUP = {'bf', 'rm', 'it', 'mathcal', 'mathbb', 'mathbf', 'mathrm', 'mathfrak', 'mathscr', 'bold', 'bbb',
           'scr', 'cal', 'frak', 'sp', 'sb', 'overline', 'bar', 'textquotedblleft', 'textquotedblright',
           'textquoteright', 'textquoteleft', 'mbox', 'hbox', 'text', 'left', 'right', 'operatorname'}


def norm_title(t):
    """Markup-blind: '$bf C^n$', '{${\\bf C}\\sp n$}' and 'C^n' all normalise alike; ∂̄ == \\overline\\partial."""
    t = (t or '').replace('{\\o}verline', '\\overline').replace('\\o verline', '\\overline')
    t = re.sub(r'\$[^$]*\$', lambda m: re.sub(r'(?<![a-z])s[pb](?=[\s{n]|infty)', ' ', m.group()), t)
    t = t.replace('∂', ' partial ').replace('□', ' square ').replace('Ω', ' Omega ')
    t = re.sub(r'\\([A-Za-z]+)', r' \1 ', t)              # \bf -> ' bf ' (also when Papers lost the backslash)
    t = fold(detex(t)).lower()
    words = [w for w in re.split(r'[^a-z0-9]+', t) if w and w not in _MARKUP]
    return ''.join(words)


def split_authors(a):
    a = re.sub(r'\s+', ' ', a or '').strip()
    if not a:
        return []
    return [x.strip() for x in re.split(r'\s+and\s+', a) if x.strip()]


def lastname(name):
    """'Lamel, Bernhard' → 'Lamel'; 'Bernhard Lamel' → 'Lamel'; 'de Monvel, L. Boutet' → 'de Monvel'.
    Strips braces/LaTeX and folds to ASCII."""
    n = detex(name).strip()
    if ',' in n:
        last = n.split(',')[0]
    else:
        parts = n.split()
        last = parts[-1] if parts else n
        if last.lower().rstrip('.') in ('jr', 'sr', 'ii', 'iii') and len(parts) > 1:
            last = parts[-2]
    return fold(last).strip()


def lastname_key(name):
    """Last name as used in keys: von-parts dropped, CamelCase of remaining words, alnum only."""
    l = lastname(name)
    words = [w for w in re.split(r'[\s\-\']+', l) if w]
    while len(words) > 1 and words[0][:1].islower():  # de, von, van der
        words = words[1:]
    out = ''
    for w in (re.sub(r'[^A-Za-z]', '', w) for w in words):
        if not w: continue
        if len(w) == 1 and w.islower() and out:   # 'Forstneri c' (accent lost in Papers3 export)
            out += w; continue
        if w.isupper() and len(w) > 2: w = w.capitalize()   # FORSTNERIC
        out += w[:1].upper() + w[1:]
    return out


def year_of(r):
    m = re.search(r'(1[5-9]\d\d|20\d\d)', r['fields'].get('year', '') or r['fields'].get('date', ''))
    return int(m.group(1)) if m else None
