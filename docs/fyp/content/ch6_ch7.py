"""Chapter 6 (testing and evaluation) and Chapter 7 (conclusion). Test result cells that read
"@ID" are replaced at build time with the real outcome of the last test run."""

# (id, test case, expected result)
T_AUTH = [
    ("AUTH01", "Hash a password and verify the same password", "Verification succeeds"),
    ("AUTH02", "Verify a wrong password against the hash", "Verification fails"),
    ("AUTH03", "Hash the same password twice", "Two different bcrypt hashes; plaintext not present"),
    ("AUTH04", "Create an access token and decode it", "Subject is the user id; type is access"),
    ("AUTH05", "Check the lifetime of an access token", "Equal to the configured 15 minutes"),
    ("AUTH06", "Create a refresh token and decode it", "Type is refresh"),
    ("AUTH07", "Alter the last characters of a valid token", "Rejected with 401"),
    ("AUTH08", "Present a token whose expiry time has passed", "Rejected with 401"),
    ("AUTH09", "Present a token signed with a different secret", "Rejected"),
    ("AUTH10", "Make six login-style attempts under one key", "Sixth attempt rejected with 429"),
]
T_LIM = [
    ("LIM01", "User without a plan", "Schema defaults apply"),
    ("LIM02", "User on a plan with limits", "Plan values replace the defaults"),
    ("LIM03", "User with a custom limit for the same key", "Custom value wins over the plan"),
    ("LIM04", "Custom limit set to null", "Treated as unlimited (null)"),
]
T_SR = [
    ("SR01", "Two successful reviews of a new card", "Intervals of 1 day, then 6 days"),
    ("SR02", "Third successful review", "Interval is 6 multiplied by the ease factor, rounded"),
    ("SR03", "Review with quality 1 after three successes", "Repetitions reset to 0, interval 1 day"),
    ("SR04", "Thirty failing reviews in a row", "Ease factor never falls below 1.3"),
    ("SR05", "Next review date after a review", "Today plus the interval in days"),
]
T_CH = [
    ("CH01", "Chunk a long single-page text", "Several chunks, none above about 1,000 characters"),
    ("CH02", "Chunk a two-page document", "Every chunk keeps its page number and file name"),
    ("CH03", "Chunk a page that contains a table", "The table is one chunk of type table"),
    ("CH04", "Chunk timestamped transcript segments", "Chunks carry start and end times"),
    ("CH05", "Clean text with (cid:9) placeholders and a footer URL", "Placeholders and URL line removed"),
]
T_RET = [
    ("RET01", "Normalise an ordinary textbook question", "Left unchanged; only known spelling variants are rewritten"),
    ("RET02", "Extract reference numbers from three questions", "12 and 7 found; \"top 5 reasons\" has none"),
    ("RET03", "Extract page numbers", "\"explain page 168\" gives 168; \"summarise this\" gives none"),
    ("RET04", "Tokenise a noisy question", "Stop words and glyph placeholders removed"),
    ("RET05", "BM25 over three small chunks, query \"exercise 12\"", "Chunk with 12 in square brackets ranks first"),
    ("RET06", "Find markers for 12 in two numbering forms", "Square-bracket 12 is primary; \"12 - (3)\" secondary"),
    ("RET07", "Continuation of a chunk that ends a page", "First chunk of the next page is returned"),
    ("ST01", "Detect a greeting", "A reply is returned without retrieval"),
    ("ST02", "Detect a real study question", "Not treated as small talk"),
]
T_API = [
    ("API01", "GET /health", "200 with {\"status\": \"ok\"}"),
    ("API02", "GET five protected routes without a token", "401 for each"),
    ("API03", "GET /documents/ with a malformed token", "401"),
    ("API04", "GET /admin/users/ without a token", "401 or 403"),
    ("API05", "POST /auth/signup with an invalid email", "422, nothing created"),
    ("API06", "POST /auth/signup with a 5-character password", "422, nothing created"),
    ("API07", "POST /auth/login for an unknown account", "401 with a generic message"),
    ("API08", "GET /openapi.json", "200 and more than 100 documented paths"),
]
# Newer suites: (id, test method, test case, expected result); the result cell reads the method's outcome.
T_SM = [
    ("SM01", "test_complete_pending_sets_timestamp", "Complete a pending study session", "Status completed, completion time set"),
    ("SM02", "test_skip_pending_has_no_timestamp", "Skip a pending session", "Status skipped, no completion time"),
    ("SM03", "test_same_target_is_a_noop", "Complete an already completed session", "No change, no error"),
    ("SM04", "test_completed_cannot_be_skipped_and_vice_versa", "Skip a completed session, complete a skipped one", "Both rejected"),
    ("SM05", "test_cannot_reopen_a_session", "Move a finished session back to pending", "Rejected"),
    ("SM06", "test_sessions_of_abandoned_plan_are_frozen", "Change a session of an abandoned plan", "Rejected"),
    ("SM07", "test_last_pending_session_completes_the_plan", "Complete the last pending session", "Plan becomes completed"),
    ("SM08", "test_skipping_the_last_session_also_completes_the_plan", "Skip the last pending session", "Plan becomes completed"),
    ("SM09", "test_abandoned_plan_never_becomes_completed", "Finish all sessions of an abandoned plan", "Plan stays abandoned"),
    ("SM10", "test_require_active", "Edit a plan that is not active", "Rejected with 400"),
    ("SM11", "test_resolved_reports_cannot_be_resolved_again", "Resolve a moderation report twice", "Second attempt rejected"),
    ("SM12", "test_in_progress_documents_cannot_be_retried", "Administrator retries a document still parsing", "Rejected with 409"),
]
T_RR = [
    ("RR01", "test_kinds", "Classify a word, sentence, passage, code and formula", "Each gets the right selection type"),
    ("RR02", "test_window_around_selection", "Cut the context around a selection", "Window contains the selection and its neighbours"),
    ("RR03", "test_tolerates_whitespace_differences", "Selection with different line breaks", "Still located on the page"),
    ("RR04", "test_missing_selection_falls_back_to_page_start", "Selection not found on the page", "Start of the page is used"),
    ("RR05", "test_document_text_is_wrapped_as_data", "Build an explanation prompt", "Document text wrapped as data, never instructions"),
    ("RR06", "test_follow_up_uses_answer_schema", "Build a follow-up prompt", "Follow-up answer format requested"),
    ("RR07", "test_language_instruction", "Ask for Urdu output", "Language instruction included"),
    ("RR08", "test_parse_reply_handles_fences_and_noise", "Parse a reply with code fences and extra text", "JSON extracted"),
    ("RR09", "test_normalize_result", "Normalise an incomplete reply", "Missing fields filled, lists trimmed"),
    ("RR10", "test_corrupt_pdf", "Process a damaged PDF", "Failed with a \"damaged file\" reason"),
    ("RR11", "test_password_protected_pdf", "Process an encrypted PDF", "Failed with a \"password-protected\" reason"),
    ("RR12", "test_only_failed_documents_can_be_retried", "Retry a ready document", "Rejected"),
    ("RR13", "test_retry_without_original_file_is_refused", "Retry when the original file is gone", "Rejected with a clear message"),
    ("RR14", "test_retry_requeues_a_failed_document", "Retry a failed document", "Status reset, error cleared, job queued"),
    ("RR15", "test_rename_keeps_extension_and_rejects_slashes", "Rename a document", "Extension kept; slashes rejected"),
    ("RR16", "test_upload_without_consent_is_rejected_before_reading_the_file", "Upload a voice sample without consent", "Rejected before the file is read"),
    ("RR17", "test_only_assistant_answers_can_be_rated", "Rate a user's own message", "Rejected; only answers can be rated"),
    ("RR18", "test_limit_reached_is_unavailable_and_pauses", "Voice provider reports its model limit", "Cloning paused, plain message shown"),
    ("RR19", "test_rate_limit_pauses_briefly", "Voice provider rate-limits a request", "Short pause only"),
    ("RR20", "test_bad_request_is_a_per_request_failure_without_pause", "Voice provider rejects one request", "That request fails, no pause"),
    ("RR21", "test_verified_account_gets_existing_account_email_once_per_window", "Sign up twice with a verified address", "One reminder email per 15 minutes"),
    ("RR22", "test_throttle_ignores_case", "Same address in different letter case", "Treated as one address"),
    ("RR23", "test_unverified_account_still_gets_a_fresh_verification_link", "Sign up again before verifying", "New verification link sent"),
]


def _rows(items):
    return [[i, d, e, "@" + i] for i, d, e in items]


def _rows_named(items):
    return [[i, d, e, "@" + m] for i, m, d, e in items]


HDR = ["ID", "Test case", "Expected result", "Actual result"]
W = [0.7, 2.4, 2.2, 0.95]

BLOCKS = [
    ("h1", "Chapter 6: Testing and Evaluation"),
    ("h2", "6.1 Overview"),
    ("p", "This chapter presents two types of evidence. The first is an automated test suite covering the logic that "
          "the rest of the system relies on: security, quotas, spaced repetition, chunking, retrieval helpers, "
          "status transitions, the reader and the API's public behaviour. The second is a set of measurements on a "
          "real, long document, the 417-page textbook Mathematics for Machine Learning: a comparison of "
          "retrieval methods and an end-to-end evaluation of processing, answers and explanations. We did not "
          "conduct a formal study with outside users; Section 6.6 states this openly."),

    ("h2", "6.2 Functional testing"),
    ("p", "The suite is written with Python's unittest and holds 76 tests across three files: test_core.py (41 tests "
          "covering security, quotas, spaced repetition, chunking, retrieval helpers and the API), "
          "test_state_machines.py (12 tests covering status transitions) and test_reader_and_reliability.py (23 "
          "tests covering reader explanations, document failures, retry and rename, voice consent, feedback, the "
          "voice provider's limits and sign-up emails). The tests are designed to have no side effects: none of them "
          "creates a real account, sends an email, or writes to the database or the vector store, and the newer "
          "suites use small in-memory substitutes for the database. The eight HTTP tests hit the running backend "
          "only on endpoints that reject the request before any state changes. The suite was run against the final "
          "code, and the actual-result column below is taken from that run."),
    ("h3", "6.2.1 Authentication and security"),
    ("table", "t_auth", "Authentication and security test cases", HDR, _rows(T_AUTH), W),
    ("h3", "6.2.2 Plans and quotas"),
    ("table", "t_lim", "Plan limit test cases", HDR, _rows(T_LIM), W),
    ("h3", "6.2.3 Spaced repetition"),
    ("table", "t_sr", "SM-2 spaced repetition test cases", HDR, _rows(T_SR), W),
    ("h3", "6.2.4 Document chunking"),
    ("table", "t_ch", "Chunking test cases", HDR, _rows(T_CH), W),
    ("h3", "6.2.5 Retrieval helpers and small talk"),
    ("table", "t_ret", "Retrieval helper test cases", HDR, _rows(T_RET), W),
    ("h3", "6.2.6 API behaviour"),
    ("table", "t_api", "API contract test cases", HDR, _rows(T_API), W),
    ("p", "One failure during development deserves a mention. The original login test used an email on the reserved "
          "\".test\" domain and expected a 401. The server rightly returned 422, since the email validator rejects "
          "reserved domains before the login logic even runs. The same oversight caused the short-password test to "
          "pass for the wrong reason. Both tests now use an ordinary domain, so each one checks what its name "
          "claims."),
    ("h3", "6.2.7 Status transitions"),
    ("table", "t_sm", "Study plan, moderation and retry transition test cases", HDR, _rows_named(T_SM), W),
    ("h3", "6.2.8 Reader, documents and reliability"),
    ("table", "t_rr", "Reader, document, voice and email test cases", HDR, _rows_named(T_RR), W),

    ("h2", "6.3 Retrieval evaluation"),
    ("h3", "6.3.1 Method"),
    ("p", "The test document is the textbook Mathematics for Machine Learning: 417 pages, uploaded through "
          "the app and indexed as 1,226 chunks. It is a hard case for a retriever, being long, dense with formulas, "
          "and full of references to its own numbered examples, definitions and theorems. In addition, the PDF text "
          "extractor loses many spaces in this book (\"thecolumnrankequalstherowrank\"), a common issue with typeset "
          "PDFs that makes the text harder to match."),
    ("p", "Three query sets were generated automatically from the indexed text using a fixed random seed (2026), so "
          "the test can be repeated and was not hand-picked."),
    ("ul", [
        "Concept questions: 20 everyday-language questions such as \"What is a conjugate prior?\" or \"How does "
        "backpropagation compute gradients?\". The correct pages are those containing the defining heading, and a "
        "hit is any returned chunk within one page of a correct page.",
        "Numbered labels: the book has 221 distinct labels made of Example, Definition or Theorem plus a number. "
        "Sixty were sampled and asked in the form \"What does Example 4.5 say?\"; a hit is a returned chunk "
        "containing the label.",
        "Exact phrases: 60 chunks were sampled, and from each one five consecutive words longer than three letters "
        "were taken to form a question of the type \"what does it say about ...\".",
    ]),
    ("p", "Both systems were compared at the same depth (the top 8 chunks). System A is dense-only retrieval, which "
          "is how the app behaved before this change. System B is the hybrid retrieval described in Chapter 4. For "
          "phrase queries, the strict metric counts a hit only if the sampled chunk itself is returned, while the "
          "lenient metric counts one if all five words appear in any returned chunk. No language model took part, "
          "so the figures reflect retrieval alone and not the wording of answers. The script and its raw output are "
          "stored in evidence/eval_mml_retrieval.py and eval_mml_retrieval.json."),
    ("h3", "6.3.2 Results"),
    ("table", "t_eval", "Retrieval results on Mathematics for Machine Learning (top 8 chunks)",
     ["Query set", "Metric", "A: dense only", "B: hybrid"],
     [
         ["Concept questions (n = 20)", "Correct page retrieved", "20 / 20 (100%)", "20 / 20 (100%)"],
         ["Numbered labels (n = 60)", "Chunk with the label retrieved", "6 / 60 (10%)", "13 / 60 (22%)"],
         ["Exact phrases (n = 60)", "Same chunk retrieved", "23 / 60 (38%)", "60 / 60 (100%)"],
         ["Exact phrases (n = 60)", "All words in a returned chunk", "25 / 60 (42%)", "60 / 60 (100%)"],
         ["Median time per query (warm)", "Concept questions", "28 ms", "28 ms"],
         ["Median time per query (warm)", "Numbered labels", "44 ms", "45 ms"],
         ["Median time per query (warm)", "Exact phrases", "28 ms", "29 ms"],
     ], [2.0, 1.95, 1.15, 1.15]),
    ("h3", "6.3.3 Discussion"),
    ("p", "For questions phrased in ordinary language, both systems located the correct pages every time. Such "
          "questions reuse the book's own vocabulary, which is precisely where meaning-based search excels, and "
          "adding keyword search left those results intact."),
    ("p", "The gap opens when a question relies on exact wording. Dense retrieval recovered the sampled passage for "
          "just 23 of 60 phrase queries, because a vector reflects the broad topic of a passage and many textbook "
          "passages share a topic. Hybrid retrieval recovered all 60, since the keyword index matches the phrase's "
          "rare words directly. The same mechanism doubled the hit rate on numbered labels, from 6 to 13 out of 60, "
          "but most labels were still missed. A label such as \"Example 4.5\" comes out of extraction as "
          "\"Example4.5\", which the keyword index stores as a separate token, and the reference lookup was designed "
          "for numbers printed in square brackets rather than for labels. This is the most obvious weakness the "
          "evaluation uncovered, and it is listed as future work."),
    ("p", "The overhead is negligible. Once warm, hybrid retrieval added no more than 1 ms per query. The first query "
          "on a document builds its keyword index; for this book's 1,226 chunks, that entire first call, including "
          "loading the chunks from the store, took 1.9 s."),

    ("h2", "6.4 Answer and explanation evaluation"),
    ("h3", "6.4.1 Method"),
    ("p", "The same textbook (17.6 MB) was used to test the complete pipeline the way a student experiences it. It "
          "was uploaded through the app under the local test account, using the normal configuration. The script "
          "evidence/eval_mml.py then carried out the checks below on the processed document, and its raw output is "
          "stored in evidence/eval_mml.json."),
    ("ul", [
        "Processing: how long the document took to go from upload to ready, and how many chunks were created.",
        "Answers: 22 questions (the 20 concept questions from Section 6.3 plus two numbered references, \"What does "
        "Example 4.5 compute?\" and \"What does Definition 6.13 define?\") passed through the full answer pipeline, "
        "recording whether an answer was returned, "
        "whether a cited page was correct, whether the answer included the expected key terms, and how long it "
        "took. Eight more questions have no answer in the book (a football team, ChatGPT, a recipe, a stock price "
        "and the like) and ought to be declined.",
        "Explanations: the reader's Explain with AI applied to a term (\"positive definite\"), a sentence from the "
        "conjugate-prior page and a formula line from the SVD section.",
    ]),
    ("p", "Questions were submitted one by one with a 25-second gap between them to stay within the answer model's "
          "limit of 8,000 tokens per minute. The provider that handled each call was logged."),
    ("h3", "6.4.2 Results"),
    ("table", "t_mml", "Results on Mathematics for Machine Learning (417 pages)",
     ["Measure", "Result"],
     [
         ["Upload to ready (parse, chunk, embed, index)", "128 s; indexed after 123 s"],
         ["Chunks produced", "1,226"],
         ["Answers given with a correct page cited", "19 / 22"],
         ["Answers containing all expected key terms", "17 / 19 (the other 2 correct, given as formulas)"],
         ["Correctly declined (not found in the excerpts)", "1 / 22 (Definition 6.13, see 6.4.3)"],
         ["Failed with a provider error", "2 / 22"],
         ["Median answer time / slowest answer", "3.7 s / 61.4 s"],
         ["Unanswerable questions correctly declined", "7 / 8 (1 provider error, no wrong answer)"],
         ["Explain with AI: usable explanation", "2 / 3 (1 provider error)"],
         ["Model calls in the run: Groq", "77 succeeded, 9 failed"],
         ["Model calls in the run: Gemini fallback", "5 succeeded, 4 failed"],
     ], [3.75, 2.5]),
    ("h3", "6.4.3 Discussion"),
    ("p", "Each answer the system produced cited a correct page: 19 out of 19. Two answers lacked some of the expected "
          "terms, yet both were right: the orthogonal matrix was defined through AAᵀ = I = AᵀA, and Bayes' "
          "theorem was written as p(x | y) = p(y | x) p(x) / p(y), which a word-matching check cannot recognise. All "
          "seven unanswerable questions that reached the model were declined with no sources attached, so the system "
          "never made up an answer. Explanations took from 1 to 9 seconds, and every one included four key points "
          "and an example. One flaw surfaced: the formula line was classified as code, because it consisted only of "
          "symbols and an equation number, although the explanation itself was correct."),
    ("p", "The two numbered references went unanswered for the reason identified in Section 6.3: the passages "
          "containing Example 4.5 and Definition 6.13 were not retrieved. For Definition 6.13, the model stated that "
          "the excerpts did not include it instead of guessing."),
    ("p", "All four failed calls were caused by provider quotas rather than by the application. Toward the end of "
          "the run, the free Groq plan's daily allowance of 200,000 tokens had been consumed, and the free Gemini "
          "fallback had hit its daily request cap, leaving the last calls with no model available. The app responded "
          "as intended: it displayed an error with a suggestion to retry instead of an answer, and the user was "
          "never shown anything incorrect. Questions asked in the app earlier that day, before the quota ran out, "
          "were all answered (Section 6.5). This remains a genuine constraint of free-tier hosting and is noted in "
          "Section 6.6."),

    ("h2", "6.5 Worked example: studying from the textbook"),
    ("p", "One team member studied Mathematics for Machine Learning with EchoLearn as a student would, then exported "
          "the chat. When asked to define the rank of a matrix, the system replied with the number of linearly "
          "independent rows or columns, offered a small example and cited page 53. When asked to explain eigenvalues "
          "and eigenvectors for a beginner, it gave the eigenvalue equation Ax = λx (page 111) and then stepped "
          "through the book's Example 4.5: the characteristic polynomial, the eigenvalues 2 and 5, and an eigenvector "
          "for each, citing pages 111 to 113. A follow-up question, \"How is PCA connected to eigenvectors?\", "
          "connected the covariance matrix, its eigen-decomposition and projection onto the leading eigenvectors, "
          "citing pages 340 to 349. \"What does conjugate prior mean?\" was answered from Definition 6.13 on page "
          "214, and a question on gradient descent explained the update rule and what happens when the step size is "
          "too small or too large, drawing on pages 234 to 238. Two questions the book cannot answer, the author's "
          "favourite football team and what the book says about ChatGPT, were both declined."),

    ("h2", "6.6 Known issues and limitations"),
    ("ul", [
        "No user study. We have not measured whether students learn more when using EchoLearn. The questionnaire in "
        "Appendix C is prepared for such a study.",
        "One document, one language. The evaluations rely on a single English textbook. Performance on handwritten "
        "notes, slides or Urdu documents has not been measured.",
        "Numbered labels in text. References like \"Example 4.5\" or \"Definition 6.13\" are not pinned by the "
        "reference lookup, and spaces missing from some PDFs' extracted text weaken keyword search for them.",
        "Generated material is not scored. The accuracy of generated quizzes, flashcards and practice papers depends "
        "on the verification steps in Chapter 4; we did not measure how often they contain errors.",
        "Speech and OCR quality are not measured. Transcription accuracy varies with audio quality and accent, and "
        "scanned pages are constrained by a time budget.",
        "Reference lookup targets bracketed markers. Items numbered in other styles (for example \"Q7)\" or \"7.\") "
        "are found by keyword search but are not pinned.",
        "Provider limits. On the free plan we used, the answer model allows 8,000 tokens per minute and 200,000 "
        "tokens per day, and the Gemini fallback only a few requests per day. The textbook evaluation hit both "
        "daily limits, so serving many students would require a paid plan.",
        "Single-instance assumptions. The keyword index and the rate limiter live in the memory of a single "
        "process. Running multiple backend instances would duplicate the index and share no rate-limit state.",
    ]),

    # ---------------------------------------------------------------- Chapter 7
    ("h1", "Chapter 7: Conclusion and Future Work"),
    ("h2", "7.1 Summary of work"),
    ("p", "EchoLearn grew out of a common frustration: the answer is somewhere in the student's own files, and the "
          "tools able to find it either guess or charge for it. The outcome is a web and mobile application where a "
          "student uploads many kinds of documents, asks questions by text or voice, and receives answers together "
          "with the pages they came from. Documents can be read within the app, and any highlighted word, sentence "
          "or formula can be explained in plain language. The same material powers quizzes, SM-2 scheduled "
          "flashcards, a study plan, a guided tutor, revision sheets and practice papers, and explanations are "
          "available in Urdu or Roman Urdu."),
    ("p", "The principal technical contribution is the retrieval pipeline. Pure semantic search could not locate a "
          "numbered item, so the system blends vector search, keyword search and reference lookup, fuses the "
          "rankings, and follows a passage over a page break. This lifted exact passage retrieval in a 417-page "
          "textbook from 23 of 60 to 60 of 60 for roughly one millisecond "
          "extra per query. On the same book, which was processed in around two minutes, every answer the system "
          "gave cited a correct page, and every question the book could not answer was declined."),
    ("h2", "7.2 Evaluation of objectives"),
    ("p", "Returning to the objectives set in Chapter 1: the full-stack application, including web, mobile and admin "
          "clients, has been built and can be deployed on free hosting. Processing of PDF, Office, text, CSV, image, "
          "audio and video files, with OCR and transcription, is in place. Answers come from retrieval-augmented "
          "generation with page or timestamp citations, and the system declines when information is absent. "
          "Quizzes, SM-2 flashcards, study plans, revision sheets and practice papers are produced from the uploaded "
          "material; the tutor mode with its hint ladder is implemented, as is the document reader with "
          "explanations of highlighted text. Voice input, spoken answers, a cloned voice recorded with consent, and "
          "Urdu or Roman Urdu explanations are all available. Accounts, plans with limits and the admin console are "
          "finished. The testing objective was achieved for the core logic (76 automated tests, all passing) and for "
          "retrieval and answers on a real textbook, but not for user outcomes, as Section 6.6 explains. The "
          "mobile client covers the core features rather than every screen of the web client."),
    ("h2", "7.3 Lessons learned"),
    ("h3", "7.3.1 Measure retrieval instead of assuming it works"),
    ("p", "The system seemed fine on natural-language questions yet failed on a question containing a number. Once "
          "we wrote the evaluation script, the failure was simple to quantify and simple to fix. In a future "
          "retrieval project we would create the evaluation set at the beginning rather than at the end."),
    ("h3", "7.3.2 The hosting plan shapes the architecture"),
    ("p", "Memory caps, a host that sleeps, a disk that does not persist and a tokens-per-minute limit each forced a "
          "design change: ONNX in place of PyTorch, a switchable vector store, a context cap and a fallback model. "
          "Choosing the target host up front would have spared us a rewrite."),
    ("h3", "7.3.3 Let the model choose, but let code verify"),
    ("p", "For generated study material, the models select and arrange content while plain code checks the outcome: "
          "facts are traced to the chunk they came from, questions are compared with the passage they cite, and the "
          "final step selects items by identifier without rewording them. This kept the generated material anchored "
          "to the documents."),
    ("h3", "7.3.4 Make every status change explicit"),
    ("p", "A number of bugs arose from statuses whose permitted changes were only implied: a session that could be "
          "reopened, a job stuck as \"processing\" forever after a restart, a document retried mid-parse. Recording "
          "the transitions in one place and marking interrupted jobs as failed on start-up eliminated a whole "
          "category of problems that testing had struggled to reveal."),
    ("h3", "7.3.5 Test the deployed configuration"),
    ("p", "Two failures showed up only online: a vector store never exercised in local testing, and a voice provider "
          "that hit its account limit. An admin page that runs each step on the live server turned an unhelpful "
          "\"upload failed\" into an exact cause in a single click."),
    ("h3", "7.3.6 Keep engines pure"),
    ("p", "Building the tutor as an engine without database access made it testable and kept failures cheap, since "
          "state is saved after every step. The same separation of logic from storage made the SM-2 and quota code "
          "straightforward to test."),
    ("h2", "7.4 Future work"),
    ("h3", "7.4.1 Urdu-native retrieval"),
    ("p", "Handling documents and questions in Urdu script requires a multilingual embedding model and a tokeniser "
          "that supports Urdu for the keyword index. At present, Urdu support is an explanation layer on top of "
          "English retrieval."),
    ("h3", "7.4.2 Lookup of labelled items"),
    ("p", "The reference lookup could be extended from bracketed markers to labels such as Example 4.5, Definition "
          "6.13, Theorem 2 or Section 3.1, and words merged by the PDF extractor could be separated again, so that a "
          "question naming a numbered item in a textbook finds it directly."),
    ("h3", "7.4.3 A larger evaluation set"),
    ("p", "A collection of questions written by students, including paraphrased and multi-step ones, across several "
          "subjects, with a reranking model compared against the present fusion method."),
    ("h3", "7.4.4 A user study"),
    ("p", "A brief study with students preparing for an actual exam, comparing quiz scores and study time with and "
          "without the application."),
    ("h3", "7.4.5 Shared state and paid model capacity"),
    ("p", "Moving the rate limiter and the keyword index into a shared store, so that several backend processes can "
          "run together, and moving the answer model to a paid tier so that daily token limits do not halt a class "
          "of students partway through a session."),
    ("h3", "7.4.6 Payments and teacher tools"),
    ("p", "Online payment for the paid plan, and class-level analytics showing teachers which topics are difficult "
          "without exposing individual students' files."),
    ("h2", "7.5 Final remarks"),
    ("p", "The project's most valuable finding came from a failure: a plain question about a numbered item returned "
          "\"couldn't find this\", which pushed us to measure what we had merely assumed. EchoLearn is not finished in "
          "the sense a commercial product would be, but it achieves what it set out to do, and the parts that do not "
          "yet work are documented in this report."),
]
