import argparse
import io
import time
from PIL import Image, ImageDraw
import requests


def make_image() -> bytes:
    image = Image.new("RGB", (320, 320), "white")
    draw = ImageDraw.Draw(image)
    for index in range(0, 320, 20):
        draw.rectangle((index, 0, index + 12, 320), fill="red" if index % 40 == 0 else "black")
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description="PetScan AI backend smoke test")
    parser.add_argument("--base-url", default="http://localhost:8000/api/v1")
    args = parser.parse_args()

    email = f"smoke-{int(time.time())}@example.com"
    password = "password123"

    register = requests.post(
        f"{args.base_url}/auth/register",
        json={"email": email, "password": password, "full_name": "Smoke Test"},
        timeout=15,
    )
    register.raise_for_status()

    login = requests.post(
        f"{args.base_url}/auth/login",
        data={"username": email, "password": password},
        timeout=15,
    )
    login.raise_for_status()
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = requests.get(f"{args.base_url}/auth/me", headers=headers, timeout=15)
    me.raise_for_status()

    screen = requests.post(
        f"{args.base_url}/predictions/screen",
        headers=headers,
        data={
            "species": "dog",
            "body_area": "skin",
            "symptoms_json": '[{"key":"visible_signs","value":"red itchy rash"}]',
            "pet_id": "",
        },
        files={"image": ("smoke.jpg", make_image(), "image/jpeg")},
        timeout=30,
    )
    screen.raise_for_status()

    history = requests.get(f"{args.base_url}/predictions/history", headers=headers, timeout=15)
    history.raise_for_status()

    print("Smoke test passed")
    print(screen.json())


if __name__ == "__main__":
    main()
