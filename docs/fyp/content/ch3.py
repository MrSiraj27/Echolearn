"""Chapter 3: Literature review."""

BLOCKS = [
    ("h1", "Chapter 3: Literature Review"),
    ("h2", "3.1 Introduction"),
    ("p", "This chapter reviews the literature that informed the development of EchoLearn. Its sections cover "
          "document-based learning tools, retrieval-augmented generation (RAG), large language models, and the key "
          "learning-science principles behind the quiz, spaced-study and tutoring features, followed by the technical "
          "tools chosen. The key literature is listed in {tbl:litreview}."),

    ("h2", "3.2 Existing tools for studying from documents"),
    ("p", "EchoLearn overlaps with three kinds of document-based learning tools. Firstly, document-chat tools such as "
          "ChatPDF [[chatpdf]] and Google's NotebookLM [[notebooklm]] let users add documents and ask questions about "
          "them. Secondly, flashcard tools such as Quizlet [[quizlet]] and Anki [[anki]] support memorisation. "
          "Thirdly, generic chatbots can discuss a wide variety of topics but are not tied to a document. We describe "
          "each category by its main function rather than analysing every feature in detail, since a feature "
          "comparison would quickly become outdated."),
    ("h3", "3.2.1 The grounding gap"),
    ("p", "Generic chatbots form their answers from training data. This is unsuitable for a question about a "
          "student's lecture notes, which may use the lecturer's own terminology and cover new material the model has "
          "never seen. Document-chat tools overcome this by first retrieving the relevant passages. However, we often "
          "ran into problems with references. Students frequently want information about a particular exercise, "
          "question or page number, yet semantic search treats numbers as almost meaningless. Chapter 6 analyses "
          "this issue quantitatively on a real document."),
    ("h3", "3.2.2 The practice gap"),
    ("p", "Finding the right information does not guarantee that a student will learn it. Flashcard tools are highly "
          "effective for memorisation, but students must make the cards themselves. Document-chat tools are good at "
          "finding information, but the interaction ends once the student has read the answer. By combining the "
          "strengths of both, EchoLearn provides quizzes, automatically spaced flashcards, a daily study plan, and a "
          "tutor which first asks a question, then gives graduated hints and finally shows the answer."),

    ("h2", "3.3 Retrieval-augmented generation"),
    ("p", "Lewis et al. combined a pretrained sequence-to-sequence model with a dense index of Wikipedia. They found "
          "that text generated from retrieved passages was more factually accurate than text from the model alone. "
          "EchoLearn follows the same design, except that the student's documents take the place of Wikipedia."),
    ("p", "Retrieval can be implemented in two main ways. Sparse methods such as BM25 score a passage by how often it "
          "contains the search terms; rarer terms receive more weight, and passage length is taken into account "
          "[[robertson2009]]. Dense retrieval converts both the query and the passages into vectors and compares "
          "them. Karpukhin et al. [[karpukhin2020]] showed that a dense retriever can outperform BM25 in open-domain "
          "question answering. Dense retrieval is good at matching meaning and copes well with rewording, but it is "
          "weaker than BM25 at matching exact text, numbers and uncommon names. Karpukhin et al. also noted that BM25 "
          "still did better on a dataset in which queries and passages shared many words."),
    ("p", "Because their strengths differ, many systems combine sparse and dense retrievers. Reciprocal rank fusion "
          "does this without any training: each ranked list adds 1/(k + rank) to a passage's score, with k originally "
          "set to 60 [[cormack2009]], and passages are then ranked by their total score. We use this technique to "
          "merge EchoLearn's vector and keyword search. Our embedding model is all-MiniLM-L6-v2, a "
          "sentence-transformer [[reimers2019]] derived from the distilled MiniLM model [[wang2020]]. It produces "
          "384-dimensional vectors and runs on a CPU."),

    ("h2", "3.4 Large language models in education"),
    ("p", "Large language models are built on the transformer architecture [[vaswani2017]]. Kasneci et al. "
          "[[kasneci2023]] reviewed their use in education. The benefits include personalised explanations and "
          "feedback and content generation, but there are concerns about over-reliance, bias and inaccuracy. Mollick "
          "and Mollick [[mollick2023]] described several roles for AI in education, such as tutor, coach and tool, "
          "with sample prompts for each. Both advocate using large language models as an aid, with students "
          "remaining responsible for checking their accuracy."),
    ("p", "Central to the use of large language models is the problem of hallucination: generating information that "
          "is neither supported by the input nor true. In education this is particularly concerning, because "
          "students may absorb the false information into their own understanding. To avoid this, EchoLearn generates "
          "every answer from retrieved passages and is able to decline to answer."),
    ("h3", "3.4.1 Open-weight models served through Groq"),
    ("p", "gpt-oss-120b writes the answers, while the smaller gpt-oss-20b model rewrites queries, judges relevance "
          "and suggests follow-up questions. Both are open-weight reasoning models published under the Apache 2.0 "
          "licence [[openai2025]] and served through Groq's low-latency API [[groq]]. We chose them because they can "
          "be used free of charge at student scale and, if the platform grows, could be self-hosted. Gemini acts as "
          "a backup when the main model is unavailable or rate-limited."),
    ("h3", "3.4.2 Prompting for grounded answers"),
    ("p", "The model is instructed to answer only from the supplied passages and to say clearly when it cannot. "
          "Answers should be appropriately detailed, cite their pages and be in the language of the question. We also "
          "learned that clear rules for numbered references are essential. Textbooks print section, equation, "
          "example and page numbers close together, and a numbered item can run across two passages, so without "
          "explicit rules the model struggled to tell where an item began and ended. Appendix B shows the prompt."),

    ("h2", "3.5 Learning science behind the study tools"),
    ("p", "Three key findings from cognitive psychology shaped the study tools. The testing effect shows that people "
          "retain information better when they test themselves than when they simply reread it. Consequently, as "
          "well as summaries, EchoLearn offers quizzes and question-led tutoring. The spacing effect shows that "
          "distributed study is more effective than massed study, a consequence of the forgetting curve first "
          "described by Ebbinghaus [[ebbinghaus1885]]. The SM-2 algorithm [[wozniak1990]] builds on this: it sets an "
          "interval between reviews that grows after each successful recall and resets after a failed one. EchoLearn "
          "uses SM-2 to schedule flashcard reviews."),
    ("p", "Thirdly, Bloom found that students in one-to-one tuition achieved results about two standard deviations "
          "better than students in conventional classrooms. Later studies showed that computer tutors giving "
          "step-by-step feedback can almost equal the effectiveness of human tutors [[vanlehn2011]]. In line with "
          "this, our tutor first asks a question, then assesses the student's reply against the relevant passages, "
          "gives graduated hints and only then shows the answer."),

    ("h2", "3.6 Speech and language support"),
    ("p", "Lectures are transcribed with Whisper [[radford2022]], an encoder-decoder transformer trained on 680,000 "
          "hours of labelled audio. Its faster 8-bit implementation, faster-whisper [[fasterwhisper]], runs on the "
          "CPU. Piper [[piper]], a neural text-to-speech engine that also runs locally, reads answers aloud. Urdu and "
          "Roman Urdu are not used for retrieval: the system first produces an English answer from the documents and "
          "then generates an explanation in the requested language. Retrieval is therefore unaffected, and this extra "
          "step is easy to cache and to control through quotas."),

    ("h2", "3.7 Technical frameworks and tools"),
    ("h3", "3.7.1 FastAPI"),
    ("p", "FastAPI [[fastapi]] is a Python web framework that uses type hints. It validates input and output "
          "automatically and generates an OpenAPI description, which was useful for keeping track of our API of 152 "
          "endpoints. Python was the natural language for development, as the PDF, OCR, voice and embedding "
          "libraries we needed were all available for it."),
    ("h3", "3.7.2 Next.js and React"),
    ("p", "The web application is built with Next.js [[nextjs]] and React. The sign-in pages, the main application "
          "and the administration console share page layouts, while their code is kept separate. Answers are "
          "streamed using server-sent events."),
    ("h3", "3.7.3 PostgreSQL and vector stores"),
    ("p", "User, document, chat, study and log data are stored in PostgreSQL [[postgres]]. Its JSON columns allow "
          "quiz questions, plan limits and citations to be stored flexibly, while all other data uses relational "
          "structures. Embeddings are kept either in a local, disk-based vector database (Chroma [[chroma]]) or in "
          "the cloud (Qdrant [[qdrant]]) when the host has no permanent disk. A small module chooses between the two "
          "based on an environment variable, and both are used through the same interface."),
    ("h3", "3.7.4 LangGraph"),
    ("p", "The question-answering workflow is built as a state graph with LangGraph [[langgraph]]. Its nodes "
          "interpret the question, retrieve passages, grade them and write the answer. Expressing the system as a "
          "graph shows clearly how it works. For streaming, the endpoint calls the same nodes directly, so that "
          "answers can be sent as they are generated."),

    ("h2", "3.8 Structured literature review table"),
    ("p", "{tbl:litreview} lists the key literature with its main findings, limitations and relevance to this "
          "project."),
    ("table", "litreview", "Structured literature review summary",
     ["Source", "Area", "Key Result", "Limitation", "Relevance to EchoLearn"],
     [
         ["Lewis et al. (2020)", "RAG",
          "Generating from retrieved passages gives more factually correct answers to knowledge-intensive questions.",
          "Only tested on Wikipedia, not on student study material.",
          "Basis for answers grounded in the student's documents."],
         ["Karpukhin et al. (2020)", "Dense retrieval",
          "Dense retrieval can outperform BM25 for open-domain question answering.",
          "Requires training data; BM25 still did better where queries and passages share many words.",
          "Supports vector search and motivated adding keyword search."],
         ["Robertson and Zaragoza (2009)", "Sparse retrieval",
          "BM25 scores passages by term frequency, term rarity and passage length.",
          "Matches words, not meaning.",
          "Used for keyword and exact-number search."],
         ["Cormack et al. (2009)", "Rank fusion",
          "Reciprocal rank fusion merges rankings without training and outperformed other approaches.",
          "All input rankings are weighted equally.",
          "Combines vector and keyword search results."],
         ["Ji et al. (2023)", "Hallucination",
          "Analyses how and why generated text can lack grounding.",
          "Existing remedies are only partly effective.",
          "Motivates grounded answers and the ability to decline."],
         ["Kasneci et al. (2023)", "LLMs in education",
          "Examines the advantages and disadvantages of using large language models in education.",
          "Mainly theoretical, with few quantitative findings.",
          "Positions the assistant as support, with students checking the sources."],
         ["Roediger and Karpicke (2006)", "Testing effect",
          "Recalling information retains it in long-term memory better than rereading.",
          "Studies used short texts.",
          "Basis for quizzes and question-led tutoring."],
         ["Cepeda et al. (2006)", "Spacing effect",
          "Distributed study is more effective than massed study.",
          "The best spacing depends on how far ahead the assessment is.",
          "Basis for SM-2 flashcard scheduling."],
         ["VanLehn (2011)", "Tutoring systems",
          "Computer tutors giving step-level feedback almost match human tutoring.",
          "Mainly studied in structured subjects such as physics.",
          "Informs the hint progression in tutor mode."],
         ["Radford et al. (2022)", "Speech recognition",
          "Very large-scale, weakly supervised training gives robust speech recognition.",
          "Accuracy drops with background noise and strong accents.",
          "Turns lectures and videos into searchable text."],
     ], [1.2, 0.95, 1.55, 1.3, 1.3]),
]
