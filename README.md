# TikTok Slide Generator

Generate 1080x1920 TikTok-style image slides from background images and a `captions.csv` file.

## Requirements

- Python 3
- Pillow
- macOS, for the SF Compact Rounded and Apple Color Emoji system fonts
- Background images in an `images/` folder
- Caption data in a `captions.csv` file

If you are using the included virtual environment, run commands with:

```bash
venv/bin/python main.py
```

## Folder Structure

Create this structure locally:

```text
tiktok-generator/
  main.py
  captions.csv
  images/
    image-1.jpg
    image-2.jpg
    image-3.png
  output/
```

Notes:

- `images/` must contain `.jpg`, `.jpeg`, or `.png` files.
- `output/` is created automatically if it does not exist.
- Generated slides are saved into day folders, for example `output/Day 1/slide_1.jpg`.
- The project `.gitignore` ignores `images/`, `output/`, and `captions.csv`, so these files are local only.

## CSV File

The CSV file must be named:

```text
captions.csv
```

Required columns:

```csv
Day,Tactic,Slide1,Slide2,Slide3,Slide4,Slide5,Title,Keywords
```

Example:

```csv
Day,Tactic,Slide1,Slide2,Slide3,Slide4,Slide5,Title,Keywords
Day 1,Snap & Solve,"This question failed 70% of students. Can you solve it?","Read carefully. Most people rush this one.","If you said [X]... you fell for the trap.","The answer is [Y]. Here's why →","AcademyNote solves this in seconds. Snap any question, get the answer instantly. Link in bio.","The exam trick your teacher never taught you 👀","#studytok #examtips #learnontiktok #studentlife"
```

Column behavior:

- `Day`: used as the output folder name.
- `Tactic`: shown only on `slide_1.jpg` at the top with a black rounded background.
- `Slide1` to `Slide5`: captions for each generated slide.
- `Title`: saved to `output/<Day>/caption.txt`.
- `Keywords`: saved below the title in `output/<Day>/caption.txt`.
- Empty slide cells are skipped.

## Running

From the project root:

```bash
venv/bin/python main.py
```

The script will:

- Read rows from `captions.csv`.
- Pick background images from `images/`.
- Resize/crop each image to 1080x1920.
- Add centered captions using the bold SF Compact Rounded system font.
- Use Apple Color Emoji for emoji characters on macOS when available.
- Save generated images into `output/<Day>/slide_1.jpg`, `slide_2.jpg`, etc.
- Save post text into `output/<Day>/caption.txt`.

## Customizing

Common settings are at the top of `main.py`:

- `FONT_SIZE`: main caption font size.
- `TEXT_VERTICAL_OFFSET`: move centered captions up or down.
- `TACTIC_TOP_MARGIN`: vertical position of the tactic label on slide 1.
- `TEXT_MAX_WIDTH`: max caption width before wrapping.
- `STROKE_WIDTH`: black outline thickness around caption text.
