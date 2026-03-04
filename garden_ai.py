#!/usr/bin/env python3
"""
Garden AI - Enhance your garden with AI-powered plant recommendations
Uses Google Gemini to analyze your garden photo and suggest plants from the catalog.
"""

import os
import csv
import json
import io
import random
from pathlib import Path
from typing import Optional

import gradio as gr
from PIL import Image
from google import genai
from google.genai import types

BASE_DIR = Path(__file__).parent
CSV_PATH = BASE_DIR / "export_externe_mjmt_entite_2026-02-10-21-37-36_enrichi.csv"
BDD_PATH = BASE_DIR / "Plantes_BDD"
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")

MONTHS_FR = ["janvier", "fevrier", "mars", "avril", "mai", "juin",
             "juillet", "aout", "septembre", "octobre", "novembre", "decembre"]
MONTHS_SHORT = ["janv", "févr", "mars", "avr", "mai", "juin",
                "juil", "août", "sept", "oct", "nov", "déc"]


def load_plants() -> list[dict]:
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def get_plant_image(plant_id: str) -> Optional[Path]:
    padded = str(plant_id).zfill(4)
    for p in BDD_PATH.glob(f"plant_{padded}_*.png"):
        return p
    return None


def format_plant_card(plant: dict, reason: str, location: str) -> str:
    flowering = [MONTHS_SHORT[i] for i, m in enumerate(MONTHS_FR) if plant.get(m)]

    price = plant.get("prix_mini", "")
    try:
        price_str = f"{float(price):.2f} €"
    except (ValueError, TypeError):
        price_str = "Nous contacter"

    h = plant.get("hauteur_finale", "?")
    d = plant.get("diametre_final", "?")
    size_str = f"{h} cm H × {d} cm Ø" if h and d else "N/A"

    lines = [
        f"## 🌿 {plant['nom']}",
        f"*{plant.get('nom_vernaculaire', '')}*  —  **{plant.get('sous_type_nom', plant.get('type', ''))}**",
        f"",
        f"**Prix à partir de : {price_str}**",
        f"",
        f"| | |",
        f"|---|---|",
        f"| ☀️ Ensoleillement | {plant.get('ensoleillements_nom', 'N/A')} |",
        f"| 🌱 Type de sol | {plant.get('types_sols_nom', 'N/A')} |",
        f"| 🎨 Feuillage | {plant.get('couleurs_nom', 'N/A')} |",
        f"| 🌸 Fleurs | {plant.get('couleurs_fleurs_nom', 'N/A')} |",
        f"| 📐 Taille adulte | {size_str} |",
        f"| 🍂 Feuillage | {plant.get('caduc_persistant', 'N/A')} |",
        f"| ❄️ Rusticité | {plant.get('rusticite_nom', 'N/A')} (min {plant.get('rusticite_min', '?')}°C) |",
        f"| 🔧 Entretien | {plant.get('entretien_nom', 'N/A')} |",
        f"| 🏡 Usage | {plant.get('categories_nom', 'N/A')} |",
        f"| 🌸 Floraison | {', '.join(flowering) if flowering else 'N/A'} |",
        f"| 🎨 Style jardin | {plant.get('styles_nom', 'N/A')} |",
    ]

    # Seasonal tips
    tips = {
        "🌱 Printemps": plant.get("conseil_printemps"),
        "☀️ Été": plant.get("conseil_ete"),
        "🍂 Automne": plant.get("conseil_automne"),
        "❄️ Hiver": plant.get("conseil_hiver"),
    }
    active_tips = [(s, v) for s, v in tips.items() if v]
    if active_tips:
        lines += ["", "**Conseils saisonniers :**"]
        for season, tip in active_tips:
            lines.append(f"- **{season} :** {tip}")

    if plant.get("divers"):
        lines += ["", f"**ℹ️ À savoir :** {plant['divers']}"]

    if reason:
        lines += ["", f"**💡 Pourquoi cette plante ?** {reason}"]
    if location:
        lines += [f"**📍 Emplacement conseillé :** {location}"]

    lines.append("\n---\n")
    return "\n".join(lines)


def build_catalog_text(plants: list[dict], sample_size: int = 180) -> str:
    sample = random.sample(plants, min(sample_size, len(plants)))
    rows = []
    for p in sample:
        rows.append(
            f"ID:{p['id']} | {p['nom']} | {p.get('sous_type_nom', p['type'])} "
            f"| {p.get('ensoleillements_nom', '')} | {p.get('types_sols_nom', '')} "
            f"| couleurs: {p.get('couleurs_nom', '')} fleurs: {p.get('couleurs_fleurs_nom', '')} "
            f"| H:{p.get('hauteur_finale', '?')}cm | {p.get('caduc_persistant', '')} "
            f"| style: {p.get('styles_nom', '')} | usage: {p.get('categories_nom', '')}"
        )
    return "\n".join(rows)


def analyze_and_enhance(garden_image, api_key: str, progress=gr.Progress()):
    key = api_key.strip() or GOOGLE_API_KEY
    if not key:
        return None, "⚠️ Veuillez fournir une clé API Google AI Studio."

    client = genai.Client(api_key=key)

    progress(0.05, desc="Chargement du catalogue...")
    plants = load_plants()
    plants_by_id = {p["id"]: p for p in plants}

    # Convert numpy array to PIL
    if not isinstance(garden_image, Image.Image):
        img = Image.fromarray(garden_image)
    else:
        img = garden_image

    # ── Step 1: Analyze the garden ──────────────────────────────────────────
    progress(0.15, desc="Analyse de votre jardin...")

    analysis_prompt = (
        "Tu es un expert paysagiste français. Analyse cette photo de jardin "
        "et réponds UNIQUEMENT en JSON valide, sans markdown :\n"
        '{"description":"...","ensoleillement":"plein soleil|mi-ombre|ombre",'
        '"style":"...","espace":"petit|moyen|grand",'
        '"sol_apparent":"argileux|sableux|limoneux|calcaire|ordinaire",'
        '"ambiance_couleurs":"..."}'
    )

    r1 = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[analysis_prompt, img],
    )

    try:
        txt = r1.text.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
        garden = json.loads(txt)
    except Exception:
        garden = {"ensoleillement": "mi-ombre", "style": "naturel",
                  "description": "jardin résidentiel", "espace": "moyen"}

    # ── Step 2: Select plants from catalog ──────────────────────────────────
    progress(0.35, desc="Sélection des plantes idéales...")

    catalog = build_catalog_text(plants, sample_size=180)

    selection_prompt = (
        "Tu es un expert paysagiste. Voici le jardin analysé :\n"
        f"{json.dumps(garden, ensure_ascii=False)}\n\n"
        "Catalogue disponible (ID | Nom | Type | Ensoleillement | Sol | Couleurs | Hauteur | Feuillage | Style | Usage) :\n"
        f"{catalog}\n\n"
        "Sélectionne exactement 4 plantes adaptées à ce jardin. "
        "Réponds UNIQUEMENT en JSON valide, sans markdown :\n"
        '{"plantes":[{"id":"ID","raison":"...","emplacement":"..."}],'
        '"description_amenagement":"..."}'
    )

    r2 = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[selection_prompt],
    )

    try:
        txt2 = r2.text.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
        selection = json.loads(txt2)
    except Exception as e:
        return None, f"❌ Erreur lors de la sélection des plantes :\n{e}\n\n{r2.text}"

    selected = selection.get("plantes", [])
    description = selection.get("description_amenagement", "")
    plant_names = [plants_by_id[s["id"]]["nom"] for s in selected if s["id"] in plants_by_id]

    # ── Step 3: Image generation (img2img) ──────────────────────────────────
    progress(0.60, desc="Génération du jardin amélioré...")

    image_prompt = (
        f"Take this garden photo and realistically enhance it by integrating these plants: "
        f"{', '.join(plant_names)}. "
        f"Garden style: {garden.get('style', 'naturel')}. "
        f"{description} "
        "Keep the original garden structure and perspective. "
        "Make it look like a professional landscape design photo, photorealistic."
    )

    generated_image = None
    try:
        r3 = client.models.generate_content(
            model="gemini-2.0-flash-exp-image-generation",
            contents=[image_prompt, img],
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"]
            ),
        )
        for part in r3.candidates[0].content.parts:
            if hasattr(part, "inline_data") and part.inline_data:
                generated_image = Image.open(io.BytesIO(part.inline_data.data))
                break
    except Exception as e:
        # Fallback: return original garden image
        generated_image = img
        description = f"⚠️ Génération d'image indisponible ({e})\n\n" + description

    # ── Step 4: Build plant detail cards ────────────────────────────────────
    progress(0.90, desc="Préparation des fiches plantes...")

    md = f"## 🌿 Votre jardin sublimé\n\n"
    md += f"**Analyse :** {garden.get('description', '')}\n\n"
    md += f"**Aménagement proposé :** {description}\n\n---\n\n"

    for sp in selected:
        plant = plants_by_id.get(sp["id"])
        if plant:
            md += format_plant_card(plant, sp.get("raison", ""), sp.get("emplacement", ""))

    progress(1.0, desc="Terminé !")
    return generated_image, md


# ── Gradio UI ────────────────────────────────────────────────────────────────

def build_app():
    with gr.Blocks(
        title="🌿 Garden AI",
        theme=gr.themes.Soft(primary_hue="green"),
    ) as app:

        gr.Markdown(
            """
            # 🌿 Garden AI
            ### Sublimez votre jardin grâce à l'intelligence artificielle
            Uploadez une photo de votre jardin — l'IA analyse l'espace, choisit les plantes
            idéales de notre catalogue et vous montre le résultat en image.
            """
        )

        with gr.Row():
            with gr.Column(scale=1):
                garden_input = gr.Image(
                    label="📷 Photo de votre jardin",
                    type="numpy",
                    height=420,
                )
                api_key_input = gr.Textbox(
                    label="🔑 Clé API Google AI Studio",
                    placeholder="AIza...",
                    type="password",
                    value=GOOGLE_API_KEY,
                )
                analyze_btn = gr.Button(
                    "✨ Améliorer mon jardin",
                    variant="primary",
                    size="lg",
                )
                gr.Markdown(
                    """
                    ---
                    **Comment ça marche ?**
                    1. 📷 Uploadez votre photo de jardin
                    2. 🤖 L'IA analyse la lumière, le style et l'espace
                    3. 🌿 Elle sélectionne 4 plantes parfaites de notre catalogue
                    4. 🎨 Elle génère une visualisation de votre jardin amélioré
                    5. 📋 Retrouvez toutes les infos pour passer commande !
                    """
                )

            with gr.Column(scale=1):
                enhanced_image = gr.Image(
                    label="🎨 Votre jardin amélioré",
                    height=420,
                )
                plant_details = gr.Markdown(label="🌱 Fiches plantes")

        analyze_btn.click(
            fn=analyze_and_enhance,
            inputs=[garden_input, api_key_input],
            outputs=[enhanced_image, plant_details],
        )

    return app


if __name__ == "__main__":
    app = build_app()
    app.launch(server_port=7860)
