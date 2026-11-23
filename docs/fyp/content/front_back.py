"""Front matter strings and the appendices."""
import importlib.util
import os

TITLE = "EchoLearn: A Document-Grounded AI Study Assistant"
GROUP_ID = "Group ID: BSCS-F25-________"
SUPERVISOR = "Mahreen Tariq"
MEMBERS = [
    ("03-134231-058", "Siraj Sadiq"),
    ("03-134231-043", "Ibrahim Abdul Sami"),
    ("03-134231-045", "Jarrar Hussain"),
]
COVER_DATE = "November 2026"
CERT_DATE = "Date: November 2026"

DEDICATION = ("Dedicated to our families, who tolerated our late nights and the laptops at the dinner table, and to "
              "every student who has spent an hour hunting for one page.")

ACK = [
    "We are thankful to everyone who supported us in completing this project. Our special thanks go to our "
    "supervisor, Ms Mahreen Tariq, for her guidance and patience, and for the questions that pushed us to test what "
    "we would otherwise have taken for granted.",
    "We are also grateful to our parents, siblings and friends for their encouragement, and to the students who "
    "tried early versions of EchoLearn and told us honestly what did not work.",
]

ABSTRACT = (
    "EchoLearn is a study support system. Users can provide PDF, Word, PowerPoint, text, spreadsheet, image, audio "
    "and video files. The text within these is extracted (OCR is performed on scanned documents and Whisper on "
    "audio) and indexed. The user can ask a question by text or voice and get an answer that cites the pages it "
    "came from; if the answer cannot be found in the documents, this is indicated. Within a document, any word, "
    "sentence or equation can be highlighted and a simple explanation is given based on the surrounding text. "
    "Quizzes, flashcards (scheduled with the SM-2 algorithm), study plans, tutoring (with hints of increasing "
    "strength), revision sheets and practice papers can be created from the content, and any answer can be "
    "explained further in Urdu or Roman Urdu. The application is built with Next.js for the front end, FastAPI and "
    "PostgreSQL for the back end, and Flutter for the mobile client. Answers are produced by open-weight models on "
    "Groq, with a fallback to Gemini. As we could not find exact passages and numbered items using semantic "
    "similarity alone, we combined vector search with keyword search (BM25) and a reference lookup, merged with "
    "reciprocal rank fusion. On the 417-page textbook Mathematics for Machine Learning, this increased exact "
    "passage matches from 23/60 to 60/60, at a cost of approximately 1 ms per query. For the same textbook "
    "(processed in about 2 minutes), every answer the system gave cited a correct page, and every unanswerable "
    "question that reached the model was declined. A suite of 76 automated tests confirms that security, usage "
    "limits, spaced repetition, chunking, status changes, the document reader and the API all work correctly. "
    "Because the system is deployed on free-tier hosting, its main limitation is the model providers' rate limits. "
    "A formal study with users is planned as future work."
)

# ------------------------------------------------------------------------------------------
_HERE = os.path.dirname(os.path.abspath(__file__))
_PROMPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_HERE))), "backend", "app", "rag", "prompts.py")


def _load_prompts() -> dict:
    spec = importlib.util.spec_from_file_location("echolearn_prompts", _PROMPTS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {"grounding": mod.GROUNDING_SYSTEM_PROMPT, "analysis": mod.QUERY_ANALYSIS_PROMPT}


def appendices() -> list:
    prompts = _load_prompts()
    return [
        ("h1", "Appendices", {"numbered": False}),
        ("h2", "Appendix A: System Installation and Setup Guide"),
        ("h3", "A.1 Prerequisites"),
        ("p", "Python 3.11 or newer, Node.js 18 or newer, a PostgreSQL database (local or hosted), FFmpeg for audio "
              "and video, and API keys for Groq and for Gemini (the fallback model). Optional: the Piper voice "
              "model file for spoken answers, a Fish Audio key for voice cloning, and an email provider key for "
              "verification emails."),
        ("h3", "A.2 Installation steps"),
        ("ol", [
            "Clone the repository.",
            "From the repository root run: npm install. This installs the frontend packages, creates the backend "
            "virtual environment, installs the pinned requirements and copies the example environment files.",
            "Open backend/.env and set DATABASE_URL, JWT_SECRET, GROQ_API_KEY and GEMINI_API_KEY, and FFMPEG_PATH "
            "if FFmpeg is not on the PATH.",
            "Create the database tables: cd backend, then run python -m alembic upgrade head inside the virtual "
            "environment.",
            "Start the backend from the repository root with: npm run dev:backend. It listens on port 8000.",
            "Start the frontend in a second terminal with: npm run dev:frontend. Open http://localhost:3000.",
            "Optional: run the tests from the backend folder with: python -m unittest discover -s tests -t .",
        ]),
        ("h2", "Appendix B: Prompts"),
        ("p", "The first prompt is the system prompt that governs answers. {context} is replaced by the retrieved "
              "excerpts. The second prompt prepares a question for retrieval."),
        ("h3", "B.1 Answer system prompt"),
        ("code", prompts["grounding"].strip()),
        ("h3", "B.2 Query analysis prompt"),
        ("code", prompts["analysis"].strip()),
        ("h2", "Appendix C: Usability Questionnaire"),
        ("p", "This questionnaire is the instrument prepared for a future user study. It has not been "
              "administered, so no results from it appear in this report."),
        ("p", "Section 1: Usability (rate 1 to 5; 1 = strongly disagree, 5 = strongly agree)"),
        ("ul", [
            "The interface was easy to use without guidance.",
            "I could find all the features I needed.",
            "Uploading my files was straightforward and I understood their status.",
            "The answer appeared quickly enough.",
        ]),
        ("p", "Section 2: Answers and trust (rate 1 to 5)"),
        ("ul", [
            "The answers were relevant to my question.",
            "The cited pages supported the answer.",
            "I opened the source page to check an answer.",
            "When the system said it could not find something, that was the right response.",
        ]),
        ("p", "Section 3: Study features (rate 1 to 5)"),
        ("ul", [
            "The quizzes matched what I was studying.",
            "The daily review helped me remember the material.",
            "The study plan was realistic for the time I had.",
            "The tutor's hints were helpful without giving the answer away too early.",
            "The Urdu or Roman Urdu explanation was accurate and clear.",
        ]),
        ("p", "Section 4: Open questions"),
        ("ul", [
            "What was most useful?",
            "What was frustrating or confusing?",
            "What one feature would you add?",
        ]),
        ("h2", "Appendix D: Retrieval Evaluation Protocol"),
        ("ul", [
            "Document: Mathematics for Machine Learning, 417 pages, 1,226 chunks (about 1,000 characters, 150 "
            "overlap), uploaded through the application as the local test account.",
            "Random seed 2026. Concept questions: 20 fixed questions; correct pages are those holding the "
            "defining heading (pages 15 to 399), and a hit is within one page.",
            "Numbered labels: 60 drawn from the 221 Example, Definition and Theorem labels in the book, asked "
            "as \"What does {label} say?\"; a hit is a returned chunk containing the label, ignoring spaces.",
            "Phrase queries: 60 chunks with more than 400 characters; five consecutive words longer than three "
            "letters were taken from each.",
            "Depth: the top 8 chunks. System A: dense search. System B: hybrid retrieval with one phrasing (no "
            "language model in the loop).",
            "Metrics: correct page or chunk retrieved (strict); all five words present in any returned chunk "
            "(lenient); median time per query after warm-up.",
            "Answer evaluation (evidence/eval_mml.py): 22 answerable and 8 unanswerable questions through the "
            "full pipeline, 25 seconds apart, plus three Explain with AI selections.",
        ]),
    ]
