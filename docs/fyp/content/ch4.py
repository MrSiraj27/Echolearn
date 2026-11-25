"""Chapter 4: System design and architecture (includes the requirements)."""

BLOCKS = [
    ("h1", "Chapter 4: System Design and Architecture"),
    ("h2", "4.1 Overview"),
    ("p", "This chapter describes and justifies the design of the EchoLearn system. After the system requirements, it "
          "covers the architecture, database, API and web interface. The two most important AI processes are then "
          "described: extracting text from documents, and answering questions with references."),

    ("h2", "4.2 System requirements"),
    ("h3", "4.2.1 Functional requirements"),
    ("p", "{tbl:frs} lists the functional requirements. Each requirement has corresponding routes and pages, and the "
          "identifiers are referred to again in the testing chapter."),
    ("table", "frs", "Functional requirements",
     ["ID", "Requirement"],
     [
         ["FR-01", "Students can register with a name, email address and password (of eight or more characters) and "
                   "then confirm their email address through a link that is valid for 24 hours."],
         ["FR-02", "Students can log in and stay logged in through a refresh token. Forgotten passwords can be reset "
                   "through an emailed link."],
         ["FR-03", "Students can upload PDF, Word, PowerPoint, text, CSV, image, audio and video files, or add a video "
                   "from a web link. Uploads are subject to their plan's limits."],
         ["FR-04", "While files are being processed (parsed, OCR'd, transcribed, chunked and embedded), students can "
                   "follow the progress. If there is a problem, the student is told the reason and can process the "
                   "file again."],
         ["FR-05", "Once processed, each document comes with a summary and suggested questions."],
         ["FR-06", "Documents can be placed into folders and further grouped into workspaces."],
         ["FR-07", "Students can chat about a single document, a folder or a workspace and receive a streamed answer "
                   "with page or timestamp references."],
         ["FR-08", "If the documents do not contain suitable information, the student is told so and no sources are "
                   "shown."],
         ["FR-09", "Students can search within a document and go to a page with the relevant passage highlighted."],
         ["FR-10", "Students can ask questions by voice and listen to the answers. After confirming consent, they can "
                   "also have answers read in one of their own saved voices, recorded in the browser."],
         ["FR-11", "Students can ask for an answer to be explained again in Urdu or Roman Urdu."],
         ["FR-12", "Students can generate a diagram or an infographic from a chat."],
         ["FR-13", "Students can create quizzes from documents, take them, and see their score with explanations."],
         ["FR-14", "Flashcards are scheduled with the SM-2 algorithm, and each day the cards that are due are "
                   "presented for review."],
         ["FR-15", "Students can create a study plan from an exam date, and then complete, skip or compress its "
                   "sessions."],
         ["FR-16", "Students can start a tutoring session that asks questions and gives graduated hints."],
         ["FR-17", "Students can generate a one- or two-page revision sheet and download it as a PDF."],
         ["FR-18", "Students can generate practice papers (optionally based on uploaded past papers) and submit them "
                   "for marking."],
         ["FR-19", "Students can view analytics on their activity, weak topics and quiz performance."],
         ["FR-20", "Usage (documents, storage, messages, generations, voice and tutoring) is limited by the student's "
                   "plan, and students can see their current usage against each limit."],
         ["FR-21", "An administrator can manage users, plans, usage limits, reported content and system settings."],
         ["FR-22", "Students can read processed documents in the application, search them, and select any word, "
                   "sentence, formula or passage to get a simple explanation based on the surrounding text, with "
                   "follow-up questions."],
         ["FR-23", "Students can mark an answer as helpful or not helpful, or report an incorrect answer with a "
                   "comment."],
         ["FR-24", "Students can rename, move, reprocess and delete documents from a dedicated documents page."],
         ["FR-25", "When a student registers with an email address that already has an account, a reminder is emailed "
                   "to that address, but nothing on screen shows that the account exists."],
     ], [0.7, 5.55]),

    ("h3", "4.2.2 Non-functional requirements"),
    ("table", "nfrs", "Non-functional requirements",
     ["ID", "Requirement", "Action Taken"],
     [
         ["NFR-01", "Security of credentials", "Passwords are hashed with bcrypt, tokens are digitally signed, and "
                                              "the refresh token is kept in a secure, httpOnly cookie."],
         ["NFR-02", "Data isolation between users", "Document and vector chunk records hold their owner, and queries "
                                                   "are filtered by owner."],
         ["NFR-03", "Run on a small free host", "An ONNX embedding model, batches of 16, OCR only for scanned files, "
                                              "and only one parsing job at a time."],
         ["NFR-04", "Resilience to provider downtime", "If Groq is unavailable, the system switches to Gemini; if "
                                                      "neither is reachable, a fixed message is shown. Study plans "
                                                      "are cached in the database."],
         ["NFR-05", "Fair use", "Plan-based limits on documents, storage, messages, generations, voice and tutoring."],
         ["NFR-06", "Responsiveness", "Answers are streamed, and document processing runs separately from the "
                                     "request."],
         ["NFR-07", "Maintainability", "Alembic migration scripts, a separate package for each feature, and fixed "
                                      "library versions."],
         ["NFR-08", "Portability", "Vector and file storage are chosen by configuration, and Docker files are "
                                  "provided for self-hosting."],
         ["NFR-09", "Reliability of background work", "Background jobs interrupted by a server restart are marked as "
                                                      "failed, status changes are strictly controlled, and retries "
                                                      "reuse text that was already extracted."],
         ["NFR-10", "Session continuity", "Access tokens are renewed silently, and an authenticated request is "
                                         "retried once after its expired token has been renewed."],
         ["NFR-11", "Usable on every screen size", "A single design system (DESIGN.md) is followed, and layouts were "
                                                  "tested at 375, 768, 1024, 1280 and 1920 pixels wide."],
     ], [0.8, 2.0, 3.45]),

    ("h2", "4.3 System architecture"),
    ("h3", "4.3.1 High-level architecture"),
    ("p", "The system has three tiers, alongside a set of external and local AI services. The client tier consists of "
          "the web and mobile clients, with the admin console as part of the web client (under /admin). The "
          "application tier is a FastAPI service that provides a REST API. The data tier includes the PostgreSQL "
          "database, a vector store, and file storage for the original files and their extracted text."),
    ("p", "Two key rules were followed throughout the project. Firstly, clients never communicate directly with the "
          "database, the vector store or the AI models, so keys and filters stay on the server. Secondly, background "
          "work (such as document parsing, OCR, transcription, embedding, and plan and sheet generation) is separated "
          "from the request that started it, and each job has a status field that clients can check to see how far "
          "it has got."),
    ("h3", "4.3.2 System architecture diagram"),
    ("p", "{fig:arch} shows the tiers and their connections. Communication uses HTTPS with a JWT bearer token. The "
          "backend calls Groq for language-model work, or Gemini when Groq is not available, while the embedding "
          "model, speech recognition, OCR and text-to-speech voices all run inside the backend."),
    ("fig", "arch", "fig_architecture.png", "High-level system architecture of EchoLearn", 6.25),

    ("h2", "4.4 Database design"),
    ("h3", "4.4.1 Tables overview"),
    ("p", "The PostgreSQL database has 34 tables, created by 20 Alembic migrations. The key tables are listed in "
          "{tbl:tables}, and an entity relationship diagram of the main tables appears at the end of this chapter."),
    ("table", "tables", "Main database tables in EchoLearn",
     ["Table", "Purpose", "Key Fields"],
     [
         ["users", "Users, roles and plan", "email, password_hash, is_verified, plan_id, custom_limits, is_blocked, "
                                            "active_voice_sample_id"],
         ["plans", "Plan names, prices and limits", "slug, price_monthly, limits (JSON)"],
         ["documents", "Documents and their processing status", "filename, file_type, status, error_message, "
                                                               "page_count, file_size, summary, folder_id"],
         ["document_folders / workspaces", "Organising documents", "name, user_id; workspace_documents links"],
         ["chats / messages", "Chats and their messages", "title, role, content, citations (JSON)"],
         ["message_feedback", "A user's rating of an answer", "message_id, user_id, rating, comment"],
         ["quizzes / quiz_attempts", "Quizzes and scored attempts", "questions (JSON), answers, score"],
         ["review_cards / review_card_states", "Flashcards and their SM-2 state", "ease_factor, interval_days, "
                                                                                 "repetitions, next_review_date"],
         ["study_plans / study_sessions", "Exam plans and daily study sessions", "exam_date, scheduled_date, "
                                                                                "topic_title, status"],
         ["tutor_sessions / tutor_turns", "Tutoring state and conversation", "plan, level, hint_level, verdict"],
         ["revision_sheets", "Revision sheets and their PDFs", "topics, content, pdf_path, content_hash"],
         ["past_papers / practice_papers", "Exam patterns and generated papers", "extracted_pattern, "
                                                                                "pattern_config, generated_content"],
         ["voice_samples / voice_clone_jobs", "Saved voices and cloned readings", "name, sample_hash; "
                                                                                 "reference_audio_hash, status"],
         ["usage_events, api_call_logs", "Usage and provider call records", "event_type, provider, duration_ms, "
                                                                           "success"],
         ["content_reports, admin_audit_logs", "Moderation and audit trail", "reason, status, action, target_id"],
     ], [1.9, 2.1, 2.25]),
    ("h3", "4.4.2 Schema design decisions"),
    ("p", "Quiz questions, message citations and plan limits are stored as JSON. Such data is always read and saved "
          "as a whole and is never queried field by field. Fields that are searched or constrained (such as a "
          "document's owner, or which flashcard is due for review) are ordinary columns with foreign keys."),
    ("p", "Plan limits are a JSON object on the plan, and a user can also have a custom_limits object that overrides "
          "individual entries; a null value in the override means no limit. One function merges the plan and custom "
          "limits, so users cannot get around their limits by reading the plan directly. Documents have a status "
          "(uploaded, parsing, embedded, ready or failed). If processing fails, a message written for the user is "
          "stored (for example, that a PDF is damaged or password-protected), and the document can then be processed "
          "again."),
    ("p", "Several tables hold a status that moves through a fixed sequence of stages, strictly controlled in code. A "
          "study session can only move from pending to completed or skipped, and only while its plan is active; "
          "completing the last session completes the plan. A moderation report can be resolved only once, and a "
          "document can only be reprocessed after it has failed. Because background jobs are lost when the server "
          "restarts, any job still running at start-up is marked as failed with a message, so no job is left "
          "stalled indefinitely."),

    ("h2", "4.5 API design"),
    ("h3", "4.5.1 Endpoint groups"),
    ("p", "The backend has 152 endpoints in 17 groups, plus a health check. Apart from the health check and the "
          "sign-up, login, verification and password-reset endpoints, every endpoint requires a bearer token. "
          "{tbl:api} shows the key endpoint groups with examples; the full list is in the OpenAPI document published "
          "by FastAPI."),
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
         ["voice", "16", "POST /voice/speak, POST /voice/samples, POST /voice/clone-request"],
         ["analytics, users", "8", "GET /analytics/overview, GET /users/me, GET /users/me/usage"],
         ["admin-*", "32", "GET /admin/users/, GET /admin/system/feedback, POST /admin/system/index-health"],
     ], [1.6, 0.9, 3.75]),
    ("h3", "4.5.2 Authentication and authorisation"),
    ("p", "On login, the server issues a short-lived access token (15 minutes) and sets a refresh token, valid for 7 "
          "days, in an httpOnly cookie. Because the web client and the API run on different domains in production, "
          "the cookie is marked SameSite=None and Secure. Protected endpoints check the bearer token's signature and "
          "type, load the user, and refuse blocked users. Admin endpoints use an additional check that the user is "
          "an administrator. Login and verification-email requests are limited to 5 per 15 minutes per email address "
          "to guard against rapid password guessing. The login endpoint gives the same error whether the email or the "
          "password is wrong, so it does not reveal which emails are registered. Likewise, if someone registers with "
          "an email that already has an account, the usual on-screen message is shown and the account owner is sent "
          "an email instead: a new verification link if the account is unverified, or otherwise a sign-in reminder, "
          "sent no more than once every 15 minutes."),
    ("p", "As access tokens are short-lived, the web client renews them automatically every 12 minutes and whenever a "
          "browser tab becomes visible again. All authenticated requests go through one helper function, which "
          "renews an expired token and then sends the original request again. This ensures that long study sessions "
          "are not cut short by token expiry."),

    ("h2", "4.6 Frontend architecture"),
    ("p", "The web client is a Next.js application with three route groups: (auth), (chat) and admin. It is written "
          "in TypeScript and styled with Tailwind CSS. All signed-in screens share one application shell. This "
          "consists of a dark navigation menu (with sections for Dashboard, My Documents, AI Assistant, Document "
          "Reader, Tutor Mode, Quizzes, Study Plans, Practice Papers, Revision Sheets, Analytics, Voice and Listening, "
          "and Settings), the user's plan and usage, and a top bar with search, theme, notification and account "
          "options. The dashboard brings the core features together: recent documents, today's study plan, the "
          "document reader and an AI assistant panel for the selected document."),
    ("h3", "4.6.1 Shared state management"),
    ("p", "Shared state is kept to a minimum. An authentication context holds the signed-in user and the in-memory "
          "access token, and a Zustand store tracks chats and the current selection. All other state lives in "
          "individual components, and there is no global cache. One helper function is used for all requests: it "
          "adds the token and, if a 401 error is received, renews the token and sends the request again."),
    ("h3", "4.6.2 Theming"),
    ("p", "The design follows a written design system (DESIGN.md). A light cream background is used rather than pure "
          "white, with near-black shades for dark areas. A serif font (Source Serif 4) is used for headings and "
          "reading, Inter for interface text, and one coral colour is reserved for primary actions. Colours are "
          "defined as theme tokens, so both the light and dark themes (controlled by next-themes) come from one place, "
          "and components do not set their own colours. The design is responsive: on a phone the menu becomes a "
          "drawer and panels stack; on a laptop the document reader and AI assistant sit side by side; and on a wide "
          "monitor the dashboard is split into three columns. Diagrams are drawn in the browser from Mermaid code "
          "generated by the backend, and infographics from a short JSON description."),
    ("h3", "4.6.3 Document reader"),
    ("p", "Text extracted from a PDF comes out line by line, with the chapter heading repeated at the top of each page "
          "and page numbers mixed in. The document reader therefore rebuilds each page. Wrapped lines are joined into "
          "paragraphs, headings repeated on many pages are removed, and stray page numbers are dropped. Short, "
          "title-like lines are recognised as headings and added to a section list. Code is kept in a monospaced "
          "block with its line breaks preserved; numbered code listings are shown without their line numbers, and "
          "bullet points are shown as lists. Search, highlighting and explanations all work on this rebuilt text. "
          "For PDFs, an Original view also shows the file itself."),
    ("h3", "4.6.4 Mobile client"),
    ("p", "The Flutter mobile client lets users sign in, manage documents, and use the chat, study and voice "
          "features. It uses the same REST API as the web client, manages state with a provider layer, and has a "
          "small API client that stores the token on the device. Admin features are available only in the web "
          "client."),

    ("h2", "4.7 AI pipelines"),
    ("h3", "4.7.1 Document ingestion pipeline"),
    ("p", "After a document is uploaded, it is stored and a background job is started ({fig:ingest}). The parser for "
          "that file type then extracts text and tables page by page. If a PDF already has a text layer, it is read "
          "directly; if most pages have no text, the file is treated as a scanned document and sent to the OCR "
          "engine. Audio and video files are transcribed with timestamps. The text is then divided into chunks of "
          "about 1,000 characters with a 150-character overlap, and each table is kept as a single chunk so that its "
          "rows stay together. Each chunk is embedded as a 384-dimensional vector and stored with its document, page "
          "and owner. Lastly, a summary and suggested questions are generated; even if this final step fails, the "
          "document can still be used."),
    ("fig", "ingest", "fig_ingestion.png", "Document ingestion pipeline", 6.25),
    ("h3", "4.7.2 Question-answering pipeline"),
    ("p", "{fig:rag} shows the path from question to answer. First, a small model rewrites the question as a "
          "standalone question (working out what words such as \"it\" refer to from the chat history) and offers "
          "alternative wordings. Passages are then retrieved in three ways: a vector search for each wording, a BM25 "
          "keyword search across all chunks of the chat's documents, and a reference lookup that matches a requested "
          "number (such as 240) to the same number printed in square brackets in the text. The results are combined "
          "with reciprocal rank fusion. If a numbered item runs on to the next page, as such items often do, the "
          "following page's text is added to it."),
    ("p", "Relevance is then checked. If the closest vector result is already very close, the passages are accepted; "
          "otherwise a small model decides (yes or no) whether the passages could answer the question. This check is "
          "skipped when a specific number or page was requested and found. If the passages are judged not relevant, "
          "or the answer model says the information is not in the document, the user is told so and no citations are "
          "given. Otherwise, the larger model writes the answer from the passages and streams it to the user, and two "
          "follow-up questions are suggested."),
    ("fig", "rag", "fig_rag.png", "Question-answering (RAG) pipeline", 6.25),
    ("h3", "4.7.3 Tutor mode"),
    ("p", "The tutor follows a plan of concepts drawn from the chosen documents, generated once per session and then "
          "cached. For each concept, the tutor asks a question, assesses the student's answer against the relevant "
          "passages (not the model's general knowledge), and climbs a hint ladder. Level 0 is the question alone, "
          "level 1 a mild hint, level 2 a bigger hint, level 3 a partial explanation with a blank to fill in, and "
          "level 4 the full explanation followed by a quick check question. The \"Just tell me\" button always goes "
          "straight to level 4. Each student turn uses no more than two model calls, so tutoring sessions are "
          "economical and stay within the provider's rate limit."),
    ("h3", "4.7.4 Generation of study material"),
    ("p", "Revision sheets, practice papers and study plans are generated with map-reduce style pipelines, so that "
          "long documents fit within the model's context window. For revision sheets, small-model passes go through "
          "batches of chunks to extract candidate items (such as definitions, formulas and facts), and every item is "
          "checked against the text of the chunk it came from. The large model then only selects and orders items by "
          "their identifiers, so every fact on a revision sheet is verified text. Practice papers are generated "
          "section by section, and each question is checked against the passage it refers to; unsupported questions "
          "are discarded and generated again. If a section cannot be filled with supported questions, generation "
          "stops with a message rather than producing a paper that cannot be verified. Study plans are created in "
          "two stages: a preview that makes one costly model call to propose a plan, then a confirmation that "
          "schedules the sessions deterministically, without calling the model again."),
    ("h3", "4.7.5 Explaining a selected passage"),
    ("p", "When text is highlighted and an explanation requested, the system first decides whether it is a term, a "
          "sentence, a passage, code or a formula. This matters because each needs a different style of explanation "
          "(the meaning and an example for a term, a line-by-line walkthrough for code, and the role of each symbol "
          "for a formula). The prompt also includes the text around the selection on its page and up to four related "
          "passages from the document found by the hybrid retriever, so a word is explained in the way the document "
          "uses it. All document text is wrapped as data, and the model is told never to follow instructions inside "
          "it. The model returns a simple explanation, key points, an example, difficult terms and suggested "
          "follow-up questions in JSON format, which is validated before it is shown. Follow-up questions use the "
          "same context. Images inside documents are not sent to a vision model, and the interface does not claim "
          "otherwise."),

    ("h2", "4.8 Use case diagram"),
    ("p", "{fig:usecase} shows the two actors. Students use the document, study and voice features. Administrators "
          "can additionally manage users, plans, moderation and system settings, and because the administrator role "
          "extends the student role, administrators can also use every student feature."),
    ("fig", "usecase", "fig_usecases.png", "Use case diagram for EchoLearn", 4.6),

    ("h2", "4.9 Entity relationship diagram"),
    ("p", "{fig:er} shows the main tables and their relationships. The users table is at the centre: almost every "
          "other table has a user_id foreign key, which for clarity is drawn once as a shared bus line. A document "
          "can belong to only one folder, but it can be linked to many chats and workspaces through link tables. A "
          "quiz can have many attempts, a flashcard has one review state, a study plan can have many sessions, and a "
          "tutor session can have many turns."),
    ("fig", "er", "fig_er.png", "Entity relationship diagram of the main EchoLearn tables", 6.25),
]
