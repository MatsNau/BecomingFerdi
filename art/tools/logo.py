"""Schneidet das freigestellte Logo zu: art/vorlage/logo_life_of_ferdi.png -> public/logo.webp"""
import os
from PIL import Image

D = os.path.join(os.path.dirname(__file__), "..", "..")
img = Image.open(os.path.join(D, "art", "vorlage", "logo_life_of_ferdi.png")).convert("RGBA")
assert img.getpixel((0, 0))[3] == 0, "Das Logo braucht einen durchsichtigen Hintergrund"
img = img.crop(img.getchannel("A").getbbox())
img.save(os.path.join(D, "public", "logo.webp"), lossless=True)
print(img.size)
