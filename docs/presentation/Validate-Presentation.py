"""Validate native slide text, absence of speaker notes, PDF pages and boundaries."""
import datetime
import hashlib
import json
import pathlib
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
import fitz

ROOT=pathlib.Path(__file__).resolve().parent
NS={"a":"http://schemas.openxmlformats.org/drawingml/2006/main",
    "p":"http://schemas.openxmlformats.org/presentationml/2006/main"}


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC",text).replace("\xad","").split())


def main():
    source=json.loads((ROOT/"slides.json").read_text(encoding="utf-8"))
    pptx=ROOT/"Events-Microservices-Soutenance.pptx"
    pdf=ROOT/"Events-Microservices-Soutenance.pdf"
    with zipfile.ZipFile(pptx) as archive:
        slides=sorted([name for name in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml",name)],
                      key=lambda name:int(re.search(r"slide(\d+)\.xml",name).group(1)))
        assert len(slides)==len(source),"Slide count differs from source"
        for name,entry in zip(slides,source):
            root=ET.fromstring(archive.read(name))
            text=normalized(" ".join(node.text or "" for node in root.findall(".//a:t",NS)))
            assert normalized(entry["title"]) in text,"Missing title: "+entry["title"]
            assert normalized(entry["description"]) in text,"Missing visible description: "+entry["title"]
        note_content=[]
        for name in archive.namelist():
            if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml",name):
                root=ET.fromstring(archive.read(name))
                for shape in root.findall(".//p:sp",NS):
                    if shape.find(".//p:ph[@type='body']",NS) is not None:
                        note_content += [node.text for node in shape.findall(".//a:t",NS) if node.text and node.text.strip()]
        assert not note_content,"Speaker note content found"
    document=fitz.open(pdf)
    assert len(document)==len(source),"PDF page count differs"
    for page,entry in zip(document,source):
        assert normalized(entry["title"]) in normalized(page.get_text()),"PDF title missing"
        for block in page.get_text("blocks"):
            if block[6]==0:
                x0,y0,x1,y1=block[:4]
                assert x0>=-2 and y0>=-2 and x1<=page.rect.width+2 and y1<=page.rect.height+2,"PDF text outside page"
    previews=ROOT.parents[1]/".local/presentation-preview"
    previews.mkdir(parents=True,exist_ok=True)
    for index in sorted(set([0,2,6,12,16,19] + list(range(28,len(document))))):
        if index<len(document):
            document[index].get_pixmap(matrix=fitz.Matrix(1.2,1.2)).save(previews/(f"slide-{index+1:02}.png"))
    report={"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"PASSED",
            "slides":len(source),"pdfPages":len(document),"speakerNoteBodyTextCount":0,
            "allDescriptionsVisible":True,"pdfTextWithinPages":True,
            "pptxSha256":hashlib.sha256(pptx.read_bytes()).hexdigest(),
            "pdfSha256":hashlib.sha256(pdf.read_bytes()).hexdigest()}
    (ROOT/"validation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("PASS",len(source),"French slides and PDF pages; visible descriptions; no speaker notes; text fits")


if __name__=="__main__":
    main()
