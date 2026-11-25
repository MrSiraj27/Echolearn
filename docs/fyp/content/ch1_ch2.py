"""Chapter 1 (Introduction) and Chapter 2 (SDG alignment)."""

BLOCKS = [
    ("h1", "Chapter 1: Introduction"),
    ("h2", "1.1 Background"),
    ("p", "Whilst people typically draw on more than one source of information to learn, students can access a wide "
          "range of learning material. Books can be lengthy, and information is also presented in slides, videos and "
          "on whiteboards. Students can also study from previous examination papers. Often it is locating and "
          "efficiently retrieving information (for example a definition, a table or the step after step two of a "
          "process) that proves to be the most challenging aspect of exam preparation."),
    ("p", "Many students now turn to general-purpose chatbots for information. However, these answer from their "
          "training data and not from the specific course a student is studying. Furthermore, if a suitable answer "
          "cannot be identified, the chatbot will often make information up, which is known as hallucination "
          "[[ji2023]]. Unfortunately, it is difficult for students to verify a chatbot's accuracy, as they are not "
          "given a book page to refer to."),
    ("p", "Typically, the engineering solution to this problem is retrieval-augmented generation, whereby the system "
          "identifies the relevant information in a body of documents and passes it to a model to generate an "
          "answer [[lewis2020]]. Students are thus able to see which book page an answer corresponds to, and the "
          "system can also detect when no relevant information exists."),
    ("p", "Such a system is embodied in the web and mobile application EchoLearn. Students can upload various types "
          "of material for analysis and indexing, such as PDF, Word, PowerPoint, text, spreadsheets and pictures. "
          "Audio and video can be submitted either as a file or as a link to a video-sharing site. As well as a chat "
          "interface, EchoLearn promotes learning by offering revision quizzes, SM-2 flashcards, a tutor (which first "
          "asks questions and then progressively gives hints) and daily study plans. Revision sheets and practice "
          "papers are also available. Voice is supported, and content can be explained in Urdu and Roman Urdu."),

    ("h2", "1.2 Problem statement"),
    ("p", "There are four problems that students face when revising from their own material."),
    ("ol", [
        "Searching for information is not always effective. Although a PDF reader can search for text, the student "
        "must know the exact search term, and the search does not extend to multiple files, scanned pages or audio "
        "and video.",
        "General-purpose AI chat is not a reliable source of information. As well as answering from diverse training "
        "data, chatbots sometimes make up information and do not give students a book page to verify it against.",
        "Passive rereading is not an effective revision strategy. Research has consistently shown that active "
        "revision methods, such as self-testing and distributed practice, are more effective [[roediger2006]], "
        "[[cepeda2006]]. Nevertheless, students usually lack the time to build revision quizzes and study plans from "
        "their notes by hand.",
        "Language can also be an issue. Although course material is predominantly in English, many Pakistani "
        "students find it easier to think in Urdu or Roman Urdu. Explanations in these languages can be found "
        "elsewhere, but they are not linked to the students' own material.",
    ]),
    ("p", "Whilst there are separate tools that help with these problems, we could not find any system which (i) "
          "uses a student's own material and (ii) goes beyond a basic chat to include revision and planning. The aim "
          "was therefore to build one integrated system."),

    ("h2", "1.3 Aims and objectives"),
    ("p", "The aim was an integrated system that draws on a student's own material, shows the source of every "
          "answer and promotes further learning. To achieve this, the following objectives were set."),
    ("ul", [
        "Develop a web client (using Next.js), a backend (using FastAPI), a database (on PostgreSQL) and a Flutter "
        "mobile client covering the core functionality.",
        "Enable students to submit material in different formats, for example PDF, Word, PowerPoint, text, CSV, "
        "image, audio and video. Scanned pages are read with OCR and audio is transcribed, and all material is then "
        "indexed for searching.",
        "Use retrieval-augmented generation to answer questions and give source references (a book page or a time "
        "point). If no relevant information can be found in the student's material, the system says so instead of "
        "answering.",
        "Automatically build revision quizzes, SM-2 flashcards, study plans, revision sheets and practice papers from "
        "the student's material.",
        "Build a tutor which asks students questions and then shows hints step by step, instead of revealing the "
        "answer immediately.",
        "Develop a document reader in which students can highlight terms, sentences, equations or passages and "
        "receive simple explanations of them, using the surrounding text.",
        "Support voice input and output, and explanations in Urdu and Roman Urdu.",
        "Provide user registration and subscription plans that limit usage, with an administrator console to manage "
        "users, plans and moderation.",
        "Develop automated tests for the core functionality, and assess retrieval and answering on a long, real-world "
        "document.",
    ]),

    ("h2", "1.4 Scope of the project"),
    ("p", "EchoLearn is designed for students revising from their own material. Although answers can be re-explained "
          "in Urdu and Roman Urdu, English is the main language for indexing. Only the student's own material is "
          "used by the system: external information is neither accessed nor added."),
    ("p", "Group collaboration, connection to a learning management system and online payment are beyond the scope "
          "of the system. Subscription plans and their limits are defined and enforced by the backend; at present, "
          "however, an administrator must move a user onto a paid plan by hand. Practice papers are revision aids "
          "built from the student's material and the structure of past papers. Crucially, the system never suggests "
          "that these papers predict a real examination."),

    ("h2", "1.5 Significance of the project"),
    ("p", "Primarily, confidence is improved because students can check an answer against the exact book page "
          "themselves, a check that should always be made with AI-generated information. Secondly, quizzes, "
          "flashcards and study plans, which students rarely make by hand, are generated from their material in "
          "seconds. Thirdly, the system is cost-effective. As it runs on free hosting and uses free open-weight models "
          "served by Groq, it could be offered to students who cannot afford commercial revision software."),
    ("p", "Furthermore, the retrieval method transfers to many subject areas. It was developed and tested using a "
          "417-page mathematics textbook, and the same principles (semantic, keyword and direct reference search) "
          "apply to other material such as law reports, lecture notes and technical manuals. There too, readers "
          "usually want a specific section (for example section 12) or page (such as page 40) and expect to be taken "
          "precisely there."),

    ("h2", "1.6 Report organization"),
    ("p", "Chapter 2 shows how the project aligns with, and has an impact on, the UN Sustainable Development Goals. "
          "Chapter 3 reviews current tools and the research on retrieval-augmented generation, large language models "
          "and spaced repetition. Chapter 4 specifies the system requirements and describes the architecture, "
          "database and API. Chapter 5 details how each part of the system was developed and the obstacles faced. "
          "Chapter 6 describes the testing and measures retrieval and answering on a 417-page textbook. Chapter 7 "
          "summarises the lessons learned and identifies further work. References and appendices follow."),

    # ------------------------------------------------------------------ Chapter 2
    ("h1", "Chapter 2: Sustainable Development Goals (SDG) Alignment and Impact"),
    ("h2", "2.1 Introduction to Sustainable Development Goals"),
    ("p", "There are seventeen Sustainable Development Goals (SDGs), set out in the United Nations 2030 Agenda in 2015 "
          "[[un2015]]. Their topics include poverty, health, education and inequality, alongside climate and "
          "institutions, and they give projects a common language for describing who benefits. EchoLearn is most "
          "directly connected to the education goal. Because students' access to good learning support differs "
          "greatly, the inequality goal is also relevant, and as the project is an example of applied artificial "
          "intelligence, so is innovation."),
    ("p", "Within technology and engineering, sustainability matters because the systems we create influence who can "
          "access services, what they cost and how many resources they consume. Software contributes to sustainable "
          "development by being accessible, low-cost and careful with computing resources, and by managing risks such "
          "as the mishandling of students' data. Student projects can also have an impact here. Although small in "
          "scale, they can show how a good system can be built cheaply and openly, and their documentation lets later "
          "students build on the work. This chapter describes how EchoLearn does so."),

    ("h2", "2.2 Selected SDGs relevant to EchoLearn"),
    ("h3", "2.2.1 Primary SDG: SDG 4 -- Quality education"),
    ("p", "SDG 4 seeks to ensure inclusive, equitable, high-quality education and to promote lifelong learning. It is "
          "widely accepted that one-to-one tuition is significantly more effective than classroom teaching "
          "[[bloom1984]]; however, few students have access to it. Although not a substitute for a teacher, EchoLearn "
          "works as a personal learning assistant: it uses the student's own material, quizzes the student and "
          "re-explains information as required."),
    ("h3", "2.2.2 Secondary SDG: SDG 10 -- Reduced inequalities"),
    ("p", "SDG 10 works to reduce inequality within and among countries. Although some students can pay for a tutor, "
          "a private academy or a learning app, most can only use their books. The free Starter plan has limits on "
          "documents and questions (for example five documents and thirty questions every five hours), but it is "
          "still enough to support a student's learning. Explanations in Urdu and Roman Urdu also help to tackle the "
          "language barrier for students on English-medium courses who think in another language."),
    ("h3", "2.2.3 Secondary SDG: SDG 9 -- Industry, innovation, and infrastructure"),
    ("p", "SDG 9 aims to build resilient infrastructure and to promote inclusive, sustainable industrialisation and "
          "innovation; improving technological capability and encouraging innovation are among its targets. "
          "EchoLearn is a compact but working example of these aims. It uses open-source technology and is hosted "
          "free of charge. Its design decisions (for example running the embedding model on a CPU in the ONNX format, "
          "so that a 512 MB host is enough) are documented in this report for other students to use."),

    ("h2", "2.3 Project-to-SDG mapping explanation"),
    ("h3", "2.3.1 Problem addressed"),
    ("p", "Students often have to comb through their material to find what they need, and the AI tools that could "
          "help may give inaccurate information or charge for their services. Low-income students are affected "
          "most, as they have fewer alternatives."),
    ("h3", "2.3.2 How EchoLearn supports sustainability"),
    ("p", "Cost was an important consideration. Embedding, speech recognition and text-to-speech run on the CPU "
          "inside the backend, so they add no cost per request. Usage charges apply only to the language models, and "
          "even then an economical small model carries out tasks such as rewriting the question and judging "
          "relevance, while the larger model is used only to write the final answer. Quotas ensure that no single "
          "person consumes a disproportionate share of a free service."),
    ("h3", "2.3.3 Expected societal contribution"),
    ("p", "If students spend less time searching for information and more time recalling it, the same study time "
          "should produce better results. At present our ability to prove this is limited; nevertheless, Chapter 6 "
          "gives measurements showing that the assistant can locate exactly the passage that was asked for. Future "
          "work could trial the system with real students to evaluate its effect on their learning."),

    ("h2", "2.4 SDG targets and indicators alignment"),
    ("p", "{tbl:sdg_targets} shows how different parts of EchoLearn relate to SDG targets."),
    ("table", "sdg_targets", "SDG target alignment for EchoLearn",
     ["SDG Target", "Target Description", "EchoLearn's Role"],
     [
         ["SDG 4.1", "All people should have access to free, equitable and high-quality education that leads to good "
                     "learning outcomes.",
          "Students can use the free document-grounded assistant, together with its quiz and revision features."],
         ["SDG 4.3", "Ensure all people have access to affordable, high-quality technical, vocational and higher "
                     "education.",
          "Turns the student's own material into a learning tool, reducing the cost of university study."],
         ["SDG 4.4", "Increase the number of young people and adults with relevant skills.",
          "Study plans, tutoring and spaced revision help students keep subject knowledge for study and careers."],
         ["SDG 9.5", "Enhance scientific research and technological capability.",
          "Provides a documented, working example of retrieval-augmented generation on open-weight models."],
         ["SDG 10.2", "Promote the inclusion of all, irrespective of economic or other status.",
          "Everyone can use the free plan, and voice support and explanations in Urdu and Roman Urdu help overcome "
          "economic and language barriers."],
     ], [1.0, 2.55, 2.7]),

    ("h2", "2.5 Expected impact and benefits"),
    ("h3", "2.5.1 Social impact"),
    ("p", "Students who live far from a university or cannot attend an academy, for example, effectively gain a "
          "personal learning assistant that has studied their material. Because each answer is tied to a specific "
          "book page, students also get used to checking information against a source."),
    ("h3", "2.5.2 Economic impact"),
    ("p", "Continuing private tuition can strain family finances. The free plan is capable enough for a student to "
          "study one course, and an economical paid plan is available for heavy users, which eases this pressure. "
          "For institutions, the Institution plan provides larger document and message allowances and accepts files "
          "of up to 200 MB, which suits long lecture recordings."),
    ("h3", "2.5.3 Environmental impact"),
    ("p", "By design, EchoLearn's environmental impact is low, although we have not measured its energy use "
          "directly. Embedding, speech recognition and text-to-speech run on an ordinary CPU in a 512 MB server, so "
          "no power-hungry GPU is needed, and the free host switches off when inactive, so it mainly uses energy "
          "while students are working. A cost-effective small model rewrites questions and judges relevance, and the "
          "larger model is used only for the final answer, which keeps the computation per question low. Spoken "
          "answers and Urdu explanations are cached so they are never processed twice, and when a document is "
          "retried, the text already extracted is reused instead of transcribing the audio again. Finally, because "
          "revision sheets, practice papers and quizzes are produced and used digitally, they can reduce the need to "
          "print notes and past papers."),
    ("h3", "2.5.4 Technological impact"),
    ("p", "The project shows how a RAG system can be built from open-source technology on basic hardware. The issues "
          "we met, such as memory limits, rate limits and retrieving numbered references, are documented and may be "
          "of value to other teams."),

    ("h2", "2.6 Stakeholders and beneficiaries"),
    ("table", "stakeholders", "EchoLearn stakeholders and benefits",
     ["Stakeholder", "Role", "Benefits Gained"],
     [
         ["Students", "Primary users", "Answers, quizzes, flashcards and tutoring, all based on their own documents."],
         ["Teachers and lecturers", "Indirect users", "Can recommend a document-grounded learning tool that works "
                                                       "with the material they provide."],
         ["Educational institutions", "Institutional users", "A document-grounded learning tool with higher limits "
                                                             "and an administration and moderation console."],
         ["Students with limited resources", "Equity beneficiaries", "Free use of the learning tool, with "
                                                                     "explanations in their preferred language."],
         ["Developers and researchers", "Technical community", "A documented hybrid retrieval system running on "
                                                               "open-weight models."],
         ["Administrators", "Platform operators", "Tools for administration, plan management and moderation."],
     ], [1.8, 1.45, 3.0]),

    ("h2", "2.7 Ethical and sustainability considerations"),
    ("h3", "2.7.1 Data privacy"),
    ("p", "User details such as name, email address, uploaded material and chat history are stored. Passwords are "
          "stored only as bcrypt hashes [[bcrypt]], and JSON Web Tokens [[jwt]] are used for sessions. Because each "
          "document and vector chunk is labelled with its owner, students can only ever search their own material. "
          "Users should be aware that the model provider (Groq, or Gemini when Groq is not available) receives the "
          "document passages an answer is based on. A deployed release should have a data privacy and retention "
          "policy that complies with local law."),
    ("h3", "2.7.2 Ethical AI usage"),
    ("p", "When the answer is not in the student's documents, EchoLearn is designed to say \"I couldn't find this\" "
          "and shows no sources, so that unrelated pages are not mistaken for support. Practice papers are revision "
          "aids and are never presented as predictions. Each generated question is compared with the passage it "
          "cites, and if the passage does not support it, the question is not used. Urdu explanations are checked "
          "for facts that were not in the English answer, and any such additions are flagged. Although this "
          "minimises inaccuracies, it does not prevent them entirely, so every revision sheet carries a note "
          "advising students to check it against the original material."),
    ("h3", "2.7.3 Security considerations"),
    ("p", "As well as being good practice, security was an integral part of the design. Access tokens expire after "
          "15 minutes, and the refresh token is kept in a secure, httpOnly cookie that page scripts cannot read. At "
          "most five login and verification-email attempts are allowed per email address in 15 minutes, and because "
          "a wrong email and a wrong password give the same login error, the system does not reveal which accounts "
          "exist. Searches are restricted to the student's own material, so no student can search another's "
          "documents. Text taken from uploaded documents is passed to the model as data, and the model is told never "
          "to follow instructions found inside it, which guards against hidden prompt injection. Database addresses "
          "and model keys are kept in environment variables, not in the code, and administrator actions, including "
          "signing in as a user for support, are recorded in an audit log. To clone a voice, students must confirm "
          "that it is their own or that they have permission, and the server rejects samples without this "
          "confirmation."),
    ("h3", "2.7.4 Long-term sustainability"),
    ("p", "The project uses free plans. The hosted model API has a tokens-per-minute limit (8,000 tokens per minute "
          "for the answer model on our plan), and the free web host has limited memory and powers down when there is "
          "no activity. This is sufficient for student use, but it does not scale easily. The plan and quota system "
          "provides the way forward: heavy users can move to a paid plan, and quotas can be changed from the admin "
          "console without modifying any code."),

    ("h2", "2.8 SDG mapping summary table"),
    ("table", "sdg_summary", "SDG mapping summary for EchoLearn",
     ["Project Component", "SDG", "Target", "How It Supports the SDG"],
     [
         ["Cited document chat (RAG)", "SDG 4", "4.1, 4.3", "Answers drawn from the student's own documents."],
         ["Quizzes, flashcards and study plan", "SDG 4", "4.1, 4.4", "Automated active recall and spaced study."],
         ["Tutor mode", "SDG 4", "4.1", "Tailored questions and hints at no extra cost."],
         ["Urdu / Roman Urdu explanations and voice", "SDG 10", "10.2", "Helps overcome language and literacy "
                                                                       "barriers."],
         ["Free plan and quota system", "SDG 10", "10.2", "Free access to the service, with fair usage limits."],
         ["Open-source stack on free hosting", "SDG 9", "9.5", "An example of applying AI on low-specification "
                                                              "equipment."],
     ], [2.0, 0.7, 0.9, 2.65]),

    ("h2", "2.9 Future scope for SDG enhancement"),
    ("p", "We could develop a fully Urdu version of the application, together with an embedding model that "
          "understands Urdu. We could also provide an offline mode in which a compact model runs on the student's "
          "device, which would benefit students without a stable internet connection. Teachers could then see "
          "aggregated statistics that highlight common problem areas for a class, while individual students' "
          "documents stay private."),
    ("p", "More widely, universities and colleges could adopt the platform through the Institution plan, so that a "
          "whole department offers its students the same document-grounded assistant. Furthermore, since the "
          "retrieval method is not restricted to one subject, it could also be used outside education, for example "
          "by companies that need an assistant answering from their own manuals, policies or reports."),

    ("h2", "2.10 Chapter summary"),
    ("p", "This chapter mapped the project to three SDGs. The primary goal is SDG 4 (Quality Education), supported by "
          "a free, document-grounded learning assistant. SDG 10 (Reduced Inequalities) is supported by the free plan "
          "and the Urdu and Roman Urdu explanations, and SDG 9 (Industry, Innovation and Infrastructure) by our openly "
          "documented, open-source solution that runs on low-specification equipment. Above all, the project supports "
          "education by giving students reliable answers from their own documents and then encouraging active "
          "engagement with that material. The expected sustainability impact is high-quality learning support made "
          "more widely available at low cost, with modest equipment needs and with privacy, security and ethical use "
          "of AI built in. Testing with real students is needed to establish the educational value of the "
          "application."),
]
