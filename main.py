import os
import csv
from PIL import Image, ImageDraw, ImageFont

# CONFIG
IMAGE_FOLDER = "images"
OUTPUT_FOLDER = "output"
CSV_FILE = "captions.csv"

WIDTH = 1080
HEIGHT = 1920

FONT_SIZE = 50
MIN_FONT_SIZE = 38
TEXT_MAX_WIDTH = int(WIDTH * 0.86)
TEXT_VERTICAL_OFFSET = 0
LINE_SPACING = 8
TEXT_COLOR = (255, 255, 255)
STROKE_COLOR = (0, 0, 0)
STROKE_WIDTH = 3
TACTIC_TOP_MARGIN = 240
CAPTION_BACKGROUND_COLOR = (0, 0, 0, 255)
CAPTION_BACKGROUND_PADDING_X = 28
CAPTION_BACKGROUND_PADDING_Y = 16
CAPTION_BACKGROUND_RADIUS = 18
FONT_CANDIDATES = [
    "Poppins-Bold.ttf",
]
EMOJI_FONT_PATH = "/System/Library/Fonts/Apple Color Emoji.ttc"
EMOJI_FONT_SIZES = [32, 40, 48, 52, 64, 96, 160]
EMOJI_CONTINUATION_CHARS = {"\ufe0f", "\u200d"}

font_cache = {}
emoji_font_cache = {}

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Load captions
rows = []
with open(CSV_FILE, newline='', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)
    if not reader.fieldnames:
        raise ValueError("CSV file is empty or missing headers.")

    slide_columns = sorted(
        [col for col in reader.fieldnames if col and col.strip().lower().startswith("slide")],
        key=lambda c: int(''.join(filter(str.isdigit, c)) or 0)
    )
    if not slide_columns:
        raise ValueError("CSV must contain Slide columns, e.g. Slide1, Slide2, ...")

    for row in reader:
        day = row.get("Day", "").strip()
        tactic = row.get("Tactic", "").strip()
        if not day:
            raise ValueError("Each CSV row must include a Day value.")

        slides = [row.get(slide_col, "").strip() for slide_col in slide_columns]
        if not any(slides):
            raise ValueError(f"Row for '{day}' has no slide text.")

        rows.append({"day": day, "tactic": tactic, "slides": slides})

if not rows:
    raise ValueError("No rows found in CSV.")

# Load images
image_files = sorted([
    f for f in os.listdir(IMAGE_FOLDER)
    if f.lower().endswith((".png", ".jpg", ".jpeg"))
])

if not image_files:
    raise ValueError("No images found in the images folder.")

def sanitize_folder_name(name):
    return "".join(ch if ch.isalnum() or ch in " -_." else "_" for ch in name).strip()


def load_font(size):
    if size in font_cache:
        return font_cache[size]

    for font_path in FONT_CANDIDATES:
        try:
            font_cache[size] = ImageFont.truetype(font_path, size)
            return font_cache[size]
        except OSError:
            continue

    raise RuntimeError(
        "Could not load a TrueType font. Add a bold .ttf font to this folder "
        "or update FONT_CANDIDATES in main.py."
    )


def load_emoji_font(size):
    emoji_size = min(EMOJI_FONT_SIZES, key=lambda available_size: abs(available_size - size))
    if emoji_size not in emoji_font_cache:
        emoji_font_cache[emoji_size] = ImageFont.truetype(EMOJI_FONT_PATH, emoji_size)

    return emoji_font_cache[emoji_size]


def is_emoji_char(char):
    code = ord(char)
    return (
        0x1F000 <= code <= 0x1FAFF
        or 0x2600 <= code <= 0x27BF
    )


def split_text_runs(text, font):
    runs = []
    current_text = ""
    current_is_emoji = False

    for char in text:
        char_is_emoji = is_emoji_char(char)
        if char in EMOJI_CONTINUATION_CHARS:
            char_is_emoji = current_is_emoji

        if current_text and char_is_emoji != current_is_emoji:
            runs.append({
                "text": current_text,
                "font": load_emoji_font(font.size) if current_is_emoji else font,
                "is_emoji": current_is_emoji,
            })
            current_text = ""

        current_text += char
        current_is_emoji = char_is_emoji

    if current_text:
        runs.append({
            "text": current_text,
            "font": load_emoji_font(font.size) if current_is_emoji else font,
            "is_emoji": current_is_emoji,
        })

    return runs


def text_bbox(draw, text, font, is_emoji=False):
    if is_emoji:
        return draw.textbbox((0, 0), text, font=font, embedded_color=True)

    return draw.textbbox((0, 0), text, font=font, stroke_width=STROKE_WIDTH)


def get_line_metric(draw, line, font):
    runs = []
    total_width = 0
    top = 0
    bottom = 0

    for run in split_text_runs(line, font):
        bbox = text_bbox(draw, run["text"], run["font"], run["is_emoji"])
        width = bbox[2] - bbox[0]
        total_width += width

        if not runs:
            top = bbox[1]
            bottom = bbox[3]
        else:
            top = min(top, bbox[1])
            bottom = max(bottom, bbox[3])

        runs.append({
            **run,
            "bbox": bbox,
            "width": width,
            "height": bbox[3] - bbox[1],
        })

    return {
        "text": line,
        "runs": runs,
        "width": total_width,
        "height": bottom - top,
    }


def wrap_text(draw, text, font, max_width):
    lines = []
    for paragraph in text.splitlines():
        words = paragraph.split()
        if not words:
            continue

        current_line = words[0]
        for word in words[1:]:
            test_line = f"{current_line} {word}"
            if get_line_metric(draw, test_line, font)["width"] <= max_width:
                current_line = test_line
            else:
                lines.append(current_line)
                current_line = word

        lines.append(current_line)
    return lines


def get_line_metrics(draw, lines, font):
    metrics = []
    for line in lines:
        metrics.append(get_line_metric(draw, line, font))

    return metrics


def fit_text(draw, text):
    for size in range(FONT_SIZE, MIN_FONT_SIZE - 1, -4):
        font = load_font(size)
        lines = wrap_text(draw, text, font, TEXT_MAX_WIDTH)
        metrics = get_line_metrics(draw, lines, font)
        total_height = sum(item["height"] for item in metrics)
        total_height += LINE_SPACING * max(len(metrics) - 1, 0)

        if total_height <= HEIGHT * 0.28:
            return font, metrics, total_height

    font = load_font(MIN_FONT_SIZE)
    lines = wrap_text(draw, text, font, TEXT_MAX_WIDTH)
    metrics = get_line_metrics(draw, lines, font)
    total_height = sum(item["height"] for item in metrics)
    total_height += LINE_SPACING * max(len(metrics) - 1, 0)
    return font, metrics, total_height


def draw_caption_block(draw, text, y, with_background=False):
    font, line_metrics, total_text_height = fit_text(draw, text)

    for item in line_metrics:
        x = (WIDTH - item["width"]) / 2

        if with_background:
            left = x - CAPTION_BACKGROUND_PADDING_X
            top = y - CAPTION_BACKGROUND_PADDING_Y
            right = x + item["width"] + CAPTION_BACKGROUND_PADDING_X
            bottom = y + item["height"] + CAPTION_BACKGROUND_PADDING_Y
            draw.rounded_rectangle(
                (left, top, right, bottom),
                radius=CAPTION_BACKGROUND_RADIUS,
                fill=CAPTION_BACKGROUND_COLOR,
            )

        cursor_x = x
        for run in item["runs"]:
            bbox = run["bbox"]
            run_y = y + (item["height"] - run["height"]) / 2 - bbox[1]
            draw_x = cursor_x - bbox[0]

            if run["is_emoji"]:
                draw.text(
                    (draw_x, run_y),
                    run["text"],
                    font=run["font"],
                    embedded_color=True,
                )
            else:
                draw.text(
                    (draw_x, run_y),
                    run["text"],
                    font=run["font"],
                    fill=TEXT_COLOR,
                    stroke_width=STROKE_WIDTH,
                    stroke_fill=STROKE_COLOR
                )

            cursor_x += run["width"]

        y += item["height"] + LINE_SPACING

    return total_text_height


def resize_and_crop(img, target_w, target_h):
    img_ratio = img.width / img.height
    target_ratio = target_w / target_h

    if img_ratio > target_ratio:
        # Image is wider → crop sides
        new_height = target_h
        new_width = int(new_height * img_ratio)
    else:
        # Image is taller → crop top/bottom
        new_width = target_w
        new_height = int(new_width / img_ratio)

    img = img.resize((new_width, new_height))

    # Center crop
    left = (new_width - target_w) // 2
    top = (new_height - target_h) // 2
    right = left + target_w
    bottom = top + target_h

    return img.crop((left, top, right, bottom))

# Generate slides per day folder
for row_index, row in enumerate(rows):
    day_folder_name = sanitize_folder_name(row["day"])
    day_folder = os.path.join(OUTPUT_FOLDER, day_folder_name)
    os.makedirs(day_folder, exist_ok=True)

    for slide_index, text in enumerate(row["slides"]):
        if not text:
            continue

        image_path = os.path.join(
            IMAGE_FOLDER,
            image_files[(row_index * len(row["slides"]) + slide_index) % len(image_files)]
        )
        image = Image.open(image_path).convert("RGB")

        # Resize to 1080x1920
        image = resize_and_crop(image, WIDTH, HEIGHT)

        image = image.convert("RGBA")
        draw = ImageDraw.Draw(image)

        if slide_index == 0 and row["tactic"]:
            draw_caption_block(draw, row["tactic"], TACTIC_TOP_MARGIN, with_background=True)

        # Fit Canva-style caption text without clipping long captions.
        _, _, total_text_height = fit_text(draw, text)
        y = (HEIGHT - total_text_height) / 2 + TEXT_VERTICAL_OFFSET
        draw_caption_block(draw, text, y)

        output_path = os.path.join(day_folder, f"slide_{slide_index + 1}.jpg")
        image.convert("RGB").save(output_path, quality=95)

        print(f"Saved: {output_path}")

print("✅ TikTok slides (1080x1920) generated!")
