from io import BytesIO
from PIL import Image, ImageDraw


def make_test_image(size: tuple[int, int] = (320, 320)) -> bytes:
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    for index in range(0, size[0], 20):
        color = "red" if (index // 20) % 2 == 0 else "black"
        draw.rectangle((index, 0, min(index + 10, size[0]), size[1]), fill=color)
    buffer = BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()
