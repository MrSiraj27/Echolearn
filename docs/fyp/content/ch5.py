"""Chapter 5: Implementation."""

SM2 = '''def update_card_after_review(card, quality):
    if quality < 3:                   # forgotten: start the card over
        card.repetitions = 0
        card.interval_days = 1
    else:
        if card.repetitions == 0:
            card.interval_days = 1
        elif card.repetitions == 1:
            card.interval_days = 6
        else:
            card.interval_days = round(card.interval_days * card.ease_factor)
        card.repetitions += 1

    q = 5 - quality
    card.ease_factor = max(1.3, card.ease_factor + 0.1 - q * (0.08 + q * 0.02))
    card.next_review_date = date.today() + timedelta(days=card.interval_days)'''

FUSION = '''scores = defaultdict(float)
for ranked_list in ranked:        # dense lists plus the BM25 list
    for rank, chunk in enumerate(ranked_list):
        scores[_key(chunk)] += 1.0 / (60 + rank)    # k = 60
fused = sorted(scores, key=scores.get, reverse=True)

# exact reference matches and their continuation always come first
merged = pinned + [by_key[k] for k in fused]'''

BLOCKS = [
    ("h1", "Chapter 5: Implementation"),
    ("h2", "5.1 Overview"),
    ("p", "This chapter details the implementation of the system, feature by feature, together with the challenges "
          "met. All code is in one repository, which contains a backend (FastAPI), a frontend (Next.js), a "
          "flutter_app folder, and small deployment and setup folders. At the end of the project it held around "
          "21,700 lines of Python, 18,800 lines of TypeScript and 4,300 lines of Dart, in 58 commits made between "
          "31 August and 16 November 2026."),

    ("h2", "5.2 Backend implementation"),
    ("h3", "5.2.1 Project structure"),
    ("p", "Features are separated into packages, each with its own endpoints, schemas and, where needed, background "
          "jobs: auth, documents, folders, workspaces, chats, quizzes, study, tutor, practice, revision, voice, users, "
          "analytics and admin. Language-model and retrieval code is in a shared rag package; configuration, "
          "security and quotas are in core; and the SQLAlchemy database models are in models. Configuration is "
          "loaded into one settings object from environment variables, and a fixed requirements file keeps "
          "installations consistent."),
    ("h3", "5.2.2 Model access and fallback"),
    ("p", "All language-model calls go through one function. Groq is tried first, and the provider, purpose, "
          "duration and success of the call are recorded in the api_call_logs table. If an error occurs or the reply "
          "is empty, a second attempt is made with Gemini. Empty replies can happen because the gpt-oss models "
          "reason before they answer, and with a long prompt even a small token allowance can be used up entirely by "
          "reasoning; short internal prompts therefore ask for a low reasoning effort. Answers are obtained from Groq "
          "with a streaming call, and if a stream is interrupted, the request is repeated without streaming so that "
          "the user still receives an answer."),
    ("h3", "5.2.3 Document processing"),
    ("p", "The upload step only checks the file type and the size permitted by the plan, stores the file, and adds "
          "a document row with the status uploaded. A background function handles the rest. A semaphore limits "
          "parsing to one job at a time, since parsing and embedding use a lot of memory and the target host is "
          "small. The parser depends on the file type: pdfplumber for PDFs (text and tables), python-docx and "
          "python-pptx for Office files, simple readers for text and CSV, RapidOCR for images, and faster-whisper "
          "for audio and video."),
    ("p", "In a PDF, a page is treated as empty when it holds fewer than 20 characters of text. OCR runs only when at "
          "least half of the pages are empty, which distinguishes a scanned book from an ordinary PDF that just has "
          "a blank cover. OCR works at 150 dpi within a 240-second budget per document; pages past that budget are "
          "kept without text so the document is still usable. Tables are detected on every page and converted to "
          "Markdown, with each table stored as one chunk. The parsed text is also saved to disk as JSON alongside "
          "the original file."),
    ("p", "Errors are explained in terms a student can act on. A password-protected PDF, a corrupted file, a file "
          "with no readable text, a failed download from a video link, an indexing failure and a job cut short by a "
          "restart each produce their own error_message on the document. A file from which no text at all can be "
          "extracted is now marked failed, instead of becoming ready with nothing in it to search. Before chunking, "
          "the text is cleaned of placeholder glyph codes such as \"(cid:1127)\" and of bare URL footer lines. A "
          "retry reuses the text saved by the previous attempt and redoes only the indexing step, reducing minutes "
          "of re-transcription on the small host to seconds."),
    ("h3", "5.2.4 Retrieval and answering"),
    ("p", "Chunks are embedded sixteen at a time with the all-MiniLM-L6-v2 model running on the ONNX runtime. Search "
          "is handled by a hybrid function that first builds an in-memory BM25 index from the stored chunks of the "
          "chat's documents and caches it for five minutes. If a collection exceeds 25,000 chunks, the index is not "
          "built and the system uses vector search alone. The three result lists are combined as shown in the "
          "excerpt below."),
    ("code", FUSION),
    ("p", "The reference lookup is intentionally straightforward. When a question includes a reference word "
          "(number, chapter, section, exercise, question and so on) together with a number, that number is looked "
          "up where it is printed in square brackets, the main numbering style of the items. Matches in other forms, such as \"12 - (3)\", are placed "
          "after the main match so that the model can refer to them. For the matching chunk, the chunks that follow "
          "it on the same page and the opening chunks of the next page are added too, and every chunk is labelled "
          "in the prompt (\"exact match\", \"continues the exact match\") so the model reads them in sequence. The "
          "prompt context is limited to 9,000 characters to stay within the provider's per-minute token limit, and "
          "pinned chunks are placed first so they are never cut."),
    ("h3", "5.2.5 Authentication, quotas and rate limiting"),
    ("p", "Passwords are hashed with bcrypt via passlib, and both access and refresh tokens are signed with HS256. "
          "Email-verification and password-reset tokens are random URL-safe strings kept in a table with an expiry "
          "time and a used flag, so each link works only once. Usage is recorded as rows in a usage_events table and "
          "checked against the effective limits (the plan combined with any per-user overrides) before any costly "
          "action starts. A lightweight in-memory rate limiter guards login and verification resends. It is cleared "
          "whenever the process restarts, which is acceptable for a single-instance deployment and is noted among "
          "the limitations."),
    ("h3", "5.2.6 Spaced repetition"),
    ("p", "Flashcard scheduling implements the SM-2 formulas exactly. The interface has three buttons, Forgot, Hard "
          "and Easy, sent as qualities 1, 3 and 5. Each card begins with an ease factor of 2.5, which can never fall "
          "below 1.3. By default a daily session shows up to 25 cards (users can choose between 5 and 50), starting "
          "with the most overdue and most difficult. The listing below uses shortened names."),
    ("code", SM2),
    ("h3", "5.2.7 Tutor engine"),
    ("p", "The tutor is implemented as a pure engine that operates on plain dictionaries without touching the "
          "database; the routes load the state, run the engine and store whatever changed. This made the hint "
          "ladder easy to test on its own. The session plan (the concepts and a question for each) is generated by "
          "a single model call at the start and saved with the session, so a provider outage mid-lesson loses "
          "nothing. A student may stop a session early and still get a summary plus flashcards for the concepts "
          "they had not yet mastered."),

    ("h3", "5.2.8 Explanations and answer feedback"),
    ("p", "The selection explainer is a compact module of pure functions that classify the selection, extract the "
          "surrounding window from the page, assemble the prompt and validate the reply, along with one function "
          "that calls the model and retries once if the response is not valid JSON. The route checks ownership and "
          "the message quota, and the quota is charged only after an explanation succeeds. Answer ratings are kept "
          "in a message_feedback table with one row per user per answer; an admin endpoint reports the totals for "
          "each rating and the most recent rated answers alongside the questions that produced them, so retrieval "
          "and answer quality can be reviewed."),
    ("h3", "5.2.9 Reliability measures"),
    ("p", "A code review revealed several statuses whose permitted changes had only been implied. These are now "
          "explicit: a lifecycle module controls study-plan and study-session transitions and is shared by the plan "
          "routes and the automatic completion after a quiz; moderation reports can be resolved only once; and an "
          "administrator can retry a document only when it has failed or finished, never while parsing is still "
          "under way. On start-up the server marks all interrupted jobs as failed: voice-clone jobs, revision "
          "sheets, practice papers, past-paper analyses and documents. If the voice-cloning provider reports an "
          "account-level issue (an invalid key, no remaining credit or a model limit), cloning is suspended for 30 "
          "minutes, users see a clear message, and answers are read in the standard voice instead. An admin page "
          "runs each indexing step against the live server and reports which one fails, which exposed a deployment "
          "problem with the vector store in a single click."),

    ("h2", "5.3 Frontend implementation"),
    ("h3", "5.3.1 Structure"),
    ("p", "The Next.js app keeps its screens under app/ in route groups and its reusable parts under components/. "
          "Common logic sits in lib/: the API helper (with the token-refreshing fetch), the authentication context, "
          "the chat store, the reader's text formatter, a speech-recognition hook and the type definitions. The "
          "figures in this section are screenshots of the live application, signed in with a local test account "
          "that has the book Mathematics for Machine Learning [[mml]] uploaded, so no real student's documents are "
          "shown."),
    ("h3", "5.3.2 Dashboard and documents"),
    ("p", "The dashboard ({fig:ui_dashboard}) follows the layout prepared by the team's designer: a greeting, four "
          "quick actions (upload, new chat, open the reader, start the tutor), recent documents with their status, "
          "today's study plan, a reader for the chosen document and an AI assistant panel. Picking a document from "
          "the list opens it in the reader; highlighting text in the reader shows its explanation in the assistant "
          "panel; and the assistant's Sources tab jumps the reader to a cited page. The documents page "
          "({fig:ui_documents}) lists every file with its full name, size, date and status, offers status and "
          "folder filters and drag-and-drop upload, and provides a menu per document for reading, chatting, "
          "tutoring, revision sheets, searching, renaming, moving, retrying and deleting."),
    ("fig", "ui_dashboard", "ui_dashboard.png", "Dashboard of the running application", 6.25),
    ("fig", "ui_documents", "ui_documents.png", "Documents page with status, size and per-document actions", 6.25),
    ("h3", "5.3.3 Reader and explanations"),
    ("p", "The reader ({fig:ui_reader}) displays the reconstructed text of each page on a centred sheet, with the "
          "detected sections and the list of pages on the left. Highlighting text reveals an Explain with AI button, "
          "and the explanation panel then shows the selection, a plain explanation, key points, an example, hard "
          "terms, the pages used and suggested follow-up questions. On a laptop the panel slides over the text, and "
          "on a phone it turns into a bottom sheet."),
    ("fig", "ui_reader", "ui_reader_explain.png", "Reader with an explanation of a selected term", 6.25),
    ("h3", "5.3.4 Chat"),
    ("p", "In the chat, answers appear gradually as they are generated. Beneath every answer the student finds "
          "Listen, Copy, the cited sources and the three rating buttons, while less common actions (explain in Urdu "
          "or Roman Urdu, teach me this, save as flashcard, regenerate) sit in a labelled More menu to keep the row "
          "uncluttered ({fig:ui_chat}). If the documents lack the answer, the app says so and lists no sources "
          "({fig:ui_notfound})."),
    ("fig", "ui_chat", "ui_chat_cited.png", "Cited answer with its sources open", 6.25),
    ("fig", "ui_notfound", "ui_chat_notfound_new.png", "Answer when the information is not in the document", 6.25),
    ("h3", "5.3.5 Voice and language"),
    ("p", "Voice input relies on the browser's own speech recognition, so dictated audio is never uploaded. Spoken "
          "answers are generated on the server by Piper and sent back as audio, with caching so the same text is "
          "never synthesised twice. To clone a voice, the student either records a sample in the browser (with "
          "pause and resume, a live waveform and a timer) or uploads one, plays it back, and must confirm that it is "
          "their own voice or that they have permission before uploading; the server refuses samples lacking this "
          "confirmation ({fig:ui_voice}). Recordings that are silent, too short or too long are rejected before "
          "upload. A student can keep up to five named voices, choose which one is selected, and switch voice under "
          "any answer in chat; the chosen sample is sent with each reading to Fish Audio, which clones it on the fly, "
          "so no voice model has to be stored on the provider's side. Urdu and Roman Urdu explanations appear below the English answer, with right-to-left layout for "
          "Urdu script."),
    ("fig", "ui_voice", "ui_voice_settings.png", "Voice settings with in-browser recording", 6.25),
    ("h3", "5.3.6 Study tools"),
    ("p", "The tutor start screen ({fig:ui_tutor}) asks for a topic, the documents to study from, a level and a "
          "language, and lists earlier sessions with the number of concepts mastered. During a session the tutor "
          "displays the current concept along with the Hint, Just tell me and Skip controls. Quizzes and the daily "
          "flashcard review share a single page ({fig:ui_quizzes}). The study plan screen sets out the sessions up "
          "to the exam date, and practice papers and revision sheets each have dedicated pages carrying a note that "
          "they are AI-generated study aids; revision sheets download as PDFs generated on the server."),
    ("fig", "ui_tutor", "ui_tutor_start.png", "Tutor mode start screen", 6.25),
    ("fig", "ui_quizzes", "ui_quizzes.png", "Quizzes and daily review", 6.25),
    ("h3", "5.3.7 Responsive layout, administration and mobile client"),
    ("p", "Each screen was checked at phone, tablet, laptop and wide-monitor widths. On a phone the navigation rail "
          "collapses into a drawer and the dashboard panels stack ({fig:ui_mobile}). The admin console is a set of "
          "pages under /admin with a separate login. It lists users and lets an administrator block or unblock an "
          "account, change its plan, set per-user limit overrides, reset usage, add notes, verify an email by hand, "
          "or sign in as the user for support purposes (recorded in the audit log). Further pages handle plans and "
          "their limits, reported content, system health including the search-index check, and platform settings. "
          "The Flutter client uses the same API for sign-in, document upload, chat, study features and voice "
          "settings."),
    ("fig", "ui_mobile", "ui_mobile.png", "Dashboard on a phone-sized screen", 2.6),

    ("h2", "5.4 Key implementation challenges"),
    ("h3", "5.4.1 Running on a very small host"),
    ("p", "Our first version computed embeddings with sentence-transformers on PyTorch. PyTorch by itself added "
          "around 400 MB to the process, which caused no trouble on a development machine but consistently crashed "
          "the process on a 512 MB free host at the first upload. Switching to the same model through ONNX Runtime "
          "(fastembed) produced numerically identical vectors in our test (cosine similarity of 1.0 on sample "
          "sentences) using a fraction of the memory. Even so, the default batch size of 256 still climbed to about "
          "1.2 GB on a long document, whereas a batch of 16 peaked near 280 MB. OCR caused a similar issue: loading "
          "the OCR engine for every PDF was enough to exhaust memory, so it now runs only when most pages contain no "
          "text."),
    ("h3", "5.4.2 Numbers are invisible to embeddings"),
    ("p", "The most revealing problem appeared late in the project, when we tried the system on the 417-page "
          "textbook Mathematics for Machine Learning. Questions in everyday language worked, but a question quoting "
          "the book word for word, or asking for a numbered item such as \"Example 4.7\", frequently received \"I "
          "couldn't find this in the document\" even though the passage was indexed. The cause lay in retrieval: an "
          "embedding model represents what a text is about, many passages in a textbook share the same topic, and a "
          "number such as 4.7 carries almost no meaning. With dense search alone, the quoted passage was found for "
          "only 23 of 60 such questions and the numbered item for only 6 of 60. On top of that, an item can continue "
          "across a page break, so even a correct hit sometimes returned only half of it. The solution is the "
          "hybrid retrieval set out in Section 5.2.4; Chapter 6 evaluates it on the same book, where it lifted exact "
          "passage retrieval from 23 to 60 out of 60."),
    ("h3", "5.4.3 Rate limits and empty replies"),
    ("p", "On our plan, the answer model is limited to 8,000 tokens per minute. An early version of the hybrid "
          "retrieval sent more context and reached that limit within two questions, after which the Gemini fallback "
          "took over. Limiting the context to 9,000 characters and giving pinned passages priority resolved this "
          "without dropping the exact match. The empty-reply issue described in Section 5.2.2 was discovered in the "
          "same way."),
    ("h3", "5.4.4 Cookies across domains"),
    ("p", "When deployed, the web client and the API are served from different domains. A refresh cookie set with "
          "SameSite=Lax is never included in a cross-site request, so the session quietly ended on every page reload "
          "after the 15-minute access token was gone. Switching to SameSite=None with Secure, and restricting the "
          "cookie to the /auth path, solved the problem."),

    ("h3", "5.4.5 Text that is easy to search is hard to read"),
    ("p", "Text extracted from PDFs suits search well but reads badly: a line break after every printed line, the "
          "chapter title on every page and page numbers in the middle of sentences. Displaying it as-is made the "
          "reader look broken. The formatter described in Section 4.6.3 reconstructs paragraphs, headings and code "
          "blocks in the browser while leaving the stored text untouched, so retrieval and citations are "
          "unaffected."),
    ("h3", "5.4.6 Differences between the local and the deployed system"),
    ("p", "Two issues surfaced only after deployment. Uploads that succeeded locally failed online during indexing, "
          "because the deployed backend keeps vectors in Qdrant Cloud, which local testing never used, and the free "
          "cluster had become unavailable; we added the admin health check so the failing step and its error are "
          "shown directly. Separately, the voice-cloning provider began rejecting new voice models once the account "
          "hit its limit; this is now reported clearly and the standard voice is used instead. Both cases taught us "
          "to test the deployed configuration and not just the local one."),
    ("h3", "5.4.7 Expired sessions during streaming"),
    ("p", "Students reported seeing \"Invalid or expired token\" when sending a question after spending a while in "
          "the app. The shared API helper already refreshed expired tokens, but the streamed chat request, uploads, "
          "exports and audio requests were calling the browser's fetch directly. They all now go through one helper "
          "that refreshes and retries, and tokens are also refreshed in the background."),

    ("h2", "5.5 Deployment"),
    ("p", "The repository contains a Render blueprint for the backend that installs the requirements and applies "
          "the Alembic migrations during the build, while the frontend deploys to Vercel with the API address "
          "passed in as an environment variable. PostgreSQL can run on a free Neon or Supabase instance. Since the "
          "free web host lacks a persistent disk, the vector store can be moved to Qdrant Cloud by setting two "
          "environment variables. For self-hosting, a Docker Compose file with a Caddy reverse proxy is included. "
          "Secrets (the database URL, provider keys and the JWT secret) are supplied as environment variables and "
          "are kept out of the repository. Appendix A gives the steps for a local installation."),
]
