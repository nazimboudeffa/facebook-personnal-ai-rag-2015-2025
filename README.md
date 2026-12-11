# RAG Python sur ton export JSON

Ce mini-projet construit un index local ? partir de tes exports Facebook JSON puis permet de poser des questions dessus.

Les donn?es brutes vivent dans le dossier `data/` (ignor? par git pour les nouveaux fichiers). Ce d?p?t peut contenir plusieurs exports (ex. `..._1.json` ? `..._6.json`).

```
data/
??? your_posts__check_ins__photos_and_videos_1.json            ? export brut
??? your_posts__check_ins__photos_and_videos_1_filtered.json   ? apr?s filtrage
??? ...
```

Le pipeline fait 4 choses:

1. charge le(s) JSON
2. extrait les vrais textes utiles (`post`, `description`, `title`, `url`, `name`)
3. r?pare une partie du texte mal encod? (`partag??` -> `partag?`/`partag?e` corrig? selon le contenu)
4. cr?e un index TF-IDF pour faire la recherche s?mantique de base

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Filtrer les donn?es

```powershell
python filter_posts.py
```

Par d?faut, le script traite tous les fichiers `*.json` du dossier `data/` (en ignorant les `*_filtered.json`) et ?crit un fichier `*_filtered.json` ? c?t? de chaque export.

Le script lit les r?gles depuis `filter_rules.txt` :

```ini
# Supprime le POST si le titre matche (insensible ? la casse)
[delete]
a \u00c3\u00a9crit sur le profil de
a ?crit sur le profil de

# Remplace la cha?ne par xxxxx (insensible ? la casse)
# Les @[...] sont toujours remplac?s automatiquement
[replace]
Salim Benfarhat
```

Les commentaires (`#`) et lignes vides sont ignor?s. Les remplacements s'appliquent r?cursivement ? toutes les valeurs du JSON (titres, descriptions, m?tadonn?es EXIF, etc.), et les adresses IP/IPv6 sont masqu?es (sans toucher aux heures comme `12:34:56`).

```powershell
python filter_posts.py --json data/mon_export.json
python filter_posts.py --rules mon_autre_fichier.txt
```

## Construire l'index

```powershell
python rag_posts.py build
```

Tu obtiendras un fichier `rag_index.pkl`. Par d?faut, `--json data` charge le dossier `data/` : s'il existe des fichiers `*_filtered.json`, ils sont utilis?s en priorit?, sinon tous les `*.json` bruts sont charg?s.

Pour cibler un fichier pr?cis :

```powershell
python rag_posts.py build --json data/your_posts__check_ins__photos_and_videos_1_filtered.json
```

## Statistiques des publications

```powershell
python rag_posts.py stats
```

Affiche une vue d'ensemble (total, p?riode, texte/m?dia/liens), l'activit? par mois, les types de publications, les th?mes r?currents (extraits par un mod?le LDA) et les domaines les plus partag?s.

Tu peux ajuster le nombre de th?mes avec `--top-themes` (8 par d?faut).

## Exporter une "m?moire" en Markdown

```powershell
python rag_posts.py memory
```

G?n?re `memory.md` : pour chaque th?me r?current, les posts les plus repr?sentatifs avec leur date, type, lien et extrait. Options utiles :

```powershell
python rag_posts.py memory --top-themes 12 --posts-per-theme 5 --output mes_souvenirs.md
```

Si l'index `rag_index.pkl` est absent, il sera construit automatiquement.

## G?n?rer des blog posts

```powershell
python rag_posts.py blog
```

G?n?re des articles de blog en Markdown ? partir de tes publications Facebook via Ollama. Le script d?tecte automatiquement les th?mes r?currents (LDA), r?cup?re les posts associ?s, puis demande ? Ollama de r?diger un article structur? pour chaque th?me.

Articles export?s dans le dossier `blog_posts/`. Exemples :

```powershell
python rag_posts.py blog --model gemma4:e2b
python rag_posts.py blog --topics "intelligence artificielle" "cybers?curit?" "trading" --model gemma4:e2b
python rag_posts.py blog --topics "intelligence artificielle" "cybers?curit?" "trading" --single --model gemma4:e2b
```

Options :

```
--model <nom>            mod?le Ollama (d?faut : gemma4:e2b)
--top-themes <n>         nombre de th?mes ? transformer en articles (d?faut : 5)
--posts-per-theme <n>    nombre de posts r?cup?r?s par th?me (d?faut : 4)
--output-dir <dossier>   dossier de sortie (d?faut : blog_posts/)
--topics <t1> <t2> ...   th?mes personnalis?s (d?sactive la d?tection LDA)
--single                 fusionne tous les topics en un seul article
--min-score <n>          score TF-IDF minimum pour inclure un post (d?faut : 0.01)
```

## Chatbot interactif

```powershell
python rag_posts.py chat
```

Pose des questions en continu sur tes publications. Sans Ollama, il affiche les passages les plus pertinents ; avec Ollama, il g?n?re une vraie r?ponse en fran?ais. Si l'index `rag_index.pkl` est absent, il est construit automatiquement.

Commandes disponibles dans le chat :

```
/llm ollama|none     active ou coupe la generation par Ollama
/model <nom>         choisit le modele Ollama (ex: gemma4:e2b)
/top-k <n>           nombre de contextes recuperes
/sources on|off      affiche ou masque les sources apres la reponse
/clear               efface l'historique de conversation
/help                liste des commandes
/quit                quitter
```

Exemple de session :

```powershell
python rag_posts.py chat --llm ollama --model gemma4:e2b
> Quels sujets je partage le plus souvent ?
> Et entre 2023 et 2024 ?
> /sources off
> Parle-moi de mon projet de frise France/Algerie
```

## Poser une question sans LLM

```powershell
python rag_posts.py ask "Quels posts parlent d'Ollama ?"
```

Cette commande renvoie les passages les plus pertinents avec leur score.

## Poser une question avec Ollama

Si tu veux un vrai comportement RAG complet (retrieval + generation), installe Ollama puis lance un mod?le local, par exemple:

```powershell
ollama pull gemma4:e2b
python rag_posts.py ask "Quels posts parlent d'Ollama ?" --llm ollama --model gemma4:e2b
```

Le script enverra les meilleurs extraits ? Ollama pour g?n?rer une r?ponse en fran?ais.

## Exemples de questions

```powershell
python rag_posts.py stats
python rag_posts.py memory --top-themes 10 --posts-per-theme 4
```

```powershell
python rag_posts.py ask "Quels sujets reviennent le plus souvent dans mes publications ?"
python rag_posts.py ask "Quels posts parlent de trading ?"
python rag_posts.py ask "Montre-moi les publications ou je parle d'IA locale" --llm ollama
python rag_posts.py ask "Quels posts parlent d'Ollama, de LLM ou de RAG ?"
python rag_posts.py ask "Retrouve les publications ou je partage un lien externe"
python rag_posts.py ask "Quels posts mentionnent un projet perso ou du code ?"
python rag_posts.py ask "Montre-moi les publications ou je parle d'automatisation ou d'outils IA"
python rag_posts.py ask "Quelles publications semblent etre des check-ins ou des sorties ?"
python rag_posts.py ask "Quels posts contiennent une photo ou une video avec une description ?"
python rag_posts.py ask "Retrouve les publications ou je parle de travail, business ou productivite"
python rag_posts.py ask "Quels themes je mentionne entre 2023 et 2024 ?" --llm ollama
python rag_posts.py ask "Fais-moi un resume de ce que je publie le plus souvent" --llm ollama
```

```powershell
python rag_posts.py blog --model gemma4:e2b --top-themes 8
python rag_posts.py blog --topics "IA locale" "s?curit?" "open source" --model gemma4:e2b
```

## Limites actuelles

- L'index utilise TF-IDF, donc ce n'est pas aussi fort que des embeddings modernes.
- Les images ne sont pas analys?es; seul leur texte associ? est utilis?.
- Si tu veux une meilleure qualit?, l'?tape suivante est de remplacer TF-IDF par des embeddings (`sentence-transformers` ou `bge-small`) et de garder la m?me structure de code.
