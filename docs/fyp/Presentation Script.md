# EchoLearn — Panel Presentation Script

**Speakers:** Siraj Sadiq · Ibrahim Abdul Sami · Jarrar Hussain
**Supervisor:** Ms Mahreen Tariq
**Length:** about 12–15 minutes, then questions

Every part is written twice: **English** first, then **Roman Urdu**. Speak whichever is comfortable; the panel usually likes English with Urdu where it helps explain. The suggested speaker is shown on each part — swap as you like.

---

## 1. Opening (30 seconds) — Siraj

**English**
> Assalam-o-Alaikum. We are Siraj, Ibrahim and Jarrar, and our project is **EchoLearn: a document-grounded AI study assistant**, supervised by Ms Mahreen Tariq.
> In one line: EchoLearn lets a student upload their own study material and then ask questions, practise and revise from it — and every answer shows the exact page it came from.

**Roman Urdu**
> Assalam-o-Alaikum. Hum Siraj, Ibrahim aur Jarrar hain, aur hamara project hai **EchoLearn — ek AI study assistant jo student ki apni documents se jawab deta hai**. Hamari supervisor Ms Mahreen Tariq hain.
> Ek line mein: student apna study material upload karta hai, phir us se sawal poochta hai, practice karta hai aur revision karta hai — aur har jawab ke saath woh exact page dikhaya jata hai jahan se jawab aaya.

---

## 2. THE CORE PROBLEM (2–3 minutes) — Siraj

*This is the most important part. Say it slowly. Start with the story, then the four problems.*

### 2.1 Start with a situation everyone knows

**English**
> Think of a student the night before an exam. They have a 400-page textbook, lecture slides and some notes. They have one question: "What exactly did the book say about eigenvectors?"
> They have two options today. Option one: scroll through 400 pages looking for it. Option two: ask ChatGPT. But ChatGPT does not answer from **their** book. It answers from the internet. It may use different definitions, different notation — and sometimes it simply **makes things up** with full confidence. The student has no way to check.

**Roman Urdu**
> Ek student ka socheye jis ka kal exam hai. Us ke paas 400 page ki kitaab hai, lecture slides hain, kuch notes hain. Us ka ek simple sawal hai: "Kitaab ne eigenvector ke baare mein exactly kya kaha hai?"
> Aaj us ke paas do hi raaste hain. Pehla: 400 page scroll kare aur dhoonde. Doosra: ChatGPT se pooch le. Lekin ChatGPT **us ki kitaab** se jawab nahi deta, woh internet ki general knowledge se deta hai. Definition alag ho sakti hai, notation alag — aur kabhi kabhi woh poore confidence se **ghalat cheez bana deta hai**. Student check bhi nahi kar sakta ke yeh baat kahan se aayi.

### 2.2 The four problems (put these on one slide)

| # | Problem (English) | Masla (Roman Urdu) |
|---|---|---|
| 1 | **AI answers can't be trusted** — general chatbots answer from the internet, not from the student's material, and can invent facts ("hallucination"). | **AI ke jawab pe bharosa nahi** — chatbot internet se jawab deta hai, student ke material se nahi, aur kabhi kabhi ghalat baat khud bana leta hai. |
| 2 | **Finding things takes too long** — long PDFs, scanned pages, recorded lectures. Searching for one exact page or "Example 4.7" wastes hours. | **Cheez dhoondna mushkil hai** — lambi PDFs, scanned pages, recorded lectures. Ek exact page ya "Example 4.7" dhoondne mein ghante lag jate hain. |
| 3 | **Reading is not learning** — research shows testing yourself and revising over several days works far better than re-reading, but students rarely make quizzes or flashcards because it takes time. | **Parhna aur seekhna alag hai** — research kehti hai ke khud ko test karna aur din ba din revision karna, baar baar parhne se kahin behtar hai. Lekin quiz aur flashcards banane mein waqt lagta hai, is liye students nahi banate. |
| 4 | **Language and cost barriers** — many of our students understand a difficult concept better in Urdu, and one-to-one tutors or paid AI tools are expensive. | **Zubaan aur paise ki rukawat** — hamare bohat se students mushkil concept Urdu mein behtar samajhte hain, aur tutor ya paid AI tools mehnge hain. |

### 2.3 One-line summary of the problem

**English**
> So the core problem is: **students have their own material, but no trustworthy, fast and affordable way to ask questions about it, practise from it, and understand it in their own language.**

**Roman Urdu**
> To asal masla yeh hai: **student ke paas apna material hai, lekin us se sawal poochne, practice karne aur apni zubaan mein samajhne ka koi bharosemand, tez aur sasta tareeqa nahi hai.**

---

## 3. Why we built it (1 minute) — Ibrahim

**English**
> We built it because we faced this ourselves. As students we used ChatGPT for studying and often got answers that did not match our course book, or that we could not verify before an exam. We wanted a tool that answers **only from our own material**, **shows the page as proof**, and **honestly says "this is not in your document"** instead of guessing.
> We also wanted it to go beyond answering — to help us actually learn, with quizzes, flashcards and a study plan — and to be free, so any student can use it. This connects with **UN Sustainable Development Goal 4: Quality Education**.

**Roman Urdu**
> Humne yeh is liye banaya kyunke yeh masla hum ne khud face kiya. Parhai ke liye ChatGPT use karte the aur aksar jawab hamari course book se match nahi karta tha, ya exam se pehle hum verify nahi kar sakte the. Hum aisa tool chahte the jo **sirf hamare material se** jawab de, **page dikha kar saboot de**, aur agar jawab document mein nahi hai to **imaandari se bata de** ke "yeh aap ke document mein nahi hai", andaza na lagaye.
> Hum yeh bhi chahte the ke yeh sirf jawab na de, balke seekhne mein madad kare — quiz, flashcards aur study plan ke zariye — aur free ho taake har student use kar sake. Yeh **UN SDG 4: Quality Education** se juda hua hai.

---

## 4. What EchoLearn is and how it works (2 minutes) — Ibrahim

### 4.1 The solution in simple words

**English**
> EchoLearn is a web application, with a mobile app as well. The student uploads files — PDF, Word, PowerPoint, images, even audio or video lectures. EchoLearn reads them, and then the student can:
> - **ask questions** in text or by voice, and get an answer with the page number;
> - **read the document inside the app** and select any word, sentence or formula to have it explained simply;
> - **generate quizzes, flashcards, a study plan, revision sheets and practice papers** from the same material;
> - use **Tutor Mode**, which gives hints step by step instead of the full answer;
> - get any answer **explained again in Urdu or Roman Urdu**, and **listen** to answers.

**Roman Urdu**
> EchoLearn ek web application hai, aur saath mein mobile app bhi hai. Student apni files upload karta hai — PDF, Word, PowerPoint, images, yahan tak ke audio ya video lecture bhi. EchoLearn unhein parhta hai, phir student:
> - text ya awaaz se **sawal pooch** sakta hai aur jawab page number ke saath milta hai;
> - **app ke andar document parh** sakta hai aur kisi bhi lafz, sentence ya formula ko select kar ke asaan explanation le sakta hai;
> - usi material se **quiz, flashcards, study plan, revision sheets aur practice papers** bana sakta hai;
> - **Tutor Mode** use kar sakta hai jo seedha jawab dene ki bajaye step by step hints deta hai;
> - koi bhi jawab **Urdu ya Roman Urdu mein dobara samajh** sakta hai, aur jawab **sun** bhi sakta hai.

### 4.2 How it works — the simple flow (one slide with arrows)

**Upload → Extract text → Split into chunks → Index → Question → Find the right pages → AI writes the answer only from those pages → Answer + page citations**

**English**
> The technique is called **RAG — Retrieval-Augmented Generation**. In simple words: **before the AI answers, we first find the relevant pages from the student's own document and give only those pages to the AI.** The AI is instructed to answer only from them, cite the page, and say "not found" if the answer isn't there. That is how we control hallucination.

**Roman Urdu**
> Is technique ko **RAG — Retrieval-Augmented Generation** kehte hain. Asaan alfaaz mein: **AI ke jawab dene se pehle, hum student ke apne document se mutalliqa pages dhoondte hain aur sirf woh pages AI ko dete hain.** AI ko hidayat hai ke sirf unhi se jawab de, page ka hawala de, aur agar jawab wahan nahi hai to "nahi mila" keh de. Is tarah hum ghalat jawab (hallucination) ko control karte hain.

---

## 5. Live demo (3–4 minutes) — Jarrar

*Keep it short and rehearsed. Have the MML book already uploaded and processed before the presentation, in case the internet is slow.*

| Step | What to show | What to say (English / Roman Urdu) |
|---|---|---|
| 1 | Upload a PDF, show "Processing → Ready" | "We upload the textbook; EchoLearn extracts and indexes it." / "Hum kitaab upload karte hain, EchoLearn usay parh kar index kar leta hai." |
| 2 | Ask "What is an eigenvalue and eigenvector? Explain simply." | "See — the answer cites pages 111 and 112. Click a source and it opens that page." / "Dekhein — jawab ke saath page 111 aur 112 ka hawala hai. Source pe click karein to wohi page khul jata hai." |
| 3 | Ask "What does the book say about ChatGPT?" | "The book doesn't mention ChatGPT, so EchoLearn says so instead of inventing an answer." / "Kitaab mein ChatGPT ka zikr nahi, to EchoLearn saaf bata deta hai — khud se jawab nahi banata." |
| 4 | Reader: select a formula → "Explain" | "A student can select anything while reading and get a simple explanation." / "Parhte hue kuch bhi select karein aur asaan explanation mil jati hai." |
| 5 | Generate a quiz / open flashcards review | "From the same chapter we get a quiz and spaced-repetition flashcards." / "Usi chapter se quiz aur flashcards ban jate hain jo sahi waqt pe revision karwate hain." |
| 6 | "Explain in Roman Urdu" + Listen | "And the same answer in Roman Urdu, with voice." / "Aur wohi jawab Roman Urdu mein, awaaz ke saath." |

---

## 6. Our main technical contribution (1.5 minutes) — Jarrar

**English**
> While testing, we found a real problem. Normal AI search works by **meaning**. That is great for "explain gradient descent", but it fails when a student asks for **exact words** or a **numbered item** like "Example 4.7", because a number carries almost no meaning to an AI model.
> On the 417-page book *Mathematics for Machine Learning*, meaning-only search found the exact passage for **only 23 out of 60** such questions.
> So we built **hybrid retrieval**: we combine meaning-based search with **keyword search (BM25)** and a **reference lookup** for numbers, and merge the results using **Reciprocal Rank Fusion**. We also follow a passage when it continues onto the next page.
> Result: **60 out of 60** — and it costs only about **one millisecond** extra per question.

**Roman Urdu**
> Testing ke dauraan humein ek asli masla mila. Aam AI search **matlab (meaning)** se kaam karti hai. "Gradient descent samjhao" jaise sawal ke liye yeh behtareen hai, lekin jab student **exact alfaaz** ya **numbered cheez** jaise "Example 4.7" poochta hai to yeh fail ho jati hai, kyunke AI model ke liye number ka koi khaas matlab nahi hota.
> 417 page ki kitaab *Mathematics for Machine Learning* par sirf meaning wali search ne aise 60 sawalon mein se **sirf 23** ka sahi passage dhoonda.
> Is liye humne **hybrid retrieval** banaya: meaning wali search ke saath **keyword search (BM25)** aur numbers ke liye **reference lookup** milaya, aur results ko **Reciprocal Rank Fusion** se combine kiya. Agar passage agle page pe chal raha ho to woh bhi saath laate hain.
> Natija: **60 mein se 60** — aur har sawal pe sirf taqreeban **ek millisecond** ka izafa.

---

## 7. Results (1 minute) — Siraj

Put these on one slide:

| Measure | Result |
|---|---|
| Exact passages found (meaning-only → hybrid) | **23/60 → 60/60** |
| Concept questions: correct page retrieved | **20/20** |
| Answers given with a correct page cited | **19/19** answers given (all of them) |
| Unanswerable questions correctly declined | **7/7** that reached the model — it never invented an answer |
| 417-page book: upload to ready | **about 2 minutes** (128 s) |
| Median answer time | **about 3.7 seconds** |
| Automated tests (security, quotas, flashcards, retrieval, API…) | **76/76 pass** |

**English**
> Most importantly: **every answer the system gave cited a correct page, and it never made up an answer** for a question that was not in the book.

**Roman Urdu**
> Sab se aham baat: **system ne jo bhi jawab diya us mein sahi page ka hawala tha, aur jo sawal kitaab mein tha hi nahi us ka jawab usne kabhi khud se nahi banaya.**

---

## 8. Limitations and future work (1 minute) — Ibrahim

*Panels respect honesty. Say this before they ask.*

**English**
> - We run on **free-tier AI services**, which have daily limits. When the limit is reached, the app shows an error and asks the user to retry — it never shows a wrong answer. A paid plan removes this.
> - Labels like "Example 4.5" are still hard to find in some PDFs because of how the text is extracted; we've identified the fix as future work.
> - We have not yet done a **formal study with real students**; the questionnaire is ready in the appendix.
> - Future: better Urdu-script document support, an offline mode, and a teacher dashboard.

**Roman Urdu**
> - Hum **free-tier AI services** pe chal rahe hain jin ki rozana limit hoti hai. Limit khatam ho to app error dikha kar dobara try karne ka kehti hai — ghalat jawab kabhi nahi dikhati. Paid plan se yeh masla khatam ho jata hai.
> - "Example 4.5" jaise labels kuch PDFs mein abhi bhi mushkil se milte hain, text extraction ki wajah se; is ka hal humne future work mein likha hai.
> - Abhi tak asli students ke saath **formal study** nahi hui; us ka questionnaire appendix mein tayyar hai.
> - Aage: Urdu script documents ki behtar support, offline mode, aur teacher dashboard.

---

## 9. Closing (30 seconds) — Siraj

**English**
> To summarise: students already have their material. EchoLearn turns it into a study partner that **answers with proof, admits when it doesn't know, and helps them actually learn** — in English or Urdu, for free. Thank you. We're happy to take your questions.

**Roman Urdu**
> Khulasa yeh hai: student ke paas material pehle se hai. EchoLearn usay ek aisa study partner bana deta hai jo **saboot ke saath jawab deta hai, na pata ho to maan leta hai, aur waqai seekhne mein madad karta hai** — English ya Urdu mein, free. Shukriya. Ab hum aap ke sawalon ke jawab dene ke liye haazir hain.

---

## 10. Likely panel questions — short answers

**Q1. What is your project in one line?** / *Aap ka project ek line mein kya hai?*
- EN: An AI study assistant that answers only from the student's own documents, cites the page, and turns the material into quizzes, flashcards and study plans.
- RU: Ek AI study assistant jo sirf student ki apni documents se jawab deta hai, page ka hawala deta hai, aur usi material se quiz, flashcards aur study plan banata hai.

**Q2. Why not just use ChatGPT?** / *ChatGPT kyun nahi?*
- EN: ChatGPT answers from general internet knowledge, can invent facts, and doesn't show where an answer comes from in your book. EchoLearn answers only from your files, shows the page, and says "not found" when the answer isn't there. It also builds quizzes, flashcards and plans from your material.
- RU: ChatGPT general internet knowledge se jawab deta hai, ghalat baat bana sakta hai, aur yeh nahi batata ke aap ki kitaab mein yeh kahan likha hai. EchoLearn sirf aap ki files se jawab deta hai, page dikhata hai, aur jawab na ho to "nahi mila" kehta hai. Saath mein quiz, flashcards aur plan bhi banata hai.

**Q3. How is it different from NotebookLM or ChatPDF?** / *NotebookLM ya ChatPDF se kya farq hai?*
- EN: Those focus on chatting with documents. We add hybrid retrieval for exact references and numbered items, a full study loop (quiz, SM-2 flashcards, study plan, tutor, practice papers), Urdu/Roman Urdu explanations, voice, and it's free and open-source for our students.
- RU: Woh zyada tar sirf documents se chat karte hain. Hum ne exact references aur numbered items ke liye hybrid retrieval, poora study loop (quiz, SM-2 flashcards, study plan, tutor, practice papers), Urdu/Roman Urdu explanation aur voice add kiya hai, aur yeh hamare students ke liye free hai.

**Q4. What is RAG?** / *RAG kya hai?*
- EN: Retrieval-Augmented Generation: first retrieve the relevant passages from the documents, then give them to the language model so it answers from them, not from memory.
- RU: Pehle documents se mutalliqa hissay dhoondo, phir woh AI ko do taake woh unhi se jawab de, apni yaadasht se nahi.

**Q5. How do you stop hallucination?** / *Ghalat jawab kaise rokte hain?*
- EN: Three ways: the model only sees retrieved passages from the user's documents; the system prompt tells it to use only those, cite pages, and say when the answer isn't there; and every answer shows its sources so the student can verify. In testing it declined every unanswerable question that reached it.
- RU: Teen tareeqe: AI ko sirf user ki documents ke hissay milte hain; prompt mein hidayat hai ke sirf unhi se jawab de, page bataye aur na ho to keh de; aur har jawab ke saath source hota hai taake student check kar sake. Testing mein jo sawal kitaab mein nahi the, un sab ka usne jawab dene se inkaar kiya.

**Q6. What is hybrid retrieval and why did you need it?** / *Hybrid retrieval kya hai?*
- EN: Meaning-based (vector) search plus keyword search (BM25) plus a number lookup, merged with Reciprocal Rank Fusion. Meaning-only search found 23/60 exact passages; hybrid found 60/60.
- RU: Meaning wali search, keyword search (BM25) aur number lookup ko mila kar Reciprocal Rank Fusion se combine kiya. Sirf meaning wali search ne 60 mein se 23 dhoonde, hybrid ne 60 ke 60.

**Q7. Which technologies did you use?** / *Kaun si technologies use kin?*
- EN: Next.js and React for the web, Flutter for mobile, FastAPI (Python) backend, PostgreSQL database, a vector store with the MiniLM sentence-transformer for embeddings, LangGraph for the answer pipeline, OCR for scanned pages, Whisper for audio/video, Piper for voice. Answers come from open-weight models on Groq, with Gemini as a fallback.
- RU: Web ke liye Next.js aur React, mobile ke liye Flutter, backend FastAPI (Python), database PostgreSQL, embeddings ke liye MiniLM model aur vector store, answer pipeline ke liye LangGraph, scanned pages ke liye OCR, audio/video ke liye Whisper, awaaz ke liye Piper. Jawab Groq pe open-weight models se aate hain, aur backup Gemini hai.

**Q8. Why Groq and open-weight models?** / *Groq kyun?*
- EN: Free at student scale, very fast responses, and open-weight models can be self-hosted later, so we're not locked into one company. Gemini is the automatic fallback if Groq fails.
- RU: Student level pe free hai, bohat tez jawab deta hai, aur open-weight models baad mein khud bhi host kiye ja sakte hain, kisi ek company pe dependent nahi. Groq fail ho to Gemini khud se chal jata hai.

**Q9. What happens when the free AI limit runs out?** / *Free limit khatam ho jaye to?*
- EN: The app shows an error with a retry message — it never shows a wrong answer. Users also have daily quotas so one person can't use up everything. For real deployment, a paid API plan removes the limit.
- RU: App error dikha kar dobara try karne ka kehti hai — ghalat jawab nahi dikhati. Har user ka daily quota bhi hai taake koi ek banda sab khatam na kare. Asli deployment mein paid plan se yeh limit khatam ho jati hai.

**Q10. Is the student's data safe?** / *Student ka data mehfooz hai?*
- EN: Passwords are stored only as bcrypt hashes, sessions use short-lived JWT tokens, every document and chat belongs to one user and is checked on every request, and there is rate limiting. A user can only search their own documents.
- RU: Passwords sirf bcrypt hash ki shakal mein save hote hain, login ke liye short-lived JWT tokens hain, har document aur chat ek hi user ka hota hai aur har request pe check hota hai, aur rate limiting bhi hai. User sirf apni documents mein search kar sakta hai.

**Q11. How does the flashcard revision work?** / *Flashcards kaise kaam karte hain?*
- EN: We use the SM-2 spaced-repetition algorithm: cards you find easy come back after longer gaps, hard ones come back sooner. This is based on research showing spaced revision beats cramming.
- RU: SM-2 algorithm use karte hain: jo card asaan lage woh der se wapas aata hai, mushkil wala jaldi. Research batati hai ke waqfay se revision karna ek raat mein ratta lagane se behtar hai.

**Q12. Which file types are supported?** / *Kaun si files support hain?*
- EN: PDF (including scanned, using OCR), Word, PowerPoint, text, spreadsheets, images, and audio/video lectures (transcribed with Whisper, cited by timestamp).
- RU: PDF (scanned bhi, OCR se), Word, PowerPoint, text, spreadsheets, images, aur audio/video lectures (Whisper se likhe jate hain aur timestamp ke saath hawala milta hai).

**Q13. How did you test it?** / *Testing kaise ki?*
- EN: 76 automated tests covering security, quotas, spaced repetition, chunking, retrieval, the reader and the API — all pass. Plus an evaluation on the 417-page MML textbook for retrieval accuracy, answer citations and refusals.
- RU: 76 automated tests jo security, quotas, flashcards, chunking, retrieval, reader aur API check karte hain — sab pass. Saath mein 417 page ki MML kitaab par retrieval, page citation aur inkaar wale sawalon ki evaluation ki.

**Q14. What are the limitations?** / *Kamzoriyan kya hain?*
- EN: Free-tier AI limits; some numbered labels are still hard to retrieve; no formal user study yet; Urdu-script PDFs need better support.
- RU: Free-tier AI ki limit; kuch numbered labels abhi bhi mushkil se milte hain; asli students ke saath formal study abhi nahi hui; Urdu script PDFs ki support aur behtar karni hai.

**Q15. Which SDG does it support?** / *Kaun sa SDG?*
- EN: Mainly SDG 4 (Quality Education), also SDG 10 (Reduced Inequalities) through free access and Urdu support, and SDG 9 (Innovation) as a reproducible applied-AI system.
- RU: Zyada tar SDG 4 (Quality Education), saath mein SDG 10 (barabri) free access aur Urdu support ki wajah se, aur SDG 9 (innovation).

**Q16. Can it scale to many users?** / *Zyada users pe chal sakta hai?*
- EN: Yes. The backend is stateless with a database and vector store, document processing runs in the background, and the AI provider can be switched to a paid or self-hosted model. Per-user quotas protect the system.
- RU: Ji. Backend stateless hai, database aur vector store alag hain, document processing background mein hoti hai, aur AI provider ko paid ya apne server wale model pe badla ja sakta hai. Per-user quota system ko mehfooz rakhta hai.

**Q17. Who did what?** / *Kis ne kya kaam kiya?*
- *Fill in your real split before the presentation, for example:*
  - Siraj: ______________________
  - Ibrahim: ______________________
  - Jarrar: ______________________

---

## Tips for the day

- **Lead with the problem**, not the technology. If the panel remembers one thing, it should be: *"answers from your own book, with the page as proof, and it admits when it doesn't know."*
- Have the MML book **already processed** and a chat ready, in case the internet or the free AI limit fails during the demo. Keep the report screenshots as a backup.
- If you don't know an answer, say: *"That's a good point; we haven't tested that yet, and it would be part of future work."* / *"Acha sawal hai; yeh humne abhi test nahi kiya, yeh future work ka hissa hoga."*
- Every member should be able to answer Q1, Q2, Q4, Q5 and Q6.
