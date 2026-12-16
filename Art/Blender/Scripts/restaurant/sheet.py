"""Typeset the restaurant overview from Cycles product renders."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

folder = Path(sys.argv[1])
preview = folder/'Previews'
width = 1800
paper,green,clay,lemon = '#fbf7eb','#163f38','#a4482b','#fabf4a'
out = Image.new('RGB',(width,1522),paper)
d = ImageDraw.Draw(out)
def font(name,size):
    return ImageFont.truetype(name+'.ttf',size)
display = font('NotoSerifDisplay-Regular',66)
sans = font('DejaVuSans-Bold',19)
roman = font('NotoSerif-Regular',25)
small = font('DejaVuSans',19)

d.rectangle((0,0,width,154),fill=green)
d.text((55,72),'Pest & Pesto',fill=paper,font=display,anchor='lm')
d.text((1746,62),'TRATTORIA     /     RESTAURANT COLLECTION',font=sans,fill=lemon,anchor='rm')
d.text((1746,103),'31 models     ·     Real-world scale     ·     GLB  /  FBX  /  BLEND',font=small,fill=paper,anchor='rm')

def row(y,title,items,cellheight):
    d.text((54,y),title,fill=clay,font=sans,anchor='lm')
    d.line((65+d.textlength(title,font=sans),y,1746,y),fill='#d3c6b0',width=2)
    cell=(width-108+12)//len(items)
    for i,(label,path,caption) in enumerate(items):
        x=54+cell*i
        w=cell-12
        h=cellheight
        img=Image.open(path).convert('RGB')
        img.thumbnail((w,h),Image.Resampling.LANCZOS)
        out.paste(img,(x+(w-img.width)//2,y+26+(h-img.height)//2))
        d.text((x+w/2,y+52+h),label,fill=green,font=roman,anchor='mm')
        if caption:
            d.text((x+w/2,y+90+h),caption,fill='#6b604d',font=small,anchor='mm')
def tile(cat,stem):
    return folder/cat/stem/'preview.png'
dishes=['Bruschetta','Mushroom risotto','Herb omelette','Tiramisu','Lemon tart']
row(198,'01    /    HOUSE MENU',[(s,tile('Plated','SM_Food_'+s.title().replace(' ','')+'_Plated'),None) for s in dishes],258)
pots=['Dinner plate','Side plate','Oval platter','Pasta bowl','Soup bowl','Olive bowl']
row(585,'02    /    LEMON CERAMICS',[(s,tile('Ceramics','SM_Restaurant_'+s.title().replace(' ','')),dim) for s,dim in zip(pots,['Ø 27.2 cm','Ø 19.6 cm','33.7 × 21.6 cm','Ø 23.2 cm','Ø 17.2 cm','Ø 11.2 cm'])],210)
row(945,'03    /    TABLE & KITCHEN',[(s,preview/(s+'.png'),finish) for s,finish in [
    ('Osteria','Olivewood and steel'),('Limone','Green glaze and brass'),
    ('Festa','Fluted brass'),('Cucina','Cooking spoon, spatula and ladle')]],440)
out.save(preview/'Collection.png')
