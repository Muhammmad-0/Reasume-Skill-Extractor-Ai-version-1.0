# AI Resume Skill Extractor (neural network from scratch)

Extracts technical and soft skills from PDF/DOCX resumes with a **neural network
written from scratch in NumPy and trained by you**, then compares them with job
requirements and shows a matching percentage. No spaCy, no pretrained model.

## How the AI works
1. `train_data.py` generates labeled sentences (text + where the skills are).
2. `tokenizer.py` splits text into words and describes how each word looks.
3. `neural_model.py` is the network: word embeddings, one hidden layer,
   softmax output, with forward pass, backpropagation and the Adam optimizer
   all written by hand. It tags every word as O / B-TECH / I-TECH / B-SOFT / I-SOFT.
4. `train_model.py` trains it and prints precision / recall / F1 on test
   sentences it has never seen (including skills never used in training).
5. `skill_extractor.py` runs the trained network on a resume or job text.
   `skills_database.json` only gives each skill one standard name.

## Easiest way (Windows)
Double-click `run.bat`. It installs everything, trains the model once and starts the app.

## Manual
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python create_samples.py
    python train_model.py
    python test_modules.py
    python -m streamlit run app.py

## Files
- run.bat: one-click setup and start (Windows)
- app.py: Streamlit interface and results dashboard
- ui_components.py: the design: animated hero, score rings, field tiles, skill chips, tabs styling (pure CSS)
- scoring.py: calculates the Resume Score (0-100)
- experience.py: finds "4 years" / "3 months" and links them to skills (rules, not AI)
- resume_parser.py: file validation and text extraction (in memory)
- tokenizer.py: splits text into tokens and computes word-shape clues
- train_data.py: creates the labeled training data
- neural_model.py: the neural network (NumPy) and evaluation code
- train_model.py: trains and saves the model into model/
- skill_extractor.py: loads the model, extracts and classifies skills
- job_matcher.py: matched/missing skills and matching percentage
- skills_database.json: skill names and spellings
- create_samples.py / test_modules.py: sample files and checks
- .streamlit/config.toml: 5 MB upload limit, usage stats off

## Interface
Results appear in four tabs (Overview, Skills, Experience, Job Match). A loading
animation shows while the AI reads the resume, the score ring counts up (with
confetti for 80+), skills are coloured by field, and the skill list can be
downloaded as CSV. Results stay on screen until you press "Clear results".
Only the results are kept in memory, never the resume text. Needs Streamlit 1.41+.

## Skills database and fields
`skills_database.json` holds ~225 technical and ~28 soft skills with their
spellings, grouped into fields: Software & IT, Business & Finance, Shop/Retail/
Hospitality, Medical & Healthcare, Civil & Construction, Mechanical & Electrical,
and Education/Creative/Other. To add skills: add a name with its spellings,
list it under its field in "domains", delete the `model` folder and run
`python train_model.py` again.

## Experience
`experience.py` finds durations such as "4 years of sales", "Python (2 years)"
or "6+ years of experience", links each to the nearest skill in the same
sentence, and compares them with durations asked for in the job description.

## Resume Score
With a job description: technical skills 35 + soft skills 20 + job match 45.
Without one: technical 60 + soft 40. 8 technical and 5 soft skills earn full
points. The score counts skills only, not layout, grammar or experience.

## Improve the model
Add skills or sentence patterns in train_data.py, then run train_model.py again.

## Security
Only PDF/DOCX; 5 MB limit; content validated; files processed in memory and
never saved; no external services; no stack traces shown; resume text is data,
never executed; no eval()/exec(); the model is saved as plain numbers (.npz,
pickle disabled) and JSON; no secrets in code.

## Limitations
Trained on generated sentences, so it works best on wording similar to the
training patterns, and it is weaker on skills it never saw. It cannot detect
negation ("no Java experience"). Scanned (image) PDFs are not supported.
