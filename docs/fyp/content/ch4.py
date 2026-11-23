"""Chapter 4: System design and architecture (includes the requirements)."""

BLOCKS = [
    ("h1", "Chapter 4: System Design and Architecture"),
    ("h2", "4.1 Overview"),
    ("p", "This chapter details the structure of the EchoLearn system and the reasoning behind it. The system "
          "requirements are discussed first, followed by the architecture, database, API and web client. Finally, "
          "the two most important AI processes are described: turning a document into searchable text, and turning "
          "a question into an answer with citations."),

    ("h2", "4.2 System requirements"),
    ("h3", "4.2.1 Functional requirements"),
    ("p", "The functional requirements are listed in {tbl:frs}. Each requirement has corresponding routes and "
          "screens, and the identifiers are referred to again in the testing chapter."),
    ("table", "frs", "Functional requirements",
     ["ID", "Requirement"],
     [
         ["FR-01", "Users can register with a name, email address and password (minimum 8 characters), and must "
                   "then verify their email through a link that is valid for 24 hours."],
         ["FR-02", "Users can log in and stay logged in through a refresh token. Forgotten passwords can be reset "
                   "through an emailed link."],
         ["FR-03", "Users can upload PDF, Word, PowerPoint, text, CSV, image, audio or video files, or add a video "
                   "from a link. Uploads are subject to the limits of the user's plan."],
         ["FR-04", "While files are being processed (parsed, OCR'd, transcribed, chunked and embedded), the user "
                   "can see their progress. If there is a problem, the user is told the reason and can retry "
                   "processing."],
         ["FR-05", "When a document is ready, it comes with a summary and suggested questions."],
         ["FR-06", "Documents can be organised into folders and further grouped into workspaces."],
         ["FR-07", "Users can chat about one document, a folder or a workspace and receive a streamed response "
                   "with page or timestamp citations."],
         ["FR-08", "If the documents do not contain the required information, the user is told so and no sources "
                   "are shown."],
         ["FR-09", "Users can search within a document and go to a cited page with the relevant passage "
                   "highlighted."],
         ["FR-10", "Users can ask questions by voice and listen to the responses. Optionally, responses can be "
                   "spoken in the user's own voice (recorded in the browser) once consent has been confirmed."],
         ["FR-11", "Users can ask for an answer to be explained again in Urdu or Roman Urdu."],
         ["FR-12", "Users can generate a diagram or infographic from a chat."],
         ["FR-13", "Users can generate quizzes from documents, attempt them, and view their score and the "
                   "explanations."],
         ["FR-14", "Flashcards are scheduled using SM-2, and each day the system presents the cards that are due "
                   "for review."],
         ["FR-15", "Users can create a study plan from an exam date, and then complete, skip or compress its "
                   "sessions."],
         ["FR-16", "Users can start a tutoring session that asks questions and gives hints step by step."],
         ["FR-17", "Users can generate a one- or two-page revision sheet and download it as a PDF."],
         ["FR-18", "Users can generate practice papers (optionally based on uploaded past papers) and submit them "
                   "for marking."],
         ["FR-19", "Users can view analytics on their activity, weak topics and quiz results."],
         ["FR-20", "Usage is limited according to the user's plan, and users can see how much of each limit they "
                   "have used."],
         ["FR-21", "An administrator can manage users, plans, limits, reported content and system settings."],
         ["FR-22", "Users can read processed documents page by page within the app, search them, and select any "
                   "word, sentence, formula or passage to receive a simple explanation based on the surrounding "
                   "text, together with follow-up questions."],
         ["FR-23", "Users can rate an answer as helpful or not helpful, or report it as incorrect with a note."],
         ["FR-24", "Users can rename, move, retry and delete documents from a dedicated documents page."],
         ["FR-25", "If a user registers with an email address that already has an account, a sign-in reminder is "
                   "emailed to that address, but nothing on screen reveals that the account exists."],
     ], [0.7, 5.55]),

    ("h3", "4.2.2 Non-functional requirements"),
    ("table", "nfrs", "Non-functional requirements",
     ["ID", "Requirement", "How it is addressed"],
     [
         ["NFR-01", "Security of credentials", "Passwords are hashed with bcrypt, tokens are signed JWTs, and the "
                                              "refresh token is kept in a secure, httpOnly cookie."],
         ["NFR-02", "Data isolation between users", "Every document and vector chunk records its owner, and "
                                                   "queries are filtered by owner."],
         ["NFR-03", "Run on a small free host", "ONNX embedding model, batches of 16, OCR only for scanned files, "
                                              "and one parsing job at a time."],
         ["NFR-04", "Resilience to provider failure", "If Groq is unavailable the system switches to Gemini; if "
                                                     "both fail a fixed message is shown. Study plans are cached in "
                                                     "the database."],
         ["NFR-05", "Fair use", "Plan-based limits on documents, storage, messages, generations, voice and tutor "
                               "sessions."],
         ["NFR-06", "Responsiveness", "Answers are streamed token by token, and document ingestion runs separately "
                                     "from the request."],
         ["NFR-07", "Maintainability", "Alembic migrations, one module per feature, and pinned library versions."],
         ["NFR-08", "Portability", "Vector store and file storage are chosen through configuration, and Docker "
                                  "files are provided for self-hosting."],
         ["NFR-09", "Reliability of background work", "Background jobs interrupted by a server restart are marked "
                                                      "as failed, status changes are strictly controlled, and "
                                                      "retries reuse text that was already extracted."],
         ["NFR-10", "Session continuity", "Access tokens are renewed silently in the background, and each "
                                         "authenticated request is retried once after an expired access token has "
                                         "been renewed."],
         ["NFR-11", "Usable on every screen size", "A single design system (DESIGN.md) is followed, and layouts "
                                                  "were tested at 375, 768, 1024, 1280 and 1920 pixels wide."],
     ], [0.8, 2.0, 3.45]),

    ("h2", "4.3 System architecture"),
    ("h3", "4.3.1 High-level architecture"),
    ("p", "The system consists of three tiers and a set of external and local AI services. The client tier includes "
          "a Next.js web application, a Flutter mobile application and an admin console (part of the web client, "
          "under the /admin routes). The application tier is a FastAPI service that provides a REST API. The data "
          "tier includes the PostgreSQL database, a vector store, and file storage for the original files and their "
          "parsed text."),
    ("p", "Two core principles were followed throughout development. Firstly, clients never communicate directly "
          "with the database, the vector store or the model providers, so keys and filters stay on the server. "
          "Secondly, slow background work (document parsing, OCR, transcription, embedding, and plan and sheet "
          "generation) runs separately from the request that started it, and each job has a status field that "
          "clients can check for progress."),
    ("h3", "4.3.2 System architecture diagram"),
    ("p", "{fig:arch} shows the system tiers and how they connect. Communication uses HTTPS with a JWT bearer token. "
          "For language-model work the backend calls Groq, or Gemini when Groq is unavailable. The embedding model, "
          "speech recognition, OCR engine and text-to-speech voice all run inside the backend process."),
    ("fig", "arch", "fig_architecture.png", "High-level system architecture of EchoLearn", 6.25),

    ("h2", "4.4 Database design"),
    ("h3", "4.4.1 Tables overview"),
    ("p", "The PostgreSQL database has 33 tables, created through 19 Alembic migrations. The main tables are shown "
          "in {tbl:tables}, and the full set can be seen in the entity relationship diagram at the end of this "
          "chapter."),
    ("table", "tables", "Main database tables in EchoLearn",
     ["Table", "Purpose", "Key fields"],
     [
         ["users", "Users, roles and assigned plan", "email, password_hash, is_verified, plan_id, custom_limits, "
                                                     "is_blocked"],
         ["plans", "Plan names, prices and limits", "slug, price_monthly, limits (JSON)"],
         ["documents", "Uploaded files and processing status", "filename, file_type, status, error_message, "
                                                              "page_count, file_size, summary, folder_id"],
         ["document_folders / workspaces", "Grouping documents", "name, user_id; workspace_documents links"],
         ["chats / messages", "Conversations and their messages", "title, role, content, citations (JSON)"],
         ["message_feedback", "A user's rating of an answer", "message_id, user_id, rating, comment"],
         ["quizzes / quiz_attempts", "Generated quizzes and marked attempts", "questions (JSON), answers, score"],
         ["review_cards / review_card_states", "Flashcards and their SM-2 state", "ease_factor, interval_days, "
                                                                                 "repetitions, next_review_date"],
         ["study_plans / study_sessions", "Exam plans and daily study sessions", "exam_date, scheduled_date, "
                                                                                "topic_title, status"],
         ["tutor_sessions / tutor_turns", "Tutoring state and conversation", "plan, level, hint_level, verdict"],
         ["revision_sheets", "Generated revision sheets and their PDFs", "topics, content, pdf_path, content_hash"],
         ["past_papers / practice_papers", "Exam structures and generated papers", "extracted_pattern, "
                                                                                  "pattern_config, "
                                                                                  "generated_content"],
         ["usage_events, api_call_logs", "Usage tracking and provider call log", "event_type, provider, "
                                                                                "duration_ms, success"],
         ["content_reports, admin_audit_logs", "Content moderation and audit trail", "reason, status, action, "
                                                                                     "target_id"],
     ], [1.9, 2.1, 2.25]),
    ("h3", "4.4.2 Schema design decisions"),
    ("p", "The questions of a quiz, the citations of a message and the limits of a plan are stored as JSON. They "
          "are always read and saved as a whole and are never queried field by field, so giving each its own table "
          "would only add extra joins. Fields that are searched or constrained, such as who owns a document or "
          "which flashcard is due for review, are ordinary columns with foreign keys."),
    ("p", "Plan limits are stored as a JSON object, and a user can also have a custom_limits object that overrides "
          "the plan's limits one key at a time; a null value means there is no limit. A single function merges the "
          "two, so the override cannot be bypassed by reading the plan directly. Documents have a status "
          "(uploaded, parsing, embedded, ready or failed). If processing fails, an error message written for the "
          "user is stored (for example, a corrupt or password-protected PDF), so the problem is visible and the "
          "document can be retried."),
    ("p", "Several tables have a status that moves through a fixed series of states: documents, practice and past "
          "papers, revision sheets, voice-cloning jobs, study plans and sessions, and moderation reports. These "
          "transitions are enforced in code. A study session can only move from pending to completed or skipped, "
          "and only while its plan is active; completing the last session completes the plan; a moderation report "
          "can be resolved only once; and a document can only be retried after it has failed. Because background "
          "jobs are lost when the server restarts, any job still in progress at start-up is marked as failed with "
          "an explanatory note, so nothing is left waiting forever."),

    ("h2", "4.5 API design"),
    ("h3", "4.5.1 Endpoint groups"),
    ("p", "The backend provides 147 endpoints in 17 route groups, plus a health check. Apart from the health check "
          "and the sign-up, login, verification and password-reset routes under /auth, every endpoint requires a "
          "bearer token. {tbl:api} shows the main endpoint groups with examples; the full list is in the OpenAPI "
          "document that FastAPI publishes."),
    ("table", "api", "Main API groups in EchoLearn",
     ["Group", "Endpoints", "Examples"],
     [
         ["auth", "7", "POST /auth/signup, POST /auth/login, POST /auth/refresh-token"],
         ["documents", "16", "POST /documents/upload, GET /documents/{id}/pages, POST /documents/{id}/explain, "
                             "POST /documents/{id}/retry"],
         ["folders, workspaces", "9", "POST /folders/, POST /workspaces/{id}/documents"],
         ["chats", "14", "POST /chats/{id}/message (streamed), PUT /chats/{id}/messages/{id}/feedback, "
                             "POST /chats/{id}/diagram"],
         ["quizzes", "4", "POST /quizzes/generate, POST /quizzes/{id}/submit"],
         ["review", "6", "GET /review/today, POST /review/{card_id}/submit"],
         ["study-plans", "12", "POST /study-plans/preview, POST /study-plans/, GET /study-plans/today"],
         ["tutor", "9", "POST /tutor/sessions, POST /tutor/sessions/{id}/hint"],
         ["revision-sheets", "6", "POST /revision-sheets/, GET /revision-sheets/{id}/download"],
         ["practice-papers, past-papers", "13", "POST /practice-papers/generate, POST /past-papers/upload"],
         ["voice", "11", "POST /voice/speak, POST /voice/clone-request"],
         ["analytics, users", "8", "GET /analytics/overview, GET /users/me, GET /users/me/usage"],
         ["admin-*", "32", "GET /admin/users/, GET /admin/system/feedback, POST /admin/system/index-health"],
     ], [1.6, 0.9, 3.75]),
    ("h3", "4.5.2 Authentication and authorisation"),
    ("p", "After login, the server returns a short-lived access token (15 minutes) and sets a refresh token, valid "
          "for 7 days, in an httpOnly cookie. The cookie is marked SameSite=None and Secure, because the web client "
          "and the API run on different domains when deployed. Protected endpoints check the bearer token's "
          "signature and type, load the user and deny access to blocked users. Admin endpoints use an additional "
          "dependency that also checks the admin flag. Login and verification-email requests are rate limited to 5 "
          "attempts per 15 minutes per email address to prevent rapid password guessing. The login endpoint gives "
          "the same error message whether the email or the password is wrong, so it does not reveal which emails "
          "are registered. Similarly, when someone signs up with an email that already has an account, the normal "
          "on-screen message is shown, and the owner of the address receives an email instead: a new verification "
          "link if the account is unverified, or otherwise a sign-in reminder sent no more than once every 15 "
          "minutes."),
    ("p", "Because access tokens are short-lived, the web client silently renews them every 12 minutes and whenever "
          "the browser tab becomes visible again. All authenticated requests, including streamed chat and tutor "
          "responses and uploads and downloads, go through one helper function that renews an expired token and "
          "then retries the request, so long study sessions are not cut short by token expiry."),

    ("h2", "4.6 Frontend architecture"),
    ("p", "The web client is a Next.js application with three route groups: (auth), (chat) and admin. It is written "
          "in TypeScript and styled with Tailwind CSS. All signed-in screens share one application shell. This "
          "includes a dark sidebar with labelled sections (Dashboard, My Documents, AI Assistant, Document Reader, "
          "Tutor Mode, Quizzes, Study Plans, Practice Papers, Revision Sheets, Analytics, Voice and Listening, "
          "Settings), the user's plan and usage, and a top bar with search, theme switching, notifications and the "
          "account menu. The dashboard brings the key functions together on one screen: recent documents, today's "
          "study plan, the document reader and an AI assistant panel for the selected document."),
    ("h3", "4.6.1 Shared state management"),
    ("p", "Shared state is kept to a minimum. An authentication context holds the signed-in user and the in-memory "
          "access token, and a Zustand store keeps track of chats and the current selection. Beyond this, state is "
          "local to each component, and there is no global cache. A single API helper function is used for all "
          "requests: it adds the token and, if a 401 error is received, renews the token once and retries the "
          "request."),
    ("h3", "4.6.2 Theming"),
    ("p", "The visual style follows a written design system (DESIGN.md). A warm cream background is used instead of "
          "pure white, with warm near-black colours for dark surfaces. A serif font (Source Serif 4) is used for "
          "headings and reading, Inter for interface text, and a single coral accent is reserved for primary "
          "actions. Colours are defined as theme tokens, so both the light and dark themes (managed by next-themes) "
          "come from one source and components do not define their own colours. Screens are responsive: on a phone "
          "the sidebar becomes a drawer and panels stack; on a laptop the document reader and AI assistant appear "
          "side by side; and on a wide monitor the dashboard is split into three columns. Diagrams are drawn in the "
          "browser from Mermaid code generated by the backend, and infographics from a short JSON description."),
    ("h3", "4.6.3 Document reader"),
    ("p", "Text extracted from a PDF comes out line by line, with the chapter heading repeated at the top of each "
          "page and page numbers mixed in. The reader therefore rebuilds each page before showing it. Lines are "
          "joined into paragraphs, words split across lines are rejoined, headings repeated on many pages and stray "
          "page numbers are removed, short title-like lines are treated as headings and added to a section list, "
          "and code is kept in a monospaced block with its line breaks preserved. Search, highlighting and "
          "explanations all work on this rebuilt text. For PDFs, an Original view also shows the file itself."),
    ("h3", "4.6.4 Mobile client"),
    ("p", "The Flutter mobile client covers signing in, documents, chat, study features and voice settings. It uses "
          "the same REST API as the web client, manages state with a provider-based layer, and has a small API "
          "client that stores the token on the device. Admin features are available only in the web client."),

    ("h2", "4.7 AI pipelines"),
    ("h3", "4.7.1 Document ingestion pipeline"),
    ("p", "As shown in {fig:ingest}, after a file is uploaded it is stored and a background task is started. The "
          "parser for that file type then extracts text and tables page by page. If a PDF already contains a text "
          "layer, this is read directly; if most pages have no text, the file is treated as a scanned document and "
          "passed to the OCR engine. Audio and video files are transcribed with timestamps. The text is then split "
          "into chunks of about 1,000 characters with a 150-character overlap, and each table is kept as a single "
          "chunk so that its rows stay together. Every chunk is embedded as a 384-dimensional vector and stored with "
          "its document, page and owner. Finally, a summary and suggested questions are generated; if this last "
          "step fails, the document can still be used."),
    ("fig", "ingest", "fig_ingestion.png", "Document ingestion pipeline", 6.25),
    ("h3", "4.7.2 Question-answering pipeline"),
    ("p", "{fig:rag} shows the path from question to answer. A small model first rewrites the question into a "
          "self-contained form (working out words such as \"it\" from the chat history) and suggests alternative "
          "wordings. Retrieval then draws on three signals: a vector search for every wording, a BM25 keyword search "
          "across all chunks of the chat's documents, and a reference lookup that matches a requested number such as "
          "240 to the bracketed marker [240] in the text. The resulting lists are combined with reciprocal rank "
          "fusion. When a numbered item is located, the text that runs on to the following page is appended, since "
          "such items frequently straddle a page break."),
    ("p", "Next comes a relevance check. If the nearest vector is already very close, the context is accepted; "
          "otherwise a small model gives a yes-or-no verdict on whether the excerpts could answer the question. The "
          "check is skipped when the user asked for a particular number or page and it was found. If the context is "
          "rejected, or the answer model reports that the document does not contain the information, the system "
          "says so and returns no citations. Otherwise the larger model composes the answer from the excerpts and "
          "streams it, and two follow-up questions are proposed."),
    ("fig", "rag", "fig_rag.png", "Question-answering (RAG) pipeline", 6.25),
    ("h3", "4.7.3 Tutor mode"),
    ("p", "The tutor follows a plan of concepts drawn from the selected documents, built once per session and then "
          "cached. For every concept it poses a question, grades the student's answer against the passages (rather "
          "than the model's general knowledge) and climbs a hint ladder: level 0 is the bare question, level 1 a "
          "gentle nudge, level 2 a bigger clue, level 3 a partial explanation with a gap to fill, and level 4 the "
          "full explanation followed by a quick check question. The \"Just tell me\" button always goes straight to "
          "level 4. Each student turn uses no more than two model calls, keeping sessions inexpensive and within "
          "the provider's rate limit."),
    ("h3", "4.7.4 Generation of study material"),
    ("p", "Revision sheets, practice papers and study plans are built with map-reduce style pipelines, so long "
          "documents never overflow the model's context. For a revision sheet, small-model passes pull candidate "
          "items (definitions, formulas, facts) out of batches of chunks, and every item is verified against its "
          "chunk's text; the larger model then only selects and orders items by identifier without rewriting them, "
          "so every fact on the sheet is text that was extracted and checked. Practice papers are built one section "
          "at a time; each question is checked against the passage it cites, and unsupported questions are thrown "
          "out and regenerated. If a section cannot be filled with supported questions, generation stops with a "
          "message rather than returning a paper that cannot be verified. Study plans are created in two stages: a "
          "preview that makes the single expensive model call and returns a proposal, followed by a confirmation "
          "that schedules the sessions deterministically with no further model call."),

    ("h3", "4.7.5 Explaining a selected passage"),
    ("p", "When a reader highlights text and asks for an explanation, the selection is first classified as a term, a "
          "sentence, a passage, code or a formula, since each calls for a different style of explanation (meaning "
          "and example for a term, a line-by-line walkthrough for code, the role of each symbol for a formula). The "
          "prompt then includes the text surrounding the selection on its page and up to four related passages from "
          "the same document located by the hybrid retriever, so a word is explained the way the document uses it "
          "rather than in isolation. All document text is enclosed as data, and the model is instructed never to "
          "obey instructions found inside it. The model returns a plain explanation, key points, an example, hard "
          "terms and suggested follow-up questions as JSON, which is validated before display. Follow-up questions "
          "reuse the same context. Only text is sent: images within documents are not given to a vision model, and "
          "the interface does not suggest otherwise."),

    ("h2", "4.8 Use case diagram"),
    ("p", "{fig:usecase} presents the two actors. A student uses the document, study and voice features, while an "
          "administrator can also manage users, plans, moderation and platform settings. Because the administrator "
          "role extends the student role, an administrator has access to every student feature as well."),
    ("fig", "usecase", "fig_usecases.png", "Use case diagram for EchoLearn", 4.6),

    ("h2", "4.9 Entity relationship diagram"),
    ("p", "{fig:er} presents the core tables and how they relate. The users table sits at the centre: almost every "
          "other table holds a user_id foreign key, drawn once as a shared bus line so the diagram stays readable. A "
          "document belongs to no more than one folder and can be linked to many chats and workspaces through link "
          "tables. A quiz has many attempts, a flashcard has a single scheduling state, a study plan has many "
          "sessions, and a tutor session has many turns."),
    ("fig", "er", "fig_er.png", "Entity relationship diagram of the main EchoLearn tables", 6.25),
]
