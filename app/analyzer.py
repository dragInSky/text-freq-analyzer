import math
import random
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageColor, ImageDraw, ImageFont
from sklearn.cluster import AgglomerativeClustering
from sklearn.feature_extraction.text import TfidfVectorizer
from stop_words import get_stop_words

WORD_RE = re.compile(r"[А-Яа-яA-Za-zЁё-]+")
STOPWORDS = set(get_stop_words("russian"))
FONT_CANDIDATES = [
    Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    Path("/Library/Fonts/Arial Unicode.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
]


def read_excel(path: Path) -> list[str]:
    df = pd.read_excel(path, header=0)
    flattened = df.fillna("").astype(str).values.flatten()
    return [text for text in flattened if text.strip()]


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in WORD_RE.findall(text)]


def collect_terms(texts: list[str]) -> tuple[Counter, Counter]:
    phrases, words = Counter(), Counter()

    for cell_text in texts:
        tokens = tokenize(cell_text)
        clean = [t for t in tokens if t not in STOPWORDS and len(t) > 1]
        words.update(clean)
        for n in (2, 3):
            for i in range(len(clean) - n + 1):
                phrase = " ".join(clean[i : i + n])
                phrases[phrase] += 1

    return words, phrases


def cluster_terms(all_terms: dict[str, int]) -> list[dict]:
    if not all_terms:
        return []

    vectorizer = TfidfVectorizer()
    matrix = vectorizer.fit_transform(all_terms.keys())
    num_clusters = min(5, len(all_terms))
    model = AgglomerativeClustering(n_clusters=num_clusters)
    clusters = model.fit_predict(matrix.toarray())
    feature_names = vectorizer.get_feature_names_out()

    labels: dict[int, str] = {}
    for cluster_id in range(num_clusters):
        idxs = [i for i, cid in enumerate(clusters) if cid == cluster_id]
        if not idxs:
            labels[cluster_id] = f"Кластер_{cluster_id + 1}"
            continue
        cluster_matrix = matrix[idxs]
        summed = np.asarray(cluster_matrix.sum(axis=0)).ravel()
        top_idx = [i for i in summed.argsort()[::-1] if summed[i] > 0][:3]
        top_tokens = [feature_names[i] for i in top_idx]
        if top_tokens:
            labels[cluster_id] = " / ".join(top_tokens)
        else:
            labels[cluster_id] = f"Кластер_{cluster_id + 1}"

    result = []
    for term, cluster_id in zip(all_terms.keys(), clusters):
        label = labels.get(int(cluster_id), f"Кластер_{int(cluster_id) + 1}")
        result.append(
            {
                "слово/фраза": term,
                "частота": all_terms[term],
                "cluster_id": int(cluster_id),
                "кластер": label,
            }
        )
    return result


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_CANDIDATES:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                continue
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size=size)
    except OSError:
        return ImageFont.load_default()


def build_wordcloud(frequencies: dict[str, int], output_path: Path) -> None:
    if not frequencies:
        return

    palette = [
        "#FF5E5B",
        "#3C91E6",
        "#5BC0BE",
        "#F7B32B",
        "#6E44FF",
    ]
    colors = [ImageColor.getrgb(c) for c in palette]

    width, height = 1200, 800
    center_x, center_y = width // 2, height // 2
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    max_freq = max(frequencies.values())
    min_freq = min(frequencies.values())

    def scale(freq: int) -> int:
        if max_freq == min_freq:
            return 32
        return 18 + int((freq - min_freq) / (max_freq - min_freq) * 52)

    def overlaps(box, items):
        x0, y0, x1, y1 = box
        for ox0, oy0, ox1, oy1 in items:
            if x0 < ox1 and x1 > ox0 and y0 < oy1 and y1 > oy0:
                return True
        return False

    def find_position(w: int, h: int):
        angle = random.random() * math.pi * 2
        radius = 0.0
        step = 5
        for _ in range(4000):
            x = int(center_x + radius * math.cos(angle) - w / 2)
            y = int(center_y + radius * math.sin(angle) - h / 2)
            box = (x, y, x + w, y + h)
            cx = x + w / 2
            cy = y + h / 2
            ellipse_ratio = (
                ((cx - center_x) ** 2) / (width ** 2 / 4)
                + ((cy - center_y) ** 2) / (height ** 2 / 4)
            )
            in_ellipse = ellipse_ratio <= 1
            if (
                in_ellipse
                and x >= 0
                and y >= 0
                and x + w <= width
                and y + h <= height
                and not overlaps(box, occupied)
            ):
                return box
            angle += 0.35
            radius += step
        return None

    occupied = []
    sorted_frequencies = sorted(
        frequencies.items(),
        key=lambda item: item[1],
        reverse=True,
    )
    for idx, (term, freq) in enumerate(sorted_frequencies):
        size = scale(freq)
        font = _load_font(size)

        bbox = draw.textbbox((0, 0), term, font=font)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        position = find_position(w, h)
        if not position:
            continue

        draw.text(
            (position[0], position[1]),
            term,
            fill=colors[idx % len(colors)],
            font=font,
        )
        occupied.append(position)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)


def save_results(
    job_dir: Path,
    clustered_terms: list[dict],
    phrases: Counter,
    all_terms: Counter,
) -> dict:
    job_dir.mkdir(parents=True, exist_ok=True)
    csv_path = job_dir / "phrases.csv"
    wc_path = job_dir / "wordcloud.png"

    frequencies = {
        item["слово/фраза"]: item["частота"]
        for item in clustered_terms
    }
    if frequencies:
        build_wordcloud(frequencies, wc_path)

    csv_df = pd.DataFrame(clustered_terms)
    if csv_df.empty:
        csv_path.write_text("слово/фраза,частота,кластер\n", encoding="utf-8")
    else:
        csv_df = csv_df.sort_values(by="частота", ascending=False)
        csv_df.to_csv(
            csv_path,
            index=False,
            columns=["слово/фраза", "частота", "кластер"],
        )

    summary = {
        "phrases_top": phrases.most_common(30),
        "top_terms": all_terms.most_common(30),
        "terms": clustered_terms,
        "wordcloud_path": str(wc_path),
        "csv_path": str(csv_path),
    }
    return summary


def analyze_file(file_path: Path, job_dir: Path) -> dict:
    texts = read_excel(file_path)
    words, phrases_2_3 = collect_terms(texts)
    all_terms = words + phrases_2_3
    clustered = cluster_terms(dict(all_terms))
    summary = save_results(job_dir, clustered, phrases_2_3, all_terms)
    return summary
