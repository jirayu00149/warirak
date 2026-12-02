import numpy as np
from PIL import Image
exec(open('check.py').read().split("F = render(")[0])
F = render('out/Warirak_CTRL-F_Cu.gtl'); Bc = render('out/Warirak_CTRL-B_Cu.gbl'); D = drillmask()
SK = render('out/Warirak_CTRL-F_Silkscreen.gto'); MK = render('out/Warirak_CTRL-F_Mask.gts')
def view(top, other, silk, mask, fn, mirror=False):
    img = np.zeros(top.shape + (3,), np.uint8); img[:] = (12, 70, 40)
    img[other] = (22, 88, 52)
    img[top] = (40, 140, 70)
    img[mask & top] = (212, 175, 55)
    if silk is not None: img[silk] = (245, 245, 245)
    img[D] = (20, 20, 20)
    im = Image.fromarray(img)
    if mirror: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    im.save(fn)
view(F, Bc, SK, MK, 'preview_top.png'); view(Bc, F, None, MK, 'preview_bottom.png', mirror=True)
