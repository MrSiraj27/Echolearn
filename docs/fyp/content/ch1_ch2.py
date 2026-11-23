"""Chapter 1 (Introduction) and Chapter 2 (SDG alignment)."""

BLOCKS = [
    ("h1", "Chapter 1: Introduction"),
    ("h2", "1.1 Background"),
    ("p", "Few people learn solely from one well-structured source. Students may have course-related information in "
          "many different forms, including books that can run to several hundred pages, slide decks, video "
          "lectures, photographs of a whiteboard and even old examination papers. Often, the real challenge in "
          "preparing for an exam is not the reading itself but efficiently finding particular information, such as "
          "a definition, a table or the step that follows step two of a process."),
    ("p", "Whilst many students now consult generic chatbots for assistance, these respond based on their training "
          "data and not on a student's specific course. They will often fabricate an answer if they cannot identify "
          "the correct one, which is known as hallucination [[ji2023]]. For a student this is problematic, as they "
          "cannot easily check whether an answer is correct by referring back to the relevant page of a book."),
    ("p", "The typical engineering solution to this issue is a system built on a technique known as "
          "retrieval-augmented generation (RAG). Instead of responding from previous knowledge, such a system "
          "identifies the sections of a document collection that are relevant to a query and passes them to a model "
          "to base its answer on [[lewis2020]]. This allows students to see which page an answer relates to, and "
          "also enables the system to recognise when there is no matching information."),
    ("p", "This functionality is implemented in EchoLearn, a web and mobile application. Students can upload their "
          "own resources in a variety of formats, including PDF, Word, PowerPoint, text, spreadsheets, images, "
          "audio and video (both as files and via a link to a video-sharing website). This material is then "
          "analysed and indexed. Natural-language queries can then be answered, and students can see which pages "
          "each response is drawn from. In addition to the chat function, EchoLearn encourages further learning by "
          "providing revision quizzes; SM-2 flashcards; a tutor which first asks students questions and then "
          "progressively provides guidance; a daily study plan; revision sheets and practice papers. Voice "
          "features are also available, and explanations can be given in Urdu and Roman Urdu."),

    ("h2", "1.2 Problem statement"),
    ("p", "Students attempting to revise from their own resources face four related challenges."),
    ("ol", [
        "Searching for information is inefficient. Although a PDF viewer has a search function, it can only be "
        "used if a student knows precisely which words to search for. It is also unable to search across "
        "several files, scanned pages or audio and video.",
        "Generic AI chat is not a dependable source of information for academic work. As well as deriving its "
        "responses from widely varied training data, it can fabricate information, and it does not give students "
        "a page number to cross-reference.",
        "Passive re-reading is not an effective study technique. Extensive research has shown that active "
        "approaches such as self-testing and revision spread over several days work better [[roediger2006]], "
        "[[cepeda2006]]. However, students generally lack the time to create quizzes and revision schedules from "
        "their own notes by hand.",
        "Language is also a challenge for many Pakistani students. Although most course material is in English, "
        "students frequently think more comfortably in Urdu or Roman Urdu. Explanations in these languages are "
        "available elsewhere, but they are not tied to the student's own resources.",
    ]),
    ("p", "Whilst separate tools address some of the above issues, we could not identify a system which both (i) "
          "bases its responses on a student's own resources and (ii) carries on into practice, revision and "
          "planning. The intention of this project was therefore to combine these functions in one system."),

    ("h2", "1.3 Aims and objectives"),
    ("p", "The aim was to create an end-to-end system that answers queries based exclusively on a student's own "
          "resources, shows the source of each answer, and encourages further learning. To achieve this, the "
          "following objectives were pursued."),
    ("ul", [
        "Build a web client (developed with Next.js), a backend (built with FastAPI) and a database (based on "
        "PostgreSQL), together with a Flutter mobile client covering the essential functionality.",
        "Accept and process a range of formats, such as PDF, Word, PowerPoint, text, CSV, images, audio and video. "
        "Scanned pages are read with OCR and audio is converted to text, and all resources are then indexed ready "
        "for querying.",
        "Answer queries using retrieval-augmented generation, with citations showing the page or time point each "
        "answer relates to. If no relevant information is present in a student's resources, the system declines "
        "to answer.",
        "Automatically create revision quizzes, SM-2 flashcards, study plans, revision sheets and practice papers "
        "from student resources.",
        "Implement a tutor that first asks students questions and then displays hints step by step rather than "
        "supplying the answer directly.",
        "Implement a document reader in which students can select words, phrases, equations or passages and "
        "receive straightforward explanations based on the surrounding text.",
        "Enable voice input and spoken answers, with explanations also available in Urdu and Roman Urdu.",
        "Provide user accounts, subscription plans with usage limits, and an admin console for managing users, "
        "limits and moderation.",
        "Write automated tests for the key system functionality, and assess retrieval and answer quality on long, "
        "real-world documents.",
    ]),

    ("h2", "1.4 Scope of the project"),
    ("p", "EchoLearn is intended for students revising from their own resources. It is optimised for English "
          "material: answers can be re-explained in Urdu and Roman Urdu, but resources are indexed with an English "
          "embedding model. The system operates purely within a student's resources and does not access or add "
          "information from outside them."),
    ("p", "Real-time group working, integration with a learning management system and online payments are outside "
          "the scope of the system. Subscription plans are stored in the database and enforced by the backend, but "
          "an administrator currently has to move a user to a paid plan manually. Practice papers are revision "
          "aids built from a student's resources and the structure of past papers; the application never claims "
          "that they predict an actual exam."),

    ("h2", "1.5 Significance of the project"),
    ("p", "Primarily, the system builds trust, as students can check every response against the relevant page "
          "themselves, which is something that should always be done with AI-generated content. Secondly, it saves "
          "time: quizzes, flashcards and study plans, which students rarely create by hand, can be generated from "
          "their resources in seconds. Thirdly, it is economical. Because it runs on free hosting and uses "
          "open-weight models served by Groq, the system could be offered to students who cannot afford commercial "
          "revision applications."),
    ("p", "The retrieval approach is not specific to one discipline. It was developed and tested on a 417-page "
          "mathematics textbook, and the same method (semantic search combined with keyword search and direct "
          "reference lookup) applies to other material such as law reports, lecture notes and technical manuals, "
          "where readers also ask for a particular section (for example \"section 12\") or page (such as "
          "\"page 40\") and expect to be taken to exactly that place."),

    ("h2", "1.6 Report organization"),
    ("p", "Chapter 2 relates the project to the United Nations Sustainable Development Goals. Chapter 3 reviews "
          "current tools and the research on retrieval-augmented generation, large language models in education "
          "and spaced repetition. Chapter 4 details the system requirements, architecture, database and API. "
          "Chapter 5 describes how each part of the system was developed and the challenges encountered. Chapter 6 "
          "outlines the testing and the measured evaluation of retrieval and answer quality on a 417-page "
          "textbook. Chapter 7 concludes with lessons learned and future work, followed by the references and "
          "appendices."),

    # ------------------------------------------------------------------ Chapter 2
    ("h1", "Chapter 2: Sustainable Development Goals (SDG) Alignment and Impact"),
    ("h2", "2.1 Introduction to Sustainable Development Goals"),
    ("p", "There are seventeen Sustainable Development Goals (SDGs), set out in the United Nations 2030 Agenda "
          "adopted in 2015 [[un2015]]. They cover areas such as poverty, health and education, as well as "
          "inequality, climate and institutions, and give projects a shared vocabulary for describing who benefits. "
          "EchoLearn relates most directly to education. Inequality is also relevant, as students' access to good "
          "learning support varies greatly, and so is innovation, since the project is a practical example of "
          "applied artificial intelligence."),
    ("p", "Sustainability matters in technology and engineering because the systems we build shape who can access "
          "services, how much they cost and how many resources they consume. A software project contributes to "
          "sustainable development when it widens access, lowers cost and uses computing resources carefully, and "
          "when its risks, such as misuse of personal data, are handled responsibly. Student projects have a part "
          "to play here too: they are small, but they can show that a useful system can be built cheaply and "
          "openly, and they document the approach so that others can build on it. This chapter explains how "
          "EchoLearn contributes in this way."),

    ("h2", "2.2 Selected SDGs relevant to EchoLearn"),
    ("h3", "2.2.1 Primary SDG: SDG 4 -- Quality education"),
    ("p", "SDG 4 aims to ensure inclusive and equitable quality education and promote lifelong learning "
          "opportunities for all [[un2015]]. One-to-one "
          "tuition is widely recognised as being far more effective than classroom teaching [[bloom1984]], yet few "
          "students can access it. EchoLearn is not a replacement for a teacher, but it acts as a patient study "
          "assistant that works from a student's own material, quizzes them, and re-explains points on request."),
    ("h3", "2.2.2 Secondary SDG: SDG 10 -- Reduced inequalities"),
    ("p", "SDG 10 aims to reduce inequality within and among countries [[un2015]]. Whereas some students can pay "
          "for a tutor, a private academy or a learning app, many only have access to "
          "their textbooks. Although EchoLearn's free Starter plan has usage limits (for example five documents and "
          "30 questions every five hours), it is still enough to support a course. Explanations in Urdu and Roman "
          "Urdu also help to bridge the language gap for students on English-medium courses who think in a "
          "different language."),
    ("h3", "2.2.3 Secondary SDG: SDG 9 -- Industry, innovation, and infrastructure"),
    ("p", "SDG 9 aims to build resilient infrastructure, promote inclusive and sustainable industrialisation and "
          "foster innovation [[un2015]]; its targets include improving technological capability and encouraging "
          "innovation. EchoLearn is a compact "
          "but fully working example: document processing, a vector index, a language model and a web application, "
          "all built with open-source technology and hosted for free. The design decisions made during the project, "
          "for instance running the embedding model on a CPU through ONNX so that a 512 MB host is enough, are "
          "documented in this report so that other students can reuse them."),

    ("h2", "2.3 Project-to-SDG mapping explanation"),
    ("h3", "2.3.1 Problem addressed"),
    ("p", "Students spend time sifting through their own documents to find the information they need, and the AI "
          "tools that could help may fabricate answers or charge for their services. Lower-income students are "
          "affected most, as they have fewer alternatives."),
    ("h3", "2.3.2 How EchoLearn supports sustainability"),
    ("p", "Affordability was an important design consideration. The embedding model, speech recognition and "
          "text-to-speech all run on the CPU within the backend process, so they add no cost per request. Only the "
          "language models are billed by usage, and even then an economical small model handles steps such as "
          "rewriting the query and grading relevance, while the larger model is reserved for writing the final "
          "answer. Plan quotas also ensure that no individual uses a disproportionate share of a free service."),
    ("h3", "2.3.3 Expected societal contribution"),
    ("p", "With less time spent searching for information and more time spent practising recall, the same amount of "
          "study should give better results. Our ability to demonstrate this is currently limited; however, "
          "Chapter 6 presents measurements showing that the assistant finds exactly the passage a student asks "
          "for. The next step would be to test the system with real students to assess the learning benefits."),

    ("h2", "2.4 SDG targets and indicators alignment"),
    ("p", "{tbl:sdg_targets} shows how different parts of EchoLearn relate to specific SDG targets."),
    ("table", "sdg_targets", "SDG target alignment for EchoLearn",
     ["SDG Target", "Target Description", "EchoLearn Contribution"],
     [
         ["SDG 4.1", "Everyone should have access to free, equitable and high-quality education that achieves good "
                     "learning outcomes.",
          "Students can use a free version of the document-grounded assistant, along with its quiz and revision "
          "features."],
         ["SDG 4.3", "Ensure equal access to affordable, high-quality technical, vocational and higher education.",
          "Turns a student's own material into a study aid, reducing the cost of university-level study."],
         ["SDG 4.4", "Increase the proportion of young people and adults with relevant skills.",
          "Study plans, tutoring and spaced review help students retain subject knowledge for exams and "
          "employment."],
         ["SDG 9.5", "Improve scientific research and technological capability.",
          "Provides a documented, working example of retrieval-augmented generation on open-weight models."],
         ["SDG 10.2", "Promote the inclusion of all, regardless of economic or other status.",
          "Everyone can use the free plan, and Urdu and Roman Urdu explanations and voice features reduce economic "
          "and language barriers."],
     ], [1.0, 2.55, 2.7]),

    ("h2", "2.5 Expected impact and benefits"),
    ("h3", "2.5.1 Social impact"),
    ("p", "Students who, for instance, live far from a university or cannot attend an academy effectively gain a "
          "personal study assistant that has read their notes. Because every answer comes with its page, they also "
          "develop the habit of checking information against a source."),
    ("h3", "2.5.2 Economic impact"),
    ("p", "Ongoing private tuition can be a financial burden for families. A free plan that is adequate for one "
          "course, plus an affordable paid plan for heavy users, partly relieves this. For institutions, the "
          "Institution plan offers higher document and message allowances and accepts files of up to 200 MB, which "
          "suits long lecture recordings."),
    ("h3", "2.5.3 Environmental impact"),
    ("p", "EchoLearn's environmental footprint is small by design, although we have not measured its energy use "
          "directly. The embedding model, speech recognition and text-to-speech run on an ordinary CPU in a 512 MB "
          "server rather than on a GPU, and the free host sleeps when it is idle, so it uses power mainly when "
          "students are working. Cheap steps such as query rewriting and relevance grading use a small model, and "
          "the larger model is called only to write the final answer, which reduces the computation behind each "
          "question. Spoken answers and Urdu explanations are cached, so the same text is never processed twice, "
          "and a retry reuses text that was already extracted instead of transcribing a recording again. Finally, "
          "revision sheets, practice papers and quizzes are produced and used digitally, which can reduce the "
          "printing of notes and past papers."),
    ("h3", "2.5.4 Technological impact"),
    ("p", "The project shows how a RAG system can be built from open-source technologies even on minimal hardware. "
          "The issues we met, including memory limits, rate limits and retrieving numbered references, are "
          "documented and may prove valuable to other teams."),

    ("h2", "2.6 Stakeholders and beneficiaries"),
    ("table", "stakeholders", "EchoLearn stakeholders and benefits",
     ["Stakeholder", "Role", "Benefit from EchoLearn"],
     [
         ["Students", "Primary users", "Answers, quizzes, flashcards and tutoring, all based on the student's own "
                                       "documents."],
         ["Teachers and lecturers", "Indirect users", "Can recommend to students a study aid that works with the "
                                                       "material the teacher supplied."],
         ["Educational institutions", "Institutional users", "A study aid with higher limits, plus an "
                                                             "administration and moderation console."],
         ["Students with limited resources", "Equity beneficiaries", "Free use of the study aid, with explanations "
                                                                     "available in their preferred language."],
         ["Developers and researchers", "Technical community", "A documented example of a hybrid retrieval system "
                                                               "running on open-weight models."],
         ["Administrators", "Platform operators", "Tools for administration, plan management and moderation."],
     ], [1.8, 1.45, 3.0]),

    ("h2", "2.7 Ethical and sustainability considerations"),
    ("h3", "2.7.1 Data privacy"),
    ("p", "EchoLearn stores user details including name, email address, documents and chat history. Passwords are "
          "stored only as bcrypt hashes [[bcrypt]], and sessions are managed with short-lived JSON Web Tokens "
          "[[jwt]]. Every document and vector chunk is tagged with its owner and searches are filtered by that "
          "owner, so a student's documents are never searched for another student. Users should be aware that the "
          "model provider (Groq, or Gemini when Groq is unavailable) receives the document passages an answer is "
          "based on. A production release would need a suitable privacy policy and a data-retention policy that "
          "complies with local law."),
    ("h3", "2.7.2 Ethical AI usage"),
    ("p", "When the answer is not in the documents, EchoLearn is designed to respond with \"I couldn't find this\" "
          "and shows no sources, so that unrelated pages are not mistaken for support. Practice papers are provided "
          "as revision aids and are never presented as predictions. Each generated question is compared with the "
          "passage it cites and discarded if the passage does not support it. Urdu explanations are checked for "
          "facts that were not in the English answer, and any such facts are flagged. These checks reduce errors "
          "but do not eliminate them, so every revision sheet carries a note advising students to cross-check it "
          "against the original documents."),
    ("h3", "2.7.3 Security considerations"),
    ("p", "Security was treated as part of responsible development, not as an afterthought. Access tokens expire "
          "after 15 minutes, and the refresh token is kept in a secure, httpOnly cookie that page scripts cannot "
          "read. Login and verification-email requests are limited to 5 attempts per 15 minutes per email address, "
          "and the login error is the same for a wrong email or a wrong password, so the system does not reveal "
          "which accounts exist. Every query is filtered by the document's owner, so one user can never search "
          "another user's files. Text taken from uploaded documents is passed to the model as data, and the model "
          "is told never to follow instructions found inside it, which protects against prompt injection hidden in "
          "a document. Secrets such as the database address and provider keys are kept in environment variables, "
          "not in the code, and administrator actions, including signing in as a user for support, are written to "
          "an audit log. Voice cloning requires the user to confirm that the voice is their own or that they have "
          "permission, and the server rejects samples without that confirmation."),
    ("h3", "2.7.4 Long-term sustainability"),
    ("p", "The project relies on free plans. The hosted model API has a tokens-per-minute limit (8,000 tokens per "
          "minute for the answer model on our plan), and the free web host has limited memory and goes to sleep "
          "when idle. This is adequate for a student project but does not scale easily. The plan and quota system "
          "provides the way forward: heavy users can move to a paid plan, and plan quotas can be changed from the "
          "admin console without any code changes."),

    ("h2", "2.8 SDG mapping summary table"),
    ("table", "sdg_summary", "SDG mapping summary for EchoLearn",
     ["Project Component", "SDG", "Target", "Contribution"],
     [
         ["Cited document chat (RAG)", "SDG 4", "4.1, 4.3", "Accurate answers based on the student's own "
                                                            "documents."],
         ["Quizzes, flashcards, study plans", "SDG 4", "4.1, 4.4", "Active recall and spaced revision delivered "
                                                                   "automatically."],
         ["Tutor mode", "SDG 4", "4.1", "Personalised questioning and hints at no extra charge."],
         ["Urdu / Roman Urdu explanations, voice", "SDG 10", "10.2", "Reduces language and literacy barriers."],
         ["Free plan and quota system", "SDG 10", "10.2", "Free access with fair-use limits."],
         ["Open-source stack on free hosting", "SDG 9", "9.5", "A reproducible example of applying AI on minimal "
                                                              "hardware."],
     ], [2.0, 0.7, 0.9, 2.65]),

    ("h2", "2.9 Future scope for SDG enhancement"),
    ("p", "To strengthen this alignment further, we could build a fully Urdu version of the application, together "
          "with an embedding model that understands Urdu documents. We could also add an offline mode in which a "
          "small model runs on the student's device, which would help those with unreliable internet access. "
          "Finally, anonymised class-level statistics could show teachers which areas a group finds difficult, "
          "without revealing any individual student's documents."),
    ("p", "On a larger scale, the platform could be adopted by universities and colleges through the Institution "
          "plan, so that a whole department offers the same document-grounded assistant to all of its students. "
          "Because the retrieval design is not tied to one subject, it could also be adopted outside education, "
          "for example by organisations that need answers grounded in their own manuals, policies or reports."),

    ("h2", "2.10 Chapter summary"),
    ("p", "This chapter linked EchoLearn to three Sustainable Development Goals. Its primary goal is SDG 4, Quality "
          "Education, through a free, document-grounded assistant with quizzes, spaced review, study plans and "
          "tutoring. Its secondary goals are SDG 10, Reduced Inequalities, through a free plan and explanations in "
          "Urdu and Roman Urdu, and SDG 9, Industry, Innovation and Infrastructure, through a documented, "
          "open-source system that runs on minimal hardware. The project contributes mainly by giving students "
          "trustworthy answers tied to their own pages and by turning the same material into active practice. Its "
          "expected sustainability impact is wider access to study support at low cost, with modest computing "
          "needs and with privacy, security and ethical use of AI built into the design. A study with real "
          "students is needed to confirm the learning benefits."),
]
