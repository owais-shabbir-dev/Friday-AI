from PIL import Image, ImageDraw, ImageFont

S = 256
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([8, 8, S - 8, S - 8], radius=56, fill=(88, 56, 220, 255))
try:
    font = ImageFont.truetype("arialbd.ttf", 170)
except Exception:
    font = ImageFont.load_default()
b = d.textbbox((0, 0), "F", font=font)
d.text(((S - (b[2] - b[0])) / 2 - b[0], (S - (b[3] - b[1])) / 2 - b[1]), "F", font=font, fill="white")
img.save("friday.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print("friday.ico ban gaya")