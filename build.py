import os
import json
import re
import html
from datetime import datetime

JSON_DIR = './data'
ALL_MOVIES_FILE = 'all-movies.json'
SITEMAP_FILE = 'vault-map.xml'
SHARE_DIR = 'share'
BASE_URL = 'https://moviehub.uk/'
DEFAULT_POSTER = 'https://moviehub.uk/images/moviehub.png'
DEFAULT_DESC = 'Stream restored classic cinema, golden era westerns, film noir, and rare movies completely free on MovieHub.'

# Set True only after confirming your site/routing supports static share pages as canonicals
USE_STATIC_CANONICAL = False


def sanitize_filename(name):
    name = str(name).strip()
    name = re.sub(r'\s+', '-', name)
    return re.sub(r'[:\\/*?"<>|]', '-', name)


def normalize_languages(movie):
    """Return a non-empty list of languages for a movie, defaulting to ['English']."""
    raw_lang = movie.get('language')
    if isinstance(raw_lang, list):
        cleaned = [str(x).strip() for x in raw_lang if str(x).strip()]
        return cleaned if cleaned else ['English']
    if isinstance(raw_lang, str) and raw_lang.strip():
        parts = [p.strip() for p in re.split(r'[,/]', raw_lang) if p.strip()]
        return parts if parts else ['English']
    return ['English']


def normalize_str_field(value, sep=', '):
    """Normalize a string or list field into a clean string."""
    if isinstance(value, list):
        return sep.join(str(x).strip() for x in value if str(x).strip())
    if value is None:
        return ''
    return str(value).strip()


def normalize_list_field(value):
    """Normalize a string or list field into a list of non-empty strings."""
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    if isinstance(value, str) and value.strip():
        return [part.strip() for part in value.split(',') if part.strip()]
    return []


def resolve_poster_url(poster_url):
    if not poster_url:
        return DEFAULT_POSTER
    p = str(poster_url).strip()
    if p.startswith('http://') or p.startswith('https://'):
        return p
    clean_rel = p.lstrip('/')
    return f"{BASE_URL}{clean_rel}"


def build_share_page(movie, safe_id):
    raw_title = normalize_str_field(movie.get('title')) or 'Classic Movie'
    clean_title = re.sub(r'\s*\(\d{4}\)\s*$', '', raw_title.split('|')[0]).strip()
    year = movie.get('year')
    langs = normalize_languages(movie)
    non_english_langs = [lang for lang in langs if lang.lower() != 'english']
    lang_suffix = f" [{' / '.join(non_english_langs)}]" if non_english_langs else ""

    display_title = f"{clean_title} ({year}){lang_suffix}" if year else f"{clean_title}{lang_suffix}"

    raw_desc = normalize_str_field(movie.get('description')) or DEFAULT_DESC
    if non_english_langs and raw_desc == DEFAULT_DESC:
        raw_desc = f"{', '.join(non_english_langs)} version — {raw_desc}"
    short_desc = (raw_desc[:155].strip() + '...') if len(raw_desc) > 155 else raw_desc

    share_url = f"{BASE_URL}{SHARE_DIR}/{safe_id}.html"
    target_url = f"{BASE_URL}movie-details.html?id={safe_id}"
    canonical_url = share_url if USE_STATIC_CANONICAL else target_url
    poster_full_url = resolve_poster_url(movie.get('posterUrl'))

    director = normalize_str_field(movie.get('director'))
    cast_list = normalize_list_field(movie.get('cast'))
    genre_list = normalize_list_field(movie.get('genres'))

    schema = {
        "@context": "https://schema.org",
        "@type": "Movie",
        "name": display_title,
        "description": raw_desc,
        "image": poster_full_url,
        "url": canonical_url,
    }
    if str(year).isdigit():
        schema["dateCreated"] = str(year)
    if director:
        schema["director"] = {"@type": "Person", "name": director}
    if cast_list:
        schema["actor"] = [{"@type": "Person", "name": name} for name in cast_list[:8]]
    if genre_list:
        schema["genre"] = genre_list

    schema_json = json.dumps(schema, ensure_ascii=False).replace("</", "<\\/")

    esc_title = html.escape(display_title, quote=True)
    esc_desc = html.escape(short_desc, quote=True)
    esc_full_desc = html.escape(raw_desc, quote=True)
    esc_share = html.escape(share_url, quote=True)
    esc_target = html.escape(target_url, quote=True)
    esc_canonical = html.escape(canonical_url, quote=True)
    esc_poster = html.escape(poster_full_url, quote=True)
    esc_director = html.escape(director, quote=True)
    esc_cast = html.escape(', '.join(cast_list), quote=True)

    meta_lines = []
    if director:
        meta_lines.append(f"<p style=\"color:#bbb;margin:6px 0;\">Director: {esc_director}</p>")
    if cast_list:
        meta_lines.append(f"<p style=\"color:#bbb;margin:6px 0;\">Cast: {esc_cast}</p>")
    meta_html = "\n        ".join(meta_lines)

    redirect_script = "" if USE_STATIC_CANONICAL else f"\n    <script>window.location.replace({json.dumps(target_url)});</script>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{esc_title} | MovieHub</title>
    <meta name="description" content="{esc_desc}">
    <link rel="canonical" href="{esc_canonical}">

    <meta property="og:type" content="video.movie">
    <meta property="og:site_name" content="MovieHub">
    <meta property="og:title" content="{esc_title}">
    <meta property="og:description" content="{esc_desc}">
    <meta property="og:url" content="{esc_share}">
    <meta property="og:image" content="{esc_poster}">
    <meta property="og:image:secure_url" content="{esc_poster}">
    <meta property="og:image:width" content="600">
    <meta property="og:image:height" content="900">

    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{esc_title}">
    <meta name="twitter:description" content="{esc_desc}">
    <meta name="twitter:image" content="{esc_poster}">

    <script type="application/ld+json">{schema_json}</script>{redirect_script}
</head>
<body style="background:#0a0a0a;color:#fff;font-family:sans-serif;text-align:center;padding:50px 20px;max-width:720px;margin:0 auto;">
    <a href="{esc_target}" style="text-decoration:none;color:#fff;display:inline-block;">
        <img src="{esc_poster}" alt="{esc_title}" style="width:220px;max-width:85%;border-radius:12px;margin-bottom:16px;">
        <h1 style="margin:0 0 8px;color:#ffdd00;font-size:24px;">{esc_title}</h1>
        <p style="margin:0 0 12px;color:#ddd;font-size:15px;line-height:1.5;">{esc_full_desc}</p>
        {meta_html}
        <p style="margin:18px 0 0;color:#ffdd00;font-weight:bold;">Watch free on MovieHub</p>
    </a>
</body>
</html>
"""


def merge_movie_entry(existing_movie, incoming_movie):
    merged = dict(existing_movie)
    for k, v in incoming_movie.items():
        if k == 'topPick' and str(merged.get('topPick', '')).strip().upper() == 'Y':
            continue
        merged[k] = v
    return merged


def load_and_consolidate_movies():
    movies_map = {}

    if os.path.exists(ALL_MOVIES_FILE):
        try:
            with open(ALL_MOVIES_FILE, 'r', encoding='utf-8') as f:
                existing = json.load(f)
                if isinstance(existing, list):
                    for m in existing:
                        if m and m.get('id'):
                            mid = m.get('id')
                            if mid in movies_map:
                                movies_map[mid] = merge_movie_entry(movies_map[mid], m)
                            else:
                                movies_map[mid] = m
        except Exception as e:
            print(f"Error reading {ALL_MOVIES_FILE}: {e}")

    if os.path.exists(JSON_DIR):
        for filename in os.listdir(JSON_DIR):
            if filename.endswith('.json') and filename != ALL_MOVIES_FILE:
                path = os.path.join(JSON_DIR, filename)
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        items = data if isinstance(data, list) else ([data] if isinstance(data, dict) else [])
                        for m in items:
                            if m and m.get('id'):
                                mid = m.get('id')
                                if mid in movies_map:
                                    movies_map[mid] = merge_movie_entry(movies_map[mid], m)
                                else:
                                    movies_map[mid] = m
                except Exception as e:
                    print(f"Error reading {path}: {e}")

    all_movies = list(movies_map.values())

    with open(ALL_MOVIES_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_movies, f, indent=4, ensure_ascii=False)

    print(f"Consolidated {len(all_movies)} movies into {ALL_MOVIES_FILE}")
    return all_movies


def main():
    movies = load_and_consolidate_movies()
    movies = sorted(movies, key=lambda m: str(m.get('id', '')))

    os.makedirs(SHARE_DIR, exist_ok=True)

    today = datetime.now().strftime('%Y-%m-%d')
    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        '  <url>',
        '    <loc>https://moviehub.uk/</loc>',
        f'    <lastmod>{today}</lastmod>',
        '    <changefreq>daily</changefreq>',
        '    <priority>1.0</priority>',
        '  </url>',
        '  <url>',
        '    <loc>https://moviehub.uk/catalog.html</loc>',
        f'    <lastmod>{today}</lastmod>',
        '    <changefreq>daily</changefreq>',
        '    <priority>0.9</priority>',
        '  </url>'
    ]

    seen_ids = set()
    share_count = 0

    for movie in movies:
        movie_id = movie.get('id')
        if not movie_id:
            continue
        safe_id = sanitize_filename(movie_id)
        if safe_id not in seen_ids:
            seen_ids.add(safe_id)

            share_path = os.path.join(SHARE_DIR, f"{safe_id}.html")
            with open(share_path, 'w', encoding='utf-8') as sf:
                sf.write(build_share_page(movie, safe_id))
            share_count += 1

            loc_url = f"{BASE_URL}{SHARE_DIR}/{safe_id}.html" if USE_STATIC_CANONICAL else f"{BASE_URL}movie-details.html?id={safe_id}"
            xml_lines.append('  <url>')
            xml_lines.append(f'    <loc>{html.escape(loc_url, quote=True)}</loc>')
            xml_lines.append(f'    <lastmod>{today}</lastmod>')
            xml_lines.append('  </url>')

    xml_lines.append('</urlset>')

    with open(SITEMAP_FILE, 'w', encoding='utf-8') as f:
        f.write('\n'.join(xml_lines))

    print(f"Successfully generated optimized {SITEMAP_FILE} with {len(seen_ids)} sorted movie URLs!")
    print(f"Generated {share_count} static share pages in ./{SHARE_DIR}/")


if __name__ == '__main__':
    main()