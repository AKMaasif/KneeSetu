# KneeSetu

KneeSetu (“setu” means bridge) is a phone-friendly demo of an AI-assisted knee osteoarthritis screening and care flow for India and the Gulf. A person answers a short questionnaire and does a 30-second chair-stand test at home. If an X-ray is worth taking, they can send a DICOM file or a photo of the film. A model suggests a Kellgren–Lawrence (KL) grade from 0 to 4 and a heatmap. A doctor confirms or corrects the grade and approves the care plan. The patient does not see a grade or a plan until that approval.

This repository is a working demo for the NeuraViz AI Challenge, aimed at a demonstration by the end of January 2027. It is not a medical device, it has not been validated on patients, and the grades in a default checkout are not clinical.

**KneeSetu does not diagnose. It does not recommend surgery. A doctor is in charge of every grade and every plan.**

## What you can click through

The seeded clinic has fictional people and drawn films, not radiographs.

| Account | Password | What you will see |
| --- | --- | --- |
| `priya@kneesetu.demo` | `demo-kneesetu` | English. Questions, chair-stand, and a film are already with the doctor. |
| `asha@kneesetu.demo` | `demo-kneesetu` | Hindi interface and a case waiting for review. |
| `layla@kneesetu.demo` | `demo-kneesetu` | Arabic, right to left, with a doctor-approved plan. |
| `doctor@kneesetu.demo` | `demo-kneesetu` | Dr. Meera Fernando’s queue, films, grades, and audit log. |

A new patient can register and walk the whole path: questions, 30-second test, file upload, then a doctor decision. The interface language (English, Hindi, or Arabic) follows the switcher. The care plan is written in the language chosen when the account was created.

Layla’s case is the correction example: the demo grade was 3 and the doctor recorded 2. That correction is stored for a later training set. Priya and Asha are still waiting, so you can approve or change a grade yourself.

## What is real, and what is a stand-in

Real in this demo:

- The questionnaire score is an explainable points model. You can see which answers added points. Red-flag answers (fever, a sudden hot swollen knee, a recent injury, or not being able to take weight) skip automatic grading and ask for a clinician the same day.
- The 30-second chair-stand count is scored against age and sex. Ages 60 and over use the ranges published by Rikli and Jones (1999). Ages 18 to 59 use a labelled demonstration estimate, because that paper does not cover them.
- DICOM, JPG, and PNG files are decoded. DICOM uses rescale slope and intercept when those tags exist, and inverts MONOCHROME1. A quality gate rejects images that are tiny, flat, blurred, or badly exposed, and asks for another picture.
- The doctor’s confirmation, correction, referral, and approved plan are stored. Corrections keep the model grade and the doctor’s grade. An audit log records who viewed or changed a case.
- The care plan is general movement and weight guidance, including floor sitting, squatting, and kneeling for prayer. It is stored in the patient’s language only after a doctor approves it.

Stand-in until weights are trained:

- If `services/ml/models/kl_grader.pt` is missing, the grading service stays in **demo mode**. The number depends on the picture, but confidence is capped, the response is labelled as a demo, and the coloured overlay is a saliency sketch. It is not Grad-CAM and it is not a KL grade. The doctor’s screen says so.
- When a checkpoint from `services/ml/train.py` is present, the same service runs `KLNet` and a real Grad-CAM map. That output is still a research score. It is not certified, and a doctor still has to confirm it.
- Joint-space width is not measured. The seed “X-rays” are drawings with the words synthetic demo on them.
- There is no voice input, no reminder schedule, no hospital PACS, and no on-device model.

## Architecture

```text
browser (React, Vite, Tailwind)
    /api  ->  FastAPI  ->  PostgreSQL
                 |
                 +->  grading service (PyTorch)
```

The web app is mobile-first. Arabic sets `dir="rtl"` on the document. The API never puts a model grade in a patient response. Heatmaps are doctor-only. Images sit on a docker volume. Passwords are hashed with PBKDF2. Sessions are signed JWTs. The demo secret is in `.env.example` and must be changed before any shared deployment.

```mermaid
flowchart LR
  patient[Patient] --> questions[Questionnaire]
  questions --> stands[Chair-stand]
  stands --> film[X-ray upload]
  film --> model[KL grade and heatmap]
  model --> doctor[Doctor confirms or corrects]
  doctor --> plan[Care plan in the patient's language]
  questions -->|red flags| clinic[Urgent clinical review]
```

## Run it

Docker Compose is the intended way to run the full stack.

```bash
docker compose up --build
```

Open <http://localhost:8080>. The API is also on port 8000. The first image build downloads a CPU build of PyTorch, so it is large and slow. Postgres, the API, and the grading service must become healthy before the site is useful. Demo accounts are created on first API startup.

The grading service looks for `/models/kl_grader.pt`, which is the host folder `services/ml/models`. Leave that file absent to stay in demo mode. After training, put the checkpoint there and recreate the `ml` service.

To run the tests on a machine that already has the Python packages:

```bash
pip install -r services/api/requirements-dev.txt
pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
pip install -r services/ml/requirements-dev.txt
make test
```

API tests use SQLite in memory and a fake grader. ML tests build a tiny network, a tiny DICOM file, and a fake dataset folder. They do not download a Kaggle archive.

For front-end work without Compose, run the API and the grading service yourself and then `npm run dev` inside `apps/web`. Vite proxies `/api` to `http://127.0.0.1:8000`.

## Train a KL model

The training script expects class folders `0` through `4`, which is the layout of the public Kaggle set [Knee Osteoarthritis Dataset with Severity Grading](https://www.kaggle.com/datasets/shashwatwork/knee-osteoarthritis-dataset-with-severity). The proposal also cites the OAI-derived mirror [tommyngx/kneeoa](https://www.kaggle.com/datasets/tommyngx/kneeoa). Names such as `0Normal` are accepted. A single wrapping folder inside the zip is accepted.

Each archive has its own licence. Read it before you download, and check it again before any commercial use. The Osteoarthritis Initiative itself is not a Kaggle licence: access is through the [NIMH Data Archive](https://nda.nih.gov/oai) and a data-use certification. MOST is requested from the NIA Aging Research Biobank. Do not commit images or weight files. Both are gitignored.

```bash
kaggle datasets download -d shashwatwork/knee-osteoarthritis-dataset-with-severity -p data/raw
unzip data/raw/*.zip -d data/knee-kl
python services/ml/train.py --data data/knee-kl --epochs 15 --out services/ml/models/kl_grader.pt
```

If the archive has `train` and `test` but no `val`, the script holds out 10 percent of `train` by class. The loss is cross-entropy plus an ordinal penalty, so grade 3 sits nearer grade 2 than grade 0. Class weights follow how often each grade appears. Augmentations imitate a photo of a film: tilt, blur, uneven brightness, and a glare spot. The checkpoint records that it is a research file and not a medical device.

Public films are mostly from studies in the United States. A model trained only on them can behave differently on a phone photo from a clinic in India or the Gulf. This demo does not claim an accuracy number. Agreement with radiologists has to be measured on local images, with ethics approval, before anyone quotes one.

## Questionnaire and chair-stand

The questions were written for this project. They cover pain, stiffness, grinding, swelling, tenderness, and everyday function, including squatting and kneeling. A pattern close to the usual clinical picture of knee osteoarthritis (pain plus several of age, brief morning stiffness, crepitus, and joint-line tenderness) can raise the level. The wording is not KOOS, WOMAC, or any other copyrighted form, and the score has not been validated as a diagnostic test.

Chair-stand bands for ages 60 and over follow Rikli RE, Jones CJ. Functional fitness normative scores for community-residing older adults, ages 60–94. *Journal of Aging and Physical Activity*, 1999. The count is “average” inside the published range. The under-60 bands are marked `demo_estimate_under_60` in the API. The published table is split into women and men; any other answer is stored and left for a clinician instead of being forced into one row.

## Care plans

Plans are templates in English, Hindi, and Arabic. The doctor can edit the summary, the weight note, and the notes on floor sitting, squatting, and prayer before approving. Severe grades drop the small wall squat and shorten the doses. A referral stores a short clinic message instead of an exercise list. Prayer advice is movement advice: a person who cannot kneel comfortably can pray seated. It is not a religious instruction.

Nothing here is a diet prescription or a surgical opinion.

## Privacy in this demo

The production plan is consent in the patient’s language, the minimum data, de-identification before training, encryption, and storage in the country where the data was collected, with an audit log. This demo is local. Files sit in a Docker volume in the clear, the JWT secret is a development value, and there is no account-deletion endpoint yet. Do not load real patient films into it.

## Licence and libraries

KneeSetu is released under the MIT licence, copyright 2026 Mohammed Aasif. See `LICENSE`.

The project depends only on licences that allow this use. The application code stays MIT. Libraries that use LGPL or the SIL Open Font License stay under those licences; they are used unmodified.

| Piece | Licence |
| --- | --- |
| React, React DOM, React Router, i18next, react-i18next, Vite, Tailwind CSS, PostCSS, Autoprefixer, Fontsource packages | MIT |
| TypeScript, python-multipart | Apache-2.0 |
| FastAPI, Pydantic, SQLAlchemy, PyJWT, pytest | MIT |
| Uvicorn, Starlette, HTTPX, NumPy, PyTorch, pydicom | BSD-3-Clause |
| Pillow | MIT-CM |
| psycopg | LGPL-3.0 |
| Literata, Source Sans 3, Noto Sans Devanagari, Noto Sans Arabic | SIL Open Font License 1.1 |
| PostgreSQL | PostgreSQL License |
| Nginx | BSD-2-Clause |

## Roadmap

1. Train `KLNet` on a public KL dataset and publish a model card with the checkpoint, including how often each grade was present. Keep demo mode as the fallback when weights are absent.
2. Add a joint-space measurement only after the grading model is checked against radiologists.
3. Replace the under-60 chair-stand bands with a published adult reference, and have clinicians review the Hindi and Arabic wording.
4. Retrospective read of anonymised local films, including phone photos of the same films, after ethics approval. Report agreement separately by sex, age, BMI, and how the image was captured.
5. A small clinic pilot: time to a doctor’s decision, whether people keep doing the exercises, and repeat chair-stand counts.
6. Only after that, the quality system and regulatory filings the proposal describes for India and the Gulf. A questionnaire with general exercise advice may sit in a lower risk class than X-ray grading. That has to be confirmed with each regulator, not assumed.

Mohammed Aasif, University of Ruhuna. The idea and this implementation are original to this project.
