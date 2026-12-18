"""Convert reports/Paper_final.docx into an Overleaf-ready LaTeX project (paper_latex/main.tex + figures).
The docx is generated from the analysis outputs, so the LaTeX version has exactly the same text, numbers, tables and figures.
Compile with XelaTeX or LuaLaTeX (the magic comment in main.tex selects XeLaTeX on Overleaf)."""
import re, os, shutil
from docx import Document
from docx.oxml.ns import qn

SRC = "reports/Paper_final.docx"; OUT = "paper_latex"
os.makedirs(OUT + "/figures", exist_ok=True)
doc = Document(SRC)

# ------------------------------------------------------------------ text conversion
SYMS = {"–": "--", "—": "---", "±": r"$\pm$", "×": r"$\times$", "·": r"$\cdot$", "²": r"$^{2}$", "≥": r"$\geq$", "≤": r"$\leq$",
        "π": r"$\pi$", "λ": r"$\lambda$", "γ": r"$\gamma$", "ℓ": r"$\ell$", "ŷ": r"$\hat{y}$", "Σ": r"$\sum$", "‖": r"$\Vert$", "−": r"$-$",
        "→": r"$\rightarrow$", "√": r"$\surd$", "¹": r"$^{1}$"}
MATH = [  # (regex, replacement function) applied before escaping; produce tokens
    (r"[A-Za-z]_\{[^{}]*\}", lambda m: "$" + m.group(0).replace("−", "-") + "$"),
    (r"(?<![A-Za-z0-9])[A-Za-zΣλπ]_[A-Za-z0-9]{1,3}(?![A-Za-z0-9_])", lambda m: "$" + m.group(0).replace("Σ", r"\sum").replace("λ", r"\lambda").replace("π", r"\pi").replace("_", "_{\\mathrm{", 1).rstrip() + "}}$" if len(m.group(0)) > 3 and m.group(0)[2:].isalpha() and len(m.group(0)[2:]) > 1 else "$" + m.group(0).replace("Σ", r"\sum").replace("λ", r"\lambda").replace("π", r"\pi") + "$"),
]


def tex(s):
    toks = []

    def keep(latex):
        toks.append(latex); return f"\x00{len(toks) - 1}\x00"
    s = re.sub(r"https?://[^\s)]+[^\s).,;]", lambda m: keep(r"\url{" + m.group(0) + "}"), s)
    s = s.replace("D = sup_x |F_1(x) − F_2(x)|", keep(r"$D=\sup_x\,|F_1(x)-F_2(x)|$"))
    s = s.replace("‖w‖²", keep(r"$\Vert \mathbf{w}\Vert^{2}$")).replace("‖", keep(r"$\Vert$"))
    for rx, fn in MATH:
        s = re.sub(rx, lambda m: keep(fn(m)), s)
    s = re.sub(r"√(\w)", lambda m: keep(r"$\sqrt{" + m.group(1) + "}$"), s)
    s = re.sub(r"T²", lambda m: keep(r"$T^{2}$"), s)
    s = re.sub(r"\"([^\"]*)\"", lambda m: "``" + m.group(1) + "''", s)
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")):
        s = s.replace(a, b)
    for a, b in SYMS.items():
        s = s.replace(a, b)
    s = re.sub(r"\x00(\d+)\x00", lambda m: toks[int(m.group(1))], s)
    return s


def runs_tex(p):
    out = []
    for r in p.runs:
        t = tex(r.text)
        if not t: continue
        if r.bold: t = r"\textbf{" + t + "}"
        if r.italic: t = r"\textit{" + t + "}"
        out.append(t)
    return "".join(out)


EQ = {"L(w,b)": r"\begin{equation*}L(\mathbf{w},b) = -\sum_i c_{y_i}\left[\,y_i\log p_i + (1-y_i)\log(1-p_i)\,\right] + \frac{1}{2C}\lVert\mathbf{w}\rVert^2,\end{equation*}",
      "Obj =": r"\begin{equation*}\mathrm{Obj} = \sum_i \ell(y_i,\hat y_i) + \sum_t\left[\gamma T_t + \tfrac{\lambda}{2}\sum_j w_{tj}^2\right],\end{equation*}"}

# ------------------------------------------------------------------ walk the body
rel = doc.part.rels
imgs = []


def para_image(p):
    bl = p._p.findall(".//" + qn("a:blip"))
    if not bl: return None
    part = rel[bl[0].get(qn("r:embed"))].target_part
    ext = p._p.find(".//" + qn("wp:extent")); w = int(ext.get("cx")) / 914400
    return part.blob, w


from docx.text.paragraph import Paragraph
from docx.table import Table
body = [Paragraph(e, doc) if e.tag == qn("w:p") else Table(e, doc) for e in doc.element.body.iterchildren() if e.tag in (qn("w:p"), qn("w:tbl"))]

L = []; i = 0; title = ""; authors = []; in_refs = False; in_decl = False; section = ""; fignum = 0; bullets = False; pending_caption = None
abstract_done = False


def close_bullets():
    global bullets
    if bullets: L.append(r"\end{itemize}"); bullets = False


def table_tex(t, caption):
    n = len(t.columns); rows = [[tex(c.text) for c in r.cells] for r in t.rows]
    w = []
    for ci in range(n):
        lens = [len(r.cells[ci].text) for r in t.rows]
        w.append(min(max((sum(lens) / len(lens) + max(lens)) / 2, 5), 70) ** 0.75)
    tot = sum(w); avail = 0.985  # fraction of \textwidth for columns
    size = r"\scriptsize" if n >= 8 else (r"\footnotesize" if n >= 5 else r"\small")
    spec = "".join(r">{\raggedright\arraybackslash}p{%.3f\textwidth}" % (avail * x / tot - 0.012) for x in w)
    out = [r"\begin{table}[tbp]", r"\centering", size, r"\caption{" + caption + "}", r"\begin{tabular}{" + spec + "}", r"\toprule"]
    out.append(" & ".join(r"\textbf{" + c + "}" for c in rows[0]) + r" \\ \midrule")
    for r in rows[1:]: out.append(" & ".join(r) + r" \\")
    out += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(out)


while i < len(body):
    b = body[i]; i += 1
    if isinstance(b, Table):
        close_bullets()
        cap = pending_caption or ""; pending_caption = None
        L.append(table_tex(b, cap)); continue
    p = b; st = p.style.name; txt = p.text.strip()
    if not txt and para_image(p) is None: continue
    im = para_image(p)
    if im:
        close_bullets(); fignum += 1
        fn = f"figures/fig{fignum}.png"; open(f"{OUT}/{fn}", "wb").write(im[0])
        cap = body[i].text.strip(); i += 1
        cap = re.sub(r"^Figure \d+\.\s*", "", cap)
        wid = min(im[1] / 6.3, 1.0)
        L.append("\\begin{figure}[tbp]\n\\centering\n\\includegraphics[width=%.2f\\textwidth]{%s}\n\\caption{%s}\n\\end{figure}" % (wid, fn, tex(cap))); continue
    if st == "Title":
        title = tex(txt)
        while body[i].alignment == 1 and not isinstance(body[i], Table) and body[i].style.name != "Heading 1":
            authors.append(body[i]); i += 1
        continue
    if st.startswith("Heading"):
        close_bullets(); lvl = int(st[-1]); h = txt
        if h in ("Abstract", "Declarations", "References"):
            in_refs = (h == "References"); in_decl = (h == "Declarations")
            if h == "Abstract":
                ab = body[i]; i += 1; L.append(r"\begin{abstract}" + "\n" + runs_tex(ab) + "\n" + r"\end{abstract}")
                continue
            if h == "References":
                L.append(r"\section*{References}" + "\n" + r"\begingroup\small\raggedright\setlength{\parindent}{0pt}\setlength{\parskip}{3pt}"); continue
            L.append(r"\section*{" + tex(h) + "}"); continue
        h = re.sub(r"^\d+(\.\d+)*\.?\s+", "", h)
        L.append(("\\section{" if lvl == 1 else "\\subsection{") + tex(h) + "}"); continue
    if txt == "Highlights" and not abstract_done:
        L.append(r"\vspace{-0.5em}\noindent\textbf{Highlights}"); abstract_done = True
        continue
    if txt.startswith("Keywords:"):
        close_bullets(); L.append(r"\noindent\textit{" + tex(txt.split(":", 1)[0]) + r":}" + tex(txt.split(":", 1)[1]) + r"\bigskip"); continue
    if st == "List Bullet":
        if not bullets: L.append(r"\begin{itemize}[leftmargin=1.4em,itemsep=1pt,topsep=2pt]"); bullets = True
        L.append(r"\item " + runs_tex(p)); continue
    close_bullets()
    if re.match(r"^(Table|Figure) \d+\.", txt) and p.runs and p.runs[0].bold:
        pending_caption = tex(re.sub(r"^(Table|Figure) \d+\.\s*", "", txt)); continue
    eqm = next((v for k, v in EQ.items() if txt.startswith(k)), None)
    if eqm: L.append(eqm); continue
    if in_refs:
        L.append(r"\hangindent=1.5em\hangafter=1\noindent " + tex(txt) + r"\par"); continue
    if in_decl:
        m = re.match(r"^([A-Z][A-Za-z ()–-]{2,40}\.)\s(.*)$", txt, re.S)
        if m: L.append(r"\noindent\textbf{" + tex(m.group(1)) + "} " + tex(m.group(2)) + "\n"); continue
    L.append(runs_tex(p) + "\n")
if in_refs: L.append(r"\endgroup")

auth = " \\and ".join(tex(a.text.strip()) for a in authors[:1]) if authors else ""
sub = tex(authors[1].text.strip()) if len(authors) > 1 else ""
names = [n.strip() for n in authors[0].text.split(",")] if authors else []
authline = " \\and ".join(tex(n) for n in names)

HEAD = r"""% !TEX program = xelatex
\documentclass[11pt,a4paper]{article}
\usepackage[a4paper,margin=2.5cm]{geometry}
\usepackage{fontspec}
\usepackage{unicode-math}
\setmainfont{TeX Gyre Termes}
\setmathfont{TeX Gyre Termes Math}
\usepackage{microtype}\emergencystretch=3em
\usepackage{setspace}\setstretch{1.08}
\usepackage{booktabs,array,graphicx,enumitem,caption,fancyhdr,titlesec}
\usepackage[hidelinks]{hyperref}
\usepackage{url}\urlstyle{same}
\captionsetup{font=small,labelfont=bf,labelsep=period,justification=raggedright,singlelinecheck=false}
\setlength{\parindent}{1.2em}\setlength{\parskip}{0pt}
\titleformat{\section}{\large\bfseries}{\thesection.}{0.6em}{}
\titleformat{\subsection}{\normalsize\bfseries}{\thesubsection}{0.6em}{}
\titlespacing*{\section}{0pt}{1.4em}{0.5em}\titlespacing*{\subsection}{0pt}{1.0em}{0.4em}
\pagestyle{fancy}\fancyhf{}\fancyhead[C]{\small\itshape Random validation overstates defect-prediction performance on SECOM}\fancyfoot[C]{\thepage}
\renewcommand{\headrulewidth}{0.4pt}
\renewcommand{\abstractname}{Abstract}
\makeatletter\renewenvironment{abstract}{\par\vspace{0.5em}\hrule\vspace{0.6em}\begin{center}\bfseries\abstractname\end{center}\small\begin{quote}\setlength{\parindent}{0pt}}{\end{quote}\vspace{0.2em}\hrule\vspace{1em}}\makeatother
\renewcommand{\and}{\hspace{1.5em}}
"""
tex_all = HEAD + "\\begin{document}\n\\thispagestyle{fancy}\n\\begin{center}\n{\\LARGE\\bfseries " + title + "\\par}\n\\vspace{1em}\n{\\large " + authline + "\\par}\n\\vspace{0.4em}\n{\\itshape " + sub + "\\par}\n\\end{center}\n\\vspace{0.5em}\n" + "\n".join(L) + "\n\\end{document}\n"
open(OUT + "/main.tex", "w", encoding="utf8").write(tex_all)
print("written", OUT + "/main.tex", "figures:", fignum)
