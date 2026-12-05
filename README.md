# Lumen

**A configurable information-retrieval lab for document preprocessing, index generation, and export.**

Lumen Phase 1 is a Streamlit application for importing a local document corpus, inspecting and validating its records, configuring a text-processing pipeline, and generating reusable indexes. It was designed around a Reuters-21578 subset, but also accepts other tagged or plain-text collections.

The core processing modules are implemented in Python without NLTK, spaCy, scikit-learn, pandas, NumPy, or regular expressions. The interface guides administrators through the process from source files to downloadable index packages.

## Contents

- [Highlights](#highlights)
- [Workflow](#workflow)
- [Supported source files](#supported-source-files)
- [Text-processing pipeline](#text-processing-pipeline)
- [Index models and representations](#index-models-and-representations)
- [Exported packages](#exported-packages)
- [Project structure](#project-structure)
- [Matching algorithms and UI pages](#matching-algorithms-and-ui-pages)
- [Requirements](#requirements)
- [Run](#run)
- [Sign-in](#sign-in)
- [Demo corpus](#demo-corpus)
- [Phase 2: search, users and evaluation](#phase-2-search-users-and-evaluation)

## Highlights

- Import one or more local `.sgm`, `.sgml`, `.xml`, `.txt`, or `.csv` files.
- Choose automatic or explicit source parsing modes.
- Preview source records and review corpus validation counts before indexing.
- Select a record offset and maximum document count to work with a subset.
- Enable, disable, and reorder individual text-processing steps.
- Choose between configurable suffix rules and the Porter stemming algorithm.
- Generate four term-weighting models across three index representations.
- Inspect results and RAM estimates in the application.
- Export selected artifacts as a ZIP package in Binary, Text, or JSON format.
- Optionally include the vocabulary, document mapping, and pipeline configuration needed to reuse the generated indexes.

## Workflow

The administrator interface follows this sequence:

1. **Import and validate** — select local source files, choose how they should be parsed, inspect a document preview, and review the number of detected, selected, readable, empty, and excluded records.
2. **Configure the pipeline** — choose which preprocessing operations to apply, set their order, and adjust the available linguistic resources and algorithm options.
3. **Generate indexes** — preprocess the selected documents, build all four weighting models in each of the three representations, and review the resulting artifacts and memory usage.
4. **Save a package** — select the artifacts and output format, choose whether to include companion metadata, and download the generated ZIP file through the browser.

The **Explore demo run** option on the overview page loads a small synthetic corpus (148 records), so the interface can be explored without importing a dataset.

## Supported source files

| File type | Parsing behavior |
| --- | --- |
| `.sgm`, `.sgml`, `.xml` | Tagged documents can be detected automatically or parsed explicitly. Reuters-style records are separated by `<REUTERS>` elements. |
| `.txt` | Documents can be separated by blank lines or treated as one document per line. Automatic handling attempts to distinguish the common layouts. |
| `.csv` | The text column is detected using common header names such as `text`, `body`, `content`, `article`, `news`, or `document`. If none match, the parser selects the column with the longest average text in its sample. Common ID headers (`newid`, `new_id`, or `id`) are retained when available. |

Files are selected through the browser upload control. Lumen reads only the files chosen by the user; it does not assume access to local folders. UTF-8 is preferred when decoding input, with Latin-1 used as a fallback.

## Text-processing pipeline

Each processing step can be enabled or disabled, and the enabled steps can be reordered:

1. **Tag cleaning** — extract the document body, optionally combine the title and body, or remove tags without selecting a section. Numeric entities and common HTML/XML entities are handled during cleaning.
2. **Normalization** — optionally lowercase text and replace punctuation with token separators. Apostrophes are removed rather than treated as separators.
3. **Stopword removal** — remove tokens found in the selected stopword list, using either case-sensitive or case-insensitive matching.
4. **Stemming** — apply either the configurable English suffix rules or the included Porter algorithm.
5. **Lemmatization** — use the editable inflected-form-to-lemma map, optionally applying additional plural rules.

The application includes custom and extended English stopword lists, editable suffix rules, and a default lemma map. These resources are implemented in the project rather than delegated to an external NLP package.

## Index models and representations

For each term and document, Lumen calculates four weighting models:

| Model | Description | Weight |
| --- | --- | --- |
| **BoW** | Binary presence | `1` when the term occurs in the document |
| **F** | Raw frequency | `f` |
| **TF** | Maximum-frequency normalized term frequency | `f / max_f(document)` |
| **TF-IDF** | TF multiplied by inverse document frequency | `TF × log2(N / df)` |

Here, `f` is the frequency of a term in a document, `max_f(document)` is the highest term frequency in that document, `N` is the number of indexed documents, and `df` is the number of documents containing the term.

Each model is available in three representations:

- **Document–Term** — rows are terms and columns are documents.
- **Term–Document** — rows are documents and columns are terms.
- **Inverted list** — each term maps to the documents in which it occurs, with weights for the non-binary models.

This produces up to **12 artifacts** per indexing run. Dense matrices are stored in typed arrays. To keep memory use manageable, matrix generation is limited to 8 million term-by-document cells. If this limit is exceeded, reduce the **Maximum documents** selection or adjust the preprocessing configuration to reduce the vocabulary.

## Exported packages

The save page creates a ZIP package containing the selected model/representation artifacts and a manifest. Artifacts can be serialized as:

- **Binary** — compact, application-oriented data.
- **Text** — human-readable matrices or posting lists.
- **JSON** — structured data for inspection and integration.

When companion metadata is included, the package also contains:

- `metadata/vocabulary.json` — terms, document frequencies, inverse document frequencies, and the corpus size.
- `metadata/documents.json` — document IDs and their source-file mapping.
- `metadata/pipeline.json` — the pipeline configuration used for the indexing run.
- `manifest.json` — run information, format, matrix axes, weighting conventions, and artifact paths.

The package can be loaded from Python with `core.storage.load_package`:

```python
from core.storage import load_package

with open("lumen_LUM-001_json.zip", "rb") as package_file:
    pkg = load_package(package_file.read())

vocabulary = pkg["vocabulary"]
documents = pkg["documents"]
pipeline_config = pkg["pipeline"]
tfidf_inverted_index = pkg["artifacts"][("tfidf", "inv")]
```

The saved pipeline configuration can be used to construct `core.nlp.Pipeline(pipeline_config)` so queries can be preprocessed consistently with the indexed documents.

## Project structure

```text
app.py                    Streamlit entry point, routing, and sign-in gate
core/
  auth.py                 Local administrator authentication
  corpus.py               Source parsing, record selection, and corpus validation
  evaluation.py           Ranking measures, experiment runner, qrels and TREC run output
  history.py              Per-user search history, saved searches and CSV/JSON exports
  indexer.py              Weighting models, matrix representations, and posting lists
  lexicon.py              Default stopwords, suffix rules, and lemma map
  memory.py               Recursive memory measurement helpers
  nlp.py                  Configurable preprocessing pipeline
  p2store.py              Phase 2 index publishing, configuration, and local JSON storage
  porter.py               Porter stemming implementation
  sample.py               Synthetic demo corpus
  search.py               Query preparation, vector weighting, Boolean and ranked matching
  storage.py              Artifact serialization, ZIP packaging, and package loading
ui/
  components.py           Shared Streamlit interface components
  sidebar.py              Administrator navigation
  state.py                Session state and application workflow state
  styles.py               Application styling
  pages/
    corpus_import.py      Source selection, parsing options, and validation
    explorer.py           Generated index exploration
    generation.py         Index generation
    login.py              Sign-in interface
    nlp_pipeline.py       Preprocessing configuration
    overview.py           Workflow overview and demo entry point
    user_app.py           Phase 2: search UI, results, saved searches, history, profile
    admin2.py             Phase 2: corpus & judgments, search settings, evaluation, validation
    results.py            Generated index results
    save.py               Artifact selection and ZIP download
.streamlit/
  config.toml             Streamlit theme and server configuration
data/
  users.json              Local user data, created on first launch if absent
  search/                 Published Phase 2 index, settings, judgments and evaluation results
  history/                Signed-in users' query and saved-search history
requirements.txt          Python package requirements
```

The `core` package is intended to remain independent of Streamlit so its parsing, preprocessing, indexing, and storage functionality can be reused separately.

## Matching algorithms and UI pages

### Where matching is implemented

The matching functions are implemented in [`core/search.py`](core/search.py), in `SearchIndex.rank()` (the `MATCHINGS` dictionary near the top of the file lists the available choices). The code first weights the query with `SearchIndex.query_vector()` using the selected index model, then visits the inverted lists for the query terms to calculate each document's score.

For the ranked methods below, let **q** be the weighted query vector and **d** a document vector. `dot` is their dot product, `q²` and `d²` are the sums of squared vector weights, and `||q||` / `||d||` are their Euclidean lengths:

| Matching | Score used by Lumen | Result order |
| --- | --- | --- |
| **Dot product** | `dot(q, d)` | Highest score first |
| **Cosine** | `dot(q, d) / (||q|| × ||d||)` | Highest similarity first |
| **Dice** | `2 × dot(q, d) / (q² + d²)` | Highest similarity first |
| **Jaccard** | `dot(q, d) / (q² + d² - dot(q, d))` | Highest similarity first |
| **Euclidean distance** | `sqrt(q² + d² - 2 × dot(q, d))` | Lowest distance first |
| **Boolean (BoW)** | Set intersection for **AND**, set union for **OR** | Unranked; NEWID ascending |

Dice and Jaccard here operate on the **weighted vectors** and their squared lengths; they are not the unweighted set-overlap formulas. Boolean matching is separate: it uses the BoW inverted lists and does not assign a relevance ranking. Ranked methods use the selected **BoW**, **F**, **TF**, or **TF-IDF** model. Zero-score documents are omitted for similarity methods; results with equal scores are ordered by NEWID.

`SearchIndex.prepare_query()` applies the same text pipeline used for documents, enforces the configured query-length limit, and reports terms outside the index vocabulary. The search interface then displays at most **K** results, while the evaluation runner retains the full non-zero ranking for its metrics.

### Where to find this in the application

Lumen uses Streamlit pages selected through the administrator sidebar or the user search header; they are not separate URL routes.

| What you want to do | UI location | Implementation |
| --- | --- | --- |
| Choose a matching function, model, AND/OR mode and K; preview and save the configuration | Admin sidebar → **Phase 2 / Search & evaluation → Search settings** | [`ui/pages/admin2.py`](ui/pages/admin2.py), `settings()`; choices are persisted by [`core/p2store.py`](core/p2store.py) to `data/search/config.json` |
| Enter a query and see its matching method, scores and ranked documents | User/guest **Search** page (the screenshot shows this page; signed-in users also see My searches, History and My profile) | [`ui/pages/user_app.py`](ui/pages/user_app.py), `_search()`, `_run()` and `_show()` |
| Compare matching methods and models using evaluation measures | Admin sidebar → **Evaluation dashboard** or **Query analysis** | [`ui/pages/admin2.py`](ui/pages/admin2.py); calculations and experiment runs are in [`core/evaluation.py`](core/evaluation.py) |
| Check reference search scores and tie/zero-score behavior | **Validation lab** and Phase 2 tests | [`core/validation.py`](core/validation.py), [`tests/test_phase2.py`](tests/test_phase2.py) |

The screenshot's `TF-IDF · Cosine` label identifies the **weighting model** and the **matching function** currently used for that search. The matching choice is made by an administrator in Search settings, saved to `data/search/config.json`, and read by the Search page; changing it does not regenerate the index.

## Requirements

- Python with `pip`
- A browser for the Streamlit interface
- The Python dependencies listed in [`requirements.txt`](requirements.txt)

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Sign-in

On first launch, if `data/users.json` does not exist, Lumen creates a local administrator account with the default credentials:

- **Username:** `admin`
- **Password:** `admin123`

The password is stored as a salted PBKDF2 hash. The current Phase 1 interface does not provide account-management or password-change screens. Treat the default credentials as local development/demo credentials; do not expose an instance that uses them to untrusted users.

Phase 2 adds two more sign-in modes: **User** (create an account or sign in; passwords are salted PBKDF2 hashes) and **Guest**.

## Demo corpus

Choose **Explore demo run** from the overview page to load the included synthetic 148-record corpus, or **Load the Phase 2 demo corpus** for 1,100 invented, labeled documents over the 10 suggested classes (use it to try Phase 2 without a Reuters download; the text is not real news).

For your own data, provide a Reuters-21578 subset or another compatible `.sgm`, `.sgml`, `.xml`, `.txt`, or `.csv` collection using the import page. No dataset is bundled with the project.

## Phase 2: search, users and evaluation

Everything reuses the Phase 1 index and the same preprocessing pipeline. The IDF convention is **log2(N / df)** everywhere (index, query weighting, saved metadata, validation).

**Administrator workflow**
1. *Corpus import*: tick "Phase 2 · keep only documents labelled with the classes below" so only documents with at least one chosen TOPICS class are indexed (about 100 per class; use *Start at record* / *Maximum documents*).
2. Generate the index as in Phase 1, then *Corpus and judgments* → **Publish the index** (or upload a saved ZIP that contains the four inverted lists and the metadata). This writes `data/search/` (index, documents, `classes.json`, `config.json`). Export `classes.json` / CSV and generate `qrels.txt` (query ids `<class>-nom` and `<class>-desc`).
3. *Search settings*: weighting model, matching function (Boolean AND/OR on BoW, dot product, cosine, Dice, Jaccard, Euclidean), maximum query terms (reject or truncate), K. Saved to `data/search/config.json`.
4. *Evaluation setup*: write and freeze the 10 Q-desc descriptions (3-8 words) in `queries.json`, choose the minimum or full grid, run. Full non-zero rankings are written as TREC run files (`data/search/runs/`), metrics to `eval.json`.
5. *Evaluation dashboard* (4 required charts, summary table, Boolean table, CSV/JSON/PNG/TREC exports), *Query analysis* (per-query measures, precision/recall at each relevant hit, 11-point interpolation), *Validation lab* (the professor's reference values, run with the real code).

**Search rules** (`core/search.py`): same pipeline for queries and documents; the query vector uses the index weighting (BoW 0/1, F, TF = f / max_f, TF-IDF = tf x idf); out-of-vocabulary terms are ignored and reported; scores come from the inverted lists only; zero-score documents are not returned; ties are broken by ascending NEWID; Euclidean sorts ascending; Boolean is unranked.

**Users**: guests search only; signed-in users mark relevant results (light green `#D4EDDA`), save searches and reopen them without recalculation, download CSV/JSON, and get a persistent history and profile in `data/history/<user>.json`. Test queries (class name or description) are judged automatically from `classes.json` and show P@K.

**Measures** (`core/evaluation.py`, written by hand): P/R/F at K=10 and 20, P@5/10/20, P@k (k=1..50), AP, R-precision, reciprocal rank, nDCG@10 (binary gain), 11-point interpolated precision, MAP and means. Verify at least one configuration with `trec_eval` / `pytrec_eval` and report the differences.

**Tests**: `python tests/test_phase2.py` checks the cosine, dot product, Dice, Jaccard and Euclidean reference values of the 3-document corpus and TD3 exercise 2 (AP 0.5583 / 0.4929, R-precision 0.50 / 0.25).

Not part of Phase 2 (bonus, not implemented): fuzzy Boolean, p-norm and LSI models.
