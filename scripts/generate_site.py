import os
import shutil
import re
import json
import csv
from collections import defaultdict
from pathlib import Path
import markdown
import yaml
from jinja2 import Environment, FileSystemLoader

OUTPUT_DIR = "docs"
CONTENT_DIR = "content"
ASSETS_DIR = "assets"
TEMPLATES_DIR = "templates"
SITE_URL = "https://thiagogomesverissimo.github.io/"
EXPORTS_DIR = "exports"

CATEGORIES = [
    {"id": "posts", "titulo": "Posts", "folder": "posts"},
    {"id": "talks", "titulo": "Talks", "folder": "talks"},
    {"id": "publications", "titulo": "Publications", "folder": "publications"},
    {"id": "courses-taken", "titulo": "Courses Taken", "folder": "courses-taken"},
    {"id": "documents", "titulo": "Documents", "folder": "documents"}
]

def load_profile():
    profile_file = os.path.join(CONTENT_DIR, "profile.json")
    if os.path.exists(profile_file):
        with open(profile_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"nome": "Seu Nome", "bio": "", "links": []}

def parse_markdown_file(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    meta = {}
    body = content
    content_normalized = content.replace("\r\n", "\n")

    if content_normalized.startswith("---"):
        parts = content_normalized.split("---", 2)
        if len(parts) >= 3:
            try:
                meta = yaml.safe_load(parts[1]) or {}
            except Exception as e:
                print(f"⚠️ Erro ao ler YAML de {filepath}: {e}")
                meta = {}
            body = parts[2].strip()

    title = meta.get("title")
    if not title:
        h1_match = re.search(r"^#\s+(.*)", body, re.MULTILINE)
        if h1_match:
            title = h1_match.group(1).strip()
        else:
            title = Path(filepath).stem.replace("-", " ").replace("_", " ").title()

    body_clean = re.sub(r"^#\s+.*\n?", "", body, count=1).strip()

    html_content = markdown.markdown(
        body_clean,
        extensions=['extra', 'codehilite', 'fenced_code', 'nl2br', 'tables', 'toc']
    )

    date_str = str(meta.get("date", "")) if meta.get("date") is not None else ""
    slug = Path(filepath).stem

    return {
        "title": title,
        "date": date_str,
        "content": html_content,
        "filename": Path(filepath).name,
        "slug": slug
    }

def get_pdf_files(item_id, assets_dir):
    """Procura por PDFs de um item: {id}.pdf e {id}-1.pdf, {id}-2.pdf, etc."""
    pdfs = []
    
    # Verifica arquivo principal ({id}.pdf)
    for ext in ['.pdf', '.PDF']:
        main_file = assets_dir / f"{item_id}{ext}"
        if main_file.exists():
            pdfs.append({
                "url": f"assets/{assets_dir.name}/{main_file.name}",
                "label": "",
                "main": True
            })
            break
    
    # Verifica arquivos adicionais ({id}-1.pdf, {id}-2.pdf, etc)
    counter = 1
    while True:
        found = False
        for ext in ['.pdf', '.PDF']:
            addon_file = assets_dir / f"{item_id}-{counter}{ext}"
            if addon_file.exists():
                pdfs.append({
                    "url": f"assets/{assets_dir.name}/{addon_file.name}",
                    "label": f"{counter}",
                    "main": False
                })
                found = True
                break
        if not found:
            break
        counter += 1
    
    # Ajusta os rótulos se houver múltiplos arquivos
    if len(pdfs) > 1:
        for idx, pdf in enumerate(pdfs, 1):
            pdf["label"] = str(idx)
    elif len(pdfs) == 1:
        pdfs[0]["label"] = ""

    return pdfs

def load_courses():
    """Lê content/courses.csv, agrupa por ano e verifica certificados em assets/courses/."""
    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent if script_dir.name == "scripts" else script_dir

    csv_file = project_root / "content" / "courses.csv"
    assets_courses_dir = project_root / "assets" / "courses"

    if not csv_file.exists():
        print("⚠️ Ficheiro content/courses.csv não encontrado.")
        return []

    courses_by_year = defaultdict(list)
    found_pdfs = 0

    with open(csv_file, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            course_id = row.get("id", "").strip()
            year = row.get("year", "").strip()
            title_text = row.get("title", "").strip()
            url = (row.get("url") or "").strip()
            if url.lower() == "none":
                url = ""

            pdf_files = get_pdf_files(course_id, assets_courses_dir)
            has_pdf = len(pdf_files) > 0
            if has_pdf:
                found_pdfs += 1

            courses_by_year[year].append({
                "id": course_id,
                "title": title_text,
                "url": url,
                "title_html": markdown.markdown(title_text, extensions=['extra', 'nl2br']),
                "has_pdf": has_pdf,
                "pdfs": pdf_files,
                "pdf_files": pdf_files,
                "pdf_url": pdf_files[0]["url"] if has_pdf else ""
            })

    sorted_years = sorted(courses_by_year.keys(), reverse=True)
    print(f"🎓 Processados cursos de {len(sorted_years)} anos ({found_pdfs} PDF(s) de certificados encontrados).")
    
    return [{"year": year, "courses": courses_by_year[year]} for year in sorted_years]

def load_documents():
    """Lê content/documents.csv, agrupa por ano e monta links para PDF/URL dos documentos."""
    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent if script_dir.name == "scripts" else script_dir

    csv_file = project_root / "content" / "documents.csv"
    assets_documents_dir = project_root / "assets" / "documents"

    if not csv_file.exists():
        print("⚠️ Ficheiro content/documents.csv não encontrado.")
        return []

    documents_by_year = defaultdict(list)

    with open(csv_file, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            document_id = row.get("id", "").strip()
            year = row.get("year", "").strip()
            title_text = row.get("title", "").strip()
            url = (row.get("url") or "").strip()
            if url.lower() == "none":
                url = ""

            pdf_files = get_pdf_files(document_id, assets_documents_dir)
            has_pdf = len(pdf_files) > 0

            documents_by_year[year].append({
                "id": document_id,
                "title": title_text,
                "url": url,
                "has_pdf": has_pdf,
                "pdfs": pdf_files,
                "pdf_files": pdf_files,
                "pdf_url": pdf_files[0]["url"] if has_pdf else "",
                "title_html": markdown.markdown(title_text, extensions=['extra', 'nl2br'])
            })

    return [{"year": year, "documents": documents_by_year[year]} for year in sorted(documents_by_year.keys(), reverse=True)]

def load_publications():
    """Lê content/publications.csv, agrupa por ano e monta links para PDF/URL."""
    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent if script_dir.name == "scripts" else script_dir

    csv_file = project_root / "content" / "publications.csv"
    assets_publications_dir = project_root / "assets" / "publications"

    if not csv_file.exists():
        print("⚠️ Ficheiro content/publications.csv não encontrado.")
        return []

    publications_by_year = defaultdict(list)

    with open(csv_file, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            publication_id = row.get("id", "").strip()
            year = row.get("year", "").strip()
            title_text = row.get("title", "").strip()
            url = (row.get("url") or "").strip()
            if url.lower() == "none":
                url = ""

            pdf_files = get_pdf_files(publication_id, assets_publications_dir)
            has_pdf = len(pdf_files) > 0

            publications_by_year[year].append({
                "id": publication_id,
                "title": title_text,
                "url": url,
                "has_pdf": has_pdf,
                "pdfs": pdf_files,
                "pdf_files": pdf_files,
                "pdf_url": pdf_files[0]["url"] if has_pdf else "",
                "title_html": markdown.markdown(title_text, extensions=['extra', 'nl2br'])
            })

    return [{"year": year, "publications": publications_by_year[year]} for year in sorted(publications_by_year.keys(), reverse=True)]

def load_talks():
    """Lê content/talks.csv, agrupa por ano e monta links para PDF/URL."""
    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent if script_dir.name == "scripts" else script_dir

    csv_file = project_root / "content" / "talks.csv"
    assets_talks_dir = project_root / "assets" / "talks"

    if not csv_file.exists():
        print("⚠️ Ficheiro content/talks.csv não encontrado.")
        return []

    talks_by_year = defaultdict(list)

    with open(csv_file, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            talk_id = row.get("id", "").strip()
            year = row.get("year", "").strip()
            title_text = row.get("title", "").strip()
            url = (row.get("url") or "").strip()
            if url.lower() == "none":
                url = ""

            pdf_files = get_pdf_files(talk_id, assets_talks_dir)
            has_pdf = len(pdf_files) > 0

            talks_by_year[year].append({
                "id": talk_id,
                "title": title_text,
                "url": url,
                "has_pdf": has_pdf,
                "pdfs": pdf_files,
                "pdf_files": pdf_files,
                "pdf_url": pdf_files[0]["url"] if has_pdf else "",
                "title_html": markdown.markdown(title_text, extensions=['extra', 'nl2br'])
            })

    return [{"year": year, "talks": talks_by_year[year]} for year in sorted(talks_by_year.keys(), reverse=True)]

def copy_static_assets():
    destino = os.path.join(OUTPUT_DIR, "assets")
    if os.path.exists(destino):
        shutil.rmtree(destino)
    if os.path.exists(ASSETS_DIR):
        shutil.copytree(ASSETS_DIR, destino)

def process_standalone_pages(env, profile, categories):
    pages_dir = os.path.join(CONTENT_DIR, "pages")
    output_pages_dir = os.path.join(OUTPUT_DIR, "pages")

    if not os.path.exists(pages_dir):
        return

    os.makedirs(output_pages_dir, exist_ok=True)
    template = env.get_template("page.html")

    files = [f for f in os.listdir(pages_dir) if f.endswith(".md")]
    for file in files:
        full_path = os.path.join(pages_dir, file)
        item_data = parse_markdown_file(full_path)
        output_file = os.path.join(output_pages_dir, f"{item_data['slug']}.html")

        html_out = template.render(
            profile=profile,
            page=item_data,
            categories=categories,
            active="posts",
            relative_root="../"
        )

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html_out)

def process_individual_posts(env, profile, posts, categories):
    output_posts_dir = os.path.join(OUTPUT_DIR, "posts")
    os.makedirs(output_posts_dir, exist_ok=True)
    template = env.get_template("page.html")

    for item_data in posts:
        output_file = os.path.join(output_posts_dir, f"{item_data['slug']}.html")

        html_out = template.render(
            profile=profile,
            page=item_data,
            categories=categories,
            active="posts",
            relative_root="../"
        )

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html_out)

def count_items(cat):
    """Conta os itens de uma categoria (agrupada por ano ou lista simples)."""
    for key, value in cat.items():
        if key.endswith("_grouped"):
            item_key = key[:-len("_grouped")]
            return sum(len(group[item_key]) for group in value)
    return len(cat.get("entries", []))

def export_csv(cat):
    """Gera docs/exports/{id}.csv com os itens da categoria e URLs absolutas dos PDFs."""
    out_dir = os.path.join(OUTPUT_DIR, EXPORTS_DIR)
    os.makedirs(out_dir, exist_ok=True)

    grouped_key = next((k for k in cat if k.endswith("_grouped")), None)
    if grouped_key:
        item_key = grouped_key[:-len("_grouped")]
        rows = []
        for group in cat[grouped_key]:
            for item in group[item_key]:
                pdfs = [SITE_URL + pdf["url"] for pdf in item["pdfs"]]
                rows.append({
                    "id": item["id"],
                    "year": group["year"],
                    "title": item["title"],
                    "url": item["url"],
                    "pdf_count": len(pdfs),
                    "pdf_urls": " | ".join(pdfs),
                })
        fieldnames = ["id", "year", "title", "url", "pdf_count", "pdf_urls"]
    else:
        rows = [{
            "date": item["date"],
            "year": item["date"][:4],
            "title": item["title"],
            "url": SITE_URL + item["url"],
        } for item in cat.get("entries", [])]
        fieldnames = ["date", "year", "title", "url"]

    filename = f"{cat['id']}.csv"
    # utf-8-sig para abrir corretamente acentos no Excel
    with open(os.path.join(out_dir, filename), "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return f"{EXPORTS_DIR}/{filename}"

def data_br(value):
    """Converte datas YYYY-MM-DD para dd/mm/yyyy (outros formatos ficam como estão)."""
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(value or ""))
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else value

def process_agenda(env, profile, categories):
    """Gera a página oculta docs/agenda/index.html a partir de content/agenda.yaml (sem links, noindex)."""
    agenda_file = os.path.join(CONTENT_DIR, "agenda.yaml")
    if not os.path.exists(agenda_file):
        return
    with open(agenda_file, "r", encoding="utf-8") as f:
        agenda = yaml.safe_load(f) or []

    # Conteúdo extra opcional em Markdown (tabelas de treino, estudos, listas...)
    agenda_md_file = os.path.join(CONTENT_DIR, "agenda.md")
    agenda_extra = ""
    if os.path.exists(agenda_md_file):
        with open(agenda_md_file, "r", encoding="utf-8") as f:
            agenda_extra = markdown.markdown(f.read(), extensions=['extra', 'tables', 'sane_lists'])

    out_dir = os.path.join(OUTPUT_DIR, "agenda")
    os.makedirs(out_dir, exist_ok=True)
    html_out = env.get_template("agenda.html").render(
        profile=profile,
        categories=categories,
        agenda=agenda,
        agenda_extra=agenda_extra,
        active="agenda",
        relative_root="../"
    )
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(html_out)

def md_inline(value):
    """Renderiza Markdown de uma linha (ex.: links) sem o <p> envolvente."""
    html = markdown.markdown(str(value or ""))
    return re.sub(r"^<p>(.*)</p>$", r"\1", html, flags=re.S)

def build_site():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    copy_static_assets()
    profile = load_profile()

    env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))
    env.filters["data_br"] = data_br
    env.filters["md_inline"] = md_inline

    processed_categories = []

    for cat in CATEGORIES:
        if cat["id"] == "courses-taken":
            courses_grouped = load_courses()
            processed_categories.append({
                "id": cat["id"],
                "titulo": cat["titulo"],
                "courses_grouped": courses_grouped
            })
            continue

        if cat["id"] == "documents":
            documents_grouped = load_documents()
            processed_categories.append({
                "id": cat["id"],
                "titulo": cat["titulo"],
                "documents_grouped": documents_grouped
            })
            continue

        if cat["id"] == "publications":
            publications_grouped = load_publications()
            processed_categories.append({
                "id": cat["id"],
                "titulo": cat["titulo"],
                "publications_grouped": publications_grouped
            })
            continue

        if cat["id"] == "talks":
            talks_grouped = load_talks()
            processed_categories.append({
                "id": cat["id"],
                "titulo": cat["titulo"],
                "talks_grouped": talks_grouped
            })
            continue

        folder_path = os.path.join(CONTENT_DIR, cat["folder"]) 
        items = []

        if os.path.exists(folder_path):
            files = [f for f in os.listdir(folder_path) if f.endswith(".md")]
            for file in sorted(files, reverse=True):
                full_path = os.path.join(folder_path, file)
                item_data = parse_markdown_file(full_path)
                item_data["url"] = f"{cat['folder']}/{item_data['slug']}.html"
                item_data["year"] = item_data["date"][:4]
                items.append(item_data)

        processed_categories.append({
            "id": cat["id"],
            "titulo": cat["titulo"],
            "entries": items
        })

    for cat in processed_categories:
        cat["count"] = count_items(cat)
        cat["csv_url"] = export_csv(cat)

    process_standalone_pages(env, profile, processed_categories)
    process_agenda(env, profile, processed_categories)
    for cat in processed_categories:
        if cat["id"] == "posts":
            process_individual_posts(env, profile, cat["entries"], processed_categories)

    # Uma página por categoria
    section_template = env.get_template("section.html")
    for cat in processed_categories:
        html_section = section_template.render(
            profile=profile,
            categories=processed_categories,
            cat=cat,
            active=cat["id"],
            relative_root=""
        )
        with open(os.path.join(OUTPUT_DIR, f"{cat['id']}.html"), "w", encoding="utf-8") as f:
            f.write(html_section)

    # Página inicial
    template = env.get_template("index.html")
    html_final = template.render(
        profile=profile,
        categories=processed_categories,
        active="home",
        relative_root=""
    )

    output_path = os.path.join(OUTPUT_DIR, "index.html")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_final)

    print(f"\n✅ Site gerado com sucesso em: {output_path}")

if __name__ == "__main__":
    build_site()