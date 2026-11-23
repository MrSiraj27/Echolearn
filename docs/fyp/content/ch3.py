"""Chapter 3: Literature review."""

BLOCKS = [
    ("h1", "Chapter 3: Literature Review"),
    ("h2", "3.1 Introduction"),
    ("p", "This chapter summarises the literature that informed the development of EchoLearn. It first looks at "
          "existing tools for studying from documents. It then discusses retrieval-augmented generation, the use "
          "of large language models in education, and the key findings from learning science that support quizzes, "
          "spaced revision and tutoring. Finally, it describes the technical tools chosen and the reasons for "
          "selecting them. The key sources are listed in {tbl:litreview}."),

    ("h2", "3.2 Existing tools for studying from documents"),
    ("p", "There are three categories of tools that overlap with EchoLearn. Firstly, document-chat tools such as "
          "ChatPDF [[chatpdf]] and Google's NotebookLM [[notebooklm]] allow users to add sources and ask questions "
          "about them. Secondly, flashcard tools such as Quizlet [[quizlet]] and Anki [[anki]] help with "
          "memorisation. Thirdly, general chatbots can respond on a wide range of topics but are not tied to a "
          "particular document. We compare these tool types by their primary purpose rather than through a "
          "detailed feature comparison, which would quickly become outdated."),
    ("h3", "3.2.1 The grounding gap"),
    ("p", "General chatbots form their answers from training data. This is the wrong source for a question about a "
          "student's lecture notes, which may use the lecturer's own terminology and numbering, or cover recent "
          "material the model has never seen. Document-chat tools resolve this by first retrieving the relevant "
          "passages. Nevertheless, we repeatedly ran into problems with references. Students commonly ask about a "
          "specific numbered exercise, question or page, but a search based purely on meaning treats the number as "
          "almost meaningless. Chapter 6 quantifies this issue on a real document collection."),
    ("h3", "3.2.2 The practice gap"),
    ("p", "Finding the information a student wants to learn does not mean they have learned it. Flashcard tools are "
          "excellent for memorisation, but the student has to create the cards. Document-chat tools are good at "
          "locating information, but the interaction ends once the student has read the answer. EchoLearn combines "
          "the strengths of both: the same indexed pages are used for quizzes, flashcards that come back on a "
          "schedule, a study plan with daily targets, and a tutor that first asks a question and then gives hints "
          "before revealing the answer."),

    ("h2", "3.3 Retrieval-augmented generation"),
    ("p", "Lewis et al. [[lewis2020]] combined a pretrained sequence-to-sequence model with a dense vector index of "
          "Wikipedia. They found that responses generated from retrieved passages were more factual on "
          "knowledge-intensive tasks than those from the model alone. EchoLearn uses the same architecture but "
          "substitutes the student's documents for Wikipedia."),
    ("p", "There are two broad approaches to retrieval. Sparse retrieval, such as BM25, scores passages according "
          "to how many of the search terms they contain, giving rarer terms more weight and taking passage length "
          "into account [[robertson2009]]. Dense retrieval encodes queries and passages as vectors and then compares "
          "them. Karpukhin et al. [[karpukhin2020]] showed that a dense retriever can outperform BM25 at open-domain "
          "question answering. Dense retrieval is good at capturing meaning and is robust to paraphrasing, but it is "
          "weaker at matching exact text, numbers and unusual names, where BM25 is stronger. Karpukhin et al. also "
          "observed that BM25 still performed better on a dataset in which questions and passages shared many "
          "words."),
    ("p", "Because their weaknesses differ, many systems use both kinds of retriever and combine their results. "
          "Reciprocal rank fusion [[cormack2009]] does this without any training: every ranked list adds "
          "1/(k + rank) to a passage's score, with k set to 60 in the original paper, and passages are then ordered "
          "by their total score. We use this method to combine EchoLearn's vector and keyword search. EchoLearn's "
          "embedding model is all-MiniLM-L6-v2, a sentence-transformer [[reimers2019]] based on the distilled "
          "MiniLM architecture [[wang2020]]. It produces 384-dimensional vectors and is light enough to run on a "
          "CPU."),

    ("h2", "3.4 Large language models in education"),
    ("p", "Large language models are built on the transformer architecture [[vaswani2017]]. Kasneci et al. "
          "[[kasneci2023]] reviewed their use in education. They identified benefits such as personalised "
          "explanations and feedback and content generation, alongside concerns about over-dependence, bias and "
          "inaccuracy. Mollick and Mollick [[mollick2023]] described seven roles for AI in teaching, including "
          "tutor, coach and tool, and provided example prompts. Both favour using the model as an aid, with the "
          "student remaining responsible for checking the accuracy of its output."),
    ("p", "The central technical concern is hallucination, where a model produces text that has no basis in its "
          "input or in fact [[ji2023]]. In education this is especially problematic, because students may absorb "
          "the incorrect information into their own understanding. To prevent this, EchoLearn bases every response "
          "on retrieved passages and is able to decline to answer."),
    ("h3", "3.4.1 Open-weight models served through Groq"),
    ("p", "Answers are produced by gpt-oss-120b, while the smaller gpt-oss-20b model handles query rewriting, "
          "relevance grading and follow-up question suggestions. Both are open-weight reasoning models released "
          "under the Apache 2.0 licence [[openai2025]] and served through Groq's low-latency hosted API [[groq]]. "
          "We chose them because they are free to use at student scale and could later be self-hosted if the "
          "platform outgrows the free hosted tier. Gemini is configured as a backup for when the main call fails "
          "or is rate-limited."),
    ("h3", "3.4.2 Prompting for grounded answers"),
    ("p", "Our prompt requires the model to base its responses only on the supplied passages and to state clearly "
          "when it cannot answer. The level of detail should suit the question, pages should be cited, and the "
          "response should be in the language of the question. We also learned that clear rules were essential for "
          "numbered references. Textbooks print section, equation, example and page numbers close together, and a "
          "numbered item can run across two passages, so without such rules the model struggled to tell where an "
          "item began and ended. The prompt is reproduced in Appendix B."),

    ("h2", "3.5 Learning science behind the study tools"),
    ("p", "Three key findings from cognitive psychology shaped the study tools. The testing effect shows that "
          "recalling information from memory is better for long-term learning than rereading it [[roediger2006]]. "
          "Accordingly, in addition to summaries, EchoLearn provides quizzes and question-led tutoring. The spacing "
          "effect shows that revision spread out over time is more effective than revision crammed together "
          "[[cepeda2006]], which follows from the forgetting curve first described by Ebbinghaus "
          "[[ebbinghaus1885]]. The SM-2 algorithm [[wozniak1990]] turns this principle into a revision schedule: "
          "the interval between reviews grows after each successful recall and is reset after a failed one. "
          "EchoLearn uses SM-2 for its daily flashcard review."),
    ("p", "The third finding concerns tutoring. Bloom found that students taught individually achieved results "
          "about two standard deviations higher than those taught in conventional classrooms [[bloom1984]]. Later "
          "research showed that computer tutors giving step-by-step feedback can come close to the effectiveness of "
          "human tutors [[vanlehn2011]]. In line with this, EchoLearn's tutor first asks a question, evaluates the "
          "student's response against the relevant passages, provides increasingly strong hints, and only then "
          "reveals the answer."),

    ("h2", "3.6 Speech and language support"),
    ("p", "Lectures are transcribed with Whisper [[radford2022]], an encoder-decoder transformer trained on 680,000 "
          "hours of labelled audio. For speed, the faster-whisper implementation [[fasterwhisper]] is used with "
          "8-bit weights, running on the CPU. Piper [[piper]], a neural text-to-speech engine that also runs "
          "locally, reads responses aloud. Urdu and Roman Urdu are not used for retrieval: the system first "
          "answers in English from the documents and then produces an explanation in the requested language. "
          "Retrieval quality is therefore unaffected, and this extra step is easy to cache and to control through "
          "quotas."),

    ("h2", "3.7 Technical frameworks and tools"),
    ("h3", "3.7.1 FastAPI"),
    ("p", "FastAPI [[fastapi]] is a Python web framework that uses type hints. It validates input and output "
          "automatically and generates an OpenAPI specification, which helped us keep track of the size of the API "
          "(147 endpoints). Python was the obvious choice of language, as the PDF, OCR, speech and embedding "
          "libraries we needed were all available in it."),
    ("h3", "3.7.2 Next.js and React"),
    ("p", "The web application is built with Next.js [[nextjs]] and React. Route groups allow the sign-in pages, "
          "the main application and the admin console to share page layouts while keeping their separate code "
          "apart. Server-sent events are used to stream responses as they are generated."),
    ("h3", "3.7.3 PostgreSQL and vector stores"),
    ("p", "User, document, chat, study and log data are stored in PostgreSQL [[postgres]]. Its JSON columns allow "
          "quiz questions, plan limits and citations to be stored flexibly, while relational constraints are kept "
          "everywhere else. Embeddings are stored either in a local, disk-based vector database (Chroma "
          "[[chroma]]) or in the cloud (Qdrant [[qdrant]]) when the host has no permanent disk. A selector module "
          "chooses between the two based on an environment variable, and both share the same interface."),
    ("h3", "3.7.4 LangGraph"),
    ("p", "The question-answering flow is built as a state graph with LangGraph [[langgraph]], with nodes that "
          "understand the question, retrieve passages, grade them and write the answer. Expressing it as a graph "
          "makes the flow of the system easy to follow. For streaming, the endpoint calls the same nodes directly "
          "so that the answer can be returned as it is generated."),

    ("h2", "3.8 Structured literature review table"),
    ("p", "{tbl:litreview} lists the key sources alongside their main findings, limitations and relevance to this "
          "project."),
    ("table", "litreview", "Structured literature review summary",
     ["Source", "Area", "Key finding", "Limitation", "Relevance to EchoLearn"],
     [
         ["Lewis et al. (2020) [[lewis2020]]", "Retrieval-augmented generation",
          "Generating from retrieved passages improves factual accuracy on knowledge-intensive tasks.",
          "Only tested on Wikipedia, not on personal study material.",
          "Basis for document-grounded answering."],
         ["Karpukhin et al. (2020) [[karpukhin2020]]", "Dense retrieval",
          "Dense retrieval can outperform BM25 on open-domain questions.",
          "Needs training data; BM25 still did better where questions and passages share many words.",
          "Supports vector search and motivates adding keyword search."],
         ["Robertson and Zaragoza (2009) [[robertson2009]]", "Sparse retrieval",
          "BM25 scores passages by term frequency, term rarity and passage length.",
          "Matches words rather than meaning.",
          "Used for keyword and exact-number search."],
         ["Cormack et al. (2009) [[cormack2009]]", "Rank fusion",
          "Reciprocal rank fusion combines rankings without training and outperformed other methods.",
          "Weights all input rankings equally.",
          "Combines dense and keyword search results."],
         ["Ji et al. (2023) [[ji2023]]", "Hallucination",
          "Reviews how and why generated text can be unsupported by its source.",
          "Current solutions are only partly effective.",
          "Motivates grounded answers and the ability to decline."],
         ["Kasneci et al. (2023) [[kasneci2023]]", "LLMs in education",
          "Discusses the benefits and risks of using LLMs in education.",
          "Mainly theoretical, with few measured results.",
          "Positions the assistant as support, with students verifying sources."],
         ["Roediger and Karpicke (2006) [[roediger2006]]", "Testing effect",
          "Practising recall from memory aids long-term retention more than re-reading.",
          "Lab experiments using short texts.",
          "Basis for quizzes and question-led tutoring."],
         ["Cepeda et al. (2006) [[cepeda2006]]", "Spacing effect",
          "Spreading out revision sessions improves recall compared with cramming.",
          "The best spacing depends on how far away the test is.",
          "Basis for SM-2 flashcard scheduling."],
         ["VanLehn (2011) [[vanlehn2011]]", "Tutoring systems",
          "Computer tutors giving step-level feedback nearly match human tutors.",
          "Mostly studied in structured subjects such as physics.",
          "Informs the hint ladder in tutor mode."],
         ["Radford et al. (2022) [[radford2022]]", "Speech recognition",
          "Large-scale weakly supervised training produces robust speech recognition.",
          "Accuracy drops with noisy audio or heavy accents.",
          "Transcribes lectures and videos so they can be searched."],
     ], [1.2, 0.95, 1.55, 1.3, 1.3]),
]
