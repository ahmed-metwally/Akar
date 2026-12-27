"""معالجةُ صورة القمر الصناعي تحت خريطة مصر — أصلٌ مشتقٌّ لا يُحرَّر بيد.

الخامُ من خدمة EOX (Sentinel-2 cloudless 2016، تحت CC BY 4.0 — حرٌّ تجارياً؛
وما بعدها من النسخ غيرُ تجاريّ فلا يُستعمل):

    curl.exe -L -o raw.jpg "https://tiles.maps.eox.at/wms?service=WMS&version=1.1.1\
&request=GetMap&layers=s2cloudless&styles=&srs=EPSG:4326&bbox=24.0,21.3,37.5,32.2\
&width=1106&height=1000&format=image/jpeg"

    python grade-satellite.py raw.jpg ../public/egypt-sat.jpg

**ولمَ تُعالَج أصلاً**: الخامُ محروقٌ — قِستُه فوجدتُ الأحمرَ مقصوصاً عند 255
في 44٪ من البكسلات والأخضرَ في 33٪، فالصحراءُ صفراءُ مبيضّةٌ بلا نسيج.

**والأزرقُ وحدَه سليم** (أقصاه 243، ومقصوصُه 0.05٪، وانحرافُه على اليابسة 32.7)
— فهو يحمل كلَّ التضاريس. فيُعاد بناءُ لون الرمل منه عبر سُلَّم ألوانٍ دافئ،
ويبقى النسيجُ الذي ضاع من القناتين الأخريين.

وثلاثُ طبقاتٍ بأقنعةٍ ناعمةٍ لا حادّة، فلا تظهر حوافُّ مُسنَّنةٌ بينها: ماءٌ
كحليٌّ يفتَح في الضحل، ونباتُ الوادي والدلتا أخضرَ نهرٍ، وما عداهما رمل.

ومرشّحٌ وسيطٌ 3×3 في الآخر يُذيب درزَ البلاطات في فسيفساء 2016 بلا أن يُضيّع
النسيج. والصندوقُ الجغرافيُّ ونسبةُ العرض إلى الارتفاع مربوطان بما يرسمه
`EgyptMap`: لا يُغيَّر أحدُهما وحدَه.
"""
from PIL import Image, ImageFilter
import numpy as np, sys
src, dst = sys.argv[1], sys.argv[2]
a=np.asarray(Image.open(src).convert('RGB')).astype(float)
R,G,B=a[:,:,0],a[:,:,1],a[:,:,2]; lum=a.mean(2)

def sm(x,lo,hi):
    t=np.clip((x-lo)/max(hi-lo,1e-6),0,1); return t*t*(3-2*t)

# ── ثلاثُ طبقاتٍ بأقنعةٍ ناعمة ───────────────────────────────────────────
sea  = sm(90-lum,0,26) * sm(B-R,0,10)                 # ماءٌ: مظلمٌ ومائلٌ للأزرق
veg  = sm(G-B,6,26) * sm(150-lum,0,30) * (1-sea)      # نباتٌ: أخضرُ متوسّطُ الإضاءة
land = np.clip(1-sea-veg,0,1)

# ── الرملُ يُعاد بناؤه من الأزرق وحدَه: الأحمرُ والأخضرُ محروقان ─────────
t=np.clip((B-np.percentile(B[land>0.5],2))/(np.percentile(B[land>0.5],98)-np.percentile(B[land>0.5],2)),0,1)
stops=[(0.00,(128, 94, 57)),(0.35,(180,137, 86)),(0.62,(212,172,117)),(0.84,(232,204,159)),(1.00,(244,230,203))]
def ramp(t):
    out=np.zeros(t.shape+(3,))
    for (t0,c0),(t1,c1) in zip(stops,stops[1:]):
        m=(t>=t0)&(t<=t1); 
        if not m.any(): continue
        f=((t[m]-t0)/(t1-t0))[:,None]
        out[m]=np.array(c0)*(1-f)+np.array(c1)*f
    return out
sand=ramp(t)

# ── الماء: كحليٌّ عميقٌ يفتَح في الضحل ───────────────────────────────────
d=np.clip(lum/90,0,1)[...,None]
water=np.array([8,34,64])*(1-d)+np.array([26,74,116])*d

# ── النبات: أخضرُ نهرٍ داكنٌ لا زيتونيٌّ باهت ───────────────────────────
v=np.clip((G-70)/90,0,1)[...,None]
green=np.array([44,78,46])*(1-v)+np.array([96,136,74])*v

out=sand*land[...,None]+water*sea[...,None]+green*veg[...,None]

# ── الدرزُ: مرشّحٌ وسيطٌ خفيفٌ يُذيب حوافَّ البلاطات بلا أن يُضيّع النسيج ─
img=Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGB').filter(ImageFilter.MedianFilter(3))
img.save(dst,'JPEG',quality=88,progressive=True,optimize=True)
print(img.size, round(len(open(dst,"rb").read())/1024,1),'ك.ب')
