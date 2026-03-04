# 🌿 Garden AI — Sublimez votre jardin avec l'IA

L'IA analyse une photo de votre jardin, choisit 4 plantes adaptées dans notre catalogue, génère une image de votre jardin amélioré et fournit toutes les infos pour passer commande.

---

## Ce dont vous avez besoin

| Outil | Quoi faire |
|---|---|
| **Python 3.12+** | [python.org/downloads](https://python.org/downloads) — cochez "Add to PATH" à l'installation |
| **uv** | Gestionnaire de paquets rapide (voir ci-dessous) |
| **Clé API Google** | Gratuite sur [aistudio.google.com](https://aistudio.google.com) → "Get API Key" |

### Installer `uv`

**Sur Mac / Linux**, ouvrez le Terminal et collez :
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Sur Windows**, ouvrez PowerShell et collez :
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

---

## Installation (une seule fois)

### 1. Télécharger le projet

```bash
git clone https://github.com/Dawoo-ai/ai-clinic-plantes.git
cd ai-clinic-plantes
```

> Si vous n'avez pas `git` : [git-scm.com/downloads](https://git-scm.com/downloads)

### 2. Créer l'environnement Python

```bash
uv venv
```

Cela crée un dossier `.venv/` — c'est l'espace isolé où les librairies seront installées.

### 3. Installer les librairies

```bash
uv pip install -r requirements.txt
```

---

## Lancer l'application

### Sur Mac / Linux

```bash
source .venv/bin/activate
python garden_ai.py
```

### Sur Windows

```powershell
.venv\Scripts\activate
python garden_ai.py
```

Puis ouvrez votre navigateur sur **http://localhost:7860**

> Pour arrêter : `Ctrl + C` dans le terminal.

---

## Utilisation

1. **Uploadez** une photo de votre jardin
2. **Collez votre clé API** Google dans le champ prévu (ou définissez la variable d'environnement `GOOGLE_API_KEY`)
3. Cliquez sur **"✨ Améliorer mon jardin"**
4. Attendez ~30 secondes — l'IA fait 3 appels :
   - Analyse le jardin (lumière, style, sol)
   - Sélectionne 4 plantes du catalogue
   - Génère une image de votre jardin amélioré
5. Consultez les **fiches détaillées** de chaque plante pour passer commande

---

## Définir la clé API sans la retaper à chaque fois

### Mac / Linux — ajoutez cette ligne dans `~/.zshrc` ou `~/.bashrc` :
```bash
export GOOGLE_API_KEY="AIza..."
```
Puis relancez le terminal.

### Windows — dans PowerShell :
```powershell
[System.Environment]::SetEnvironmentVariable("GOOGLE_API_KEY","AIza...","User")
```
Puis relancez PowerShell.

---

## Structure du projet

```
ai-clinic-plantes/
├── garden_ai.py          ← le script principal
├── requirements.txt      ← liste des librairies nécessaires
├── run.sh                ← raccourci de lancement (Mac/Linux)
├── Plantes_BDD/          ← photos de référence des plantes
└── export_...enrichi.csv ← catalogue complet (3107 plantes)
```

---

## Problèmes fréquents

| Erreur | Solution |
|---|---|
| `python: command not found` | Utilisez `python3` à la place, ou réinstallez Python en cochant "Add to PATH" |
| `uv: command not found` | Relancez le terminal après l'installation de `uv` |
| `Invalid API key` | Vérifiez que la clé commence bien par `AIza` et qu'elle est active sur aistudio.google.com |
| L'image générée ne s'affiche pas | Le modèle d'image est en accès expérimental — réessayez, ou vérifiez vos quotas API |
| Port 7860 déjà utilisé | Modifiez `server_port=7860` en `server_port=7861` dans `garden_ai.py` |
