from pathlib import Path
import pypdf,pypdfium2 as pdf
from PIL import Image
b=Path('build/ryzen')
d=Path('docs/odbrana')
writer=pypdf.PdfWriter()
for src in [d/'P07-Intel.pdf',b/'appendix.pdf']:
    reader=pypdf.PdfReader(src)
    writer.append(reader)
    print(len(reader.pages))
target=d/'P07-zavrsni-izvjestaj.pdf'
writer.write(target)
(d/'P07.pdf').write_bytes(target.read_bytes())
doc=pdf.PdfDocument(target)
original=pdf.PdfDocument(d/'P07-Intel.pdf')
canvas=Image.new('RGB',(5*192,((len(doc)+4)//5)*272),'#b6bfc7')
for j,page in enumerate(doc):
    im=page.render(scale=.31).to_pil()
    canvas.paste(im,(j%5*192,j//5*272))
    if j<19:assert im.tobytes()==original[j].render(scale=.31).to_pil().tobytes()
    if j>=19:
        text=page.get_textpage().get_text_range()
        print(j+1,len(text),text[:34])
        page.render(scale=1).to_pil().save(b/f'page{j+1}.png')
canvas.save(b/'all.png')
