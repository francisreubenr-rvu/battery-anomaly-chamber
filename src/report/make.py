"""Two-pass pipeline: build docx, wrap TOC/LoF/LoT entries in real Word fields,
convert to PDF with LibreOffice, read page numbers from the PDF, rebuild until stable."""
import json, re, subprocess, zipfile, shutil, os, sys

OUT = "out"; os.makedirs(OUT, exist_ok=True)
DOCX, PDF = f"{OUT}/Battery_Test_Chamber_Report.docx", f"{OUT}/Battery_Test_Chamber_Report.pdf"
INSTR = {"TOC": 'TOC \\o "1-3" \\h \\z \\u', "LOF": 'TOC \\h \\z \\t "Figure Caption,1"', "LOT": 'TOC \\h \\z \\t "Table Caption,1"'}

def wrap_fields(path):
    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/document.xml":
                x = data.decode("utf8")
                for k, ins in INSTR.items():
                    # start: replace the marker run with begin/instr/separate field runs
                    x, n1 = re.subn(r'<w:r>(?:(?!<w:r>).)*?@@FS_%s@@</w:t></w:r>' % k,
                        lambda m, ins=ins: '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> %s </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>' % ins, x, flags=re.S)
                    x, n2 = re.subn(r'<w:r>(?:(?!<w:r>).)*?@@FE_%s@@</w:t></w:r>' % k, '<w:r><w:fldChar w:fldCharType="end"/></w:r>', x, flags=re.S)
                    assert n1 == 1 and n2 == 1, (k, n1, n2)
                data = x.encode("utf8")
            zout.writestr(item, data)
    shutil.move(tmp, path)

def to_pdf():
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", OUT, DOCX], check=True, capture_output=True, timeout=300)

def page_texts():
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", PDF], capture_output=True, text=True).stdout).group(1))
    return [subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", PDF, "-"], capture_output=True, text=True).stdout for i in range(1, n + 1)]

def find_pages():
    idx = json.load(open("index.json")); pages = page_texts()
    norm = [re.sub(r"\s+", " ", t) for t in pages]
    # first body page: page whose text starts the Chapter 1 heading (after the lists)
    ch1 = next(i for i, t in enumerate(norm) if re.search(r"Chapter 1 INTRODUCTION", t) and "TABLE OF CONTENTS" not in t and "....." not in t)
    def body_page(pat, start=ch1):
        for i in range(start, len(norm)):
            if re.search(pat, norm[i]): return i - ch1 + 1
        raise RuntimeError("not found: " + pat)
    res = {}; cur = ch1
    for h in idx["heads"]:
        if h["key"].startswith(("REFERENCES", "APPENDICES")) or h["lvl"] == 1:
            pat = re.escape(h["text"]) if not h["text"].startswith("Chapter") else r"Chapter %s %s" % (h["chap"], re.escape(h["key"]))
        else:
            pat = re.escape(h["text"].upper() if h["lvl"] == 2 else h["text"])
        pg = body_page(pat, cur); cur = ch1 + pg - 1; res["H:" + h["key"]] = pg
    for f in idx["figs"]: res["F:" + f["num"]] = body_page(r"Fig\. %s %s" % (re.escape(f["num"]), re.escape(f["caption"][:12])))
    for t in idx["tabs"]: res["T:" + t["num"]] = body_page(r"Table %s %s" % (re.escape(t["num"]), re.escape(t["caption"][:12])))
    return res, len(pages), ch1

def build(pages_json):
    subprocess.run(["node", "build.js", pages_json, DOCX], check=True)
    wrap_fields(DOCX); to_pdf()

if __name__ == "__main__":
    build("none")
    prev = None
    for it in range(4):
        res, n, ch1 = find_pages(); json.dump(res, open("pages.json", "w"), indent=0)
        print(f"pass {it}: {n} pages, body starts at pdf page {ch1+1}, last body page {max(res.values())}")
        if res == prev: break
        prev = res; build("pages.json")
    print("stable" if res == prev else "WARNING: not stable")
