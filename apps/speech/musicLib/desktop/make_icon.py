from pathlib import Path
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parent
icon=Image.new('RGBA',(256,256),(19,39,30,255))
draw=ImageDraw.Draw(icon)
for x,top,bottom in ((62,110,148),(95,77,180),(128,53,204),(161,86,171),(194,110,148)):
    draw.line((x,top,x,bottom),fill=(166,240,207,255),width=18)
    for y in (top,bottom):draw.ellipse((x-9,y-9,x+9,y+9),fill=(166,240,207,255))
icon.save(root/'studio.ico',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
