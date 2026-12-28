"""Generate fictional screenshots; no accounts, network, or real posts used."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import argparse

p = argparse.ArgumentParser()
p.add_argument("output", type=Path)
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=True)
def f(size):
    try:
        return ImageFont.truetype("DejaVuSans.ttf",size)
    except OSError:
        return ImageFont.load_default(size=size)

def make(name, sections):
    im=Image.new("RGB",(800,220+sections*230),"#f8fafc")
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((28,28,772,174),radius=24,fill="#17243f")
    d.text((56,55),"FIELD NOTES",font=f(23),fill="#afc8ff")
    d.text((56,93),"Make space for ideas.",font=f(37),fill="#ffffff")
    colors=["#e7edff","#e3f5ee","#f9e8d6","#e8eef5"]
    for i in range(sections):
        y=202+i*230
        d.rounded_rectangle((28,y,772,y+202),radius=22,fill=colors[i%4])
        d.text((54,y+27),f"NOTE  {i+1:02d}",font=f(23),fill="#32496d")
        d.text((54,y+72),["Collect a good question.","Keep the useful detail.","Try one small experiment.","Record the result."][i%4],font=f(32),fill="#13243b")
        d.text((54,y+139),"Fictional demonstration content",font=f(20),fill="#536b85")
    im.save(a.output/name)
make("short.png",2)
make("long.png",9)
