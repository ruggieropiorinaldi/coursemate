# Guida rapida a CourseMate (in italiano)

Questa guida è solo per te: spiega come avviare il progetto su Windows, come caricarlo
su GitHub e come è fatto il codice. Il README in inglese è quello che vede il prof.

---

## 1. Avviare il progetto su Windows

Ti servono **Docker Desktop** (aperto e con la balena verde) e **Git**.

1. Estrai lo zip, per esempio in `C:\Users\<tuo-nome>\coursemate`.
2. Apri **PowerShell** dentro quella cartella (in Esplora file: tasto destro dentro la
   cartella → "Apri nel terminale").
3. Crea il file di configurazione:
   ```powershell
   copy .env.example .env
   ```
4. Avvia tutto:
   ```powershell
   docker compose up -d --build
   ```
   La prima volta ci mette parecchio (scarica le immagini e costruisce backend e frontend).
5. Il container `ollama-init` scarica i due modelli (circa 2,3 GB). Per vedere a che punto è:
   ```powershell
   docker compose logs -f ollama-init
   ```
   Quando finisce, esci con `Ctrl+C`.
6. Apri il browser su **http://localhost:8080**.
   - Docente: `teacher@coursemate.local` / `teacher123`
   - Studente: crea un account dalla pagina di login.

### Prova veloce
1. Entra come docente → crea un corso → **Manage** → **Upload PDF** (ad esempio le slide
   *Introduction to Docker* del corso). Lo stato passa da `UPLOADED` a `INDEXING` a `READY`.
2. Esci, crea un account studente, apri il corso → **Ask questions** → chiedi
   "What is a Docker image?". La risposta mostra file e pagina.
3. Chiedi qualcosa che non c'entra ("Chi ha vinto lo scudetto?"): il sistema deve dire
   che non è nel materiale.

### Usare la scheda grafica (consigliato)
Se la tua GPU è **NVIDIA**, aggiorna i driver e avvia così:
```powershell
docker compose down
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build
```
Le risposte diventano molto più veloci. Se la GPU è AMD o Intel, usa il comando normale
(il modello gira sulla CPU, più lento ma funziona).

### Comandi utili
| Cosa | Comando |
|---|---|
| Fermare tutto | `docker compose down` |
| Riavviare | `docker compose up -d` |
| Vedere i log del backend | `docker compose logs -f backend` |
| Cancellare anche i dati (DB, documenti, modelli) | `docker compose down -v` |
| Documentazione API | http://localhost:8000/docs |

### Problemi frequenti
- **"The language model is not reachable"**: i modelli non sono ancora scaricati.
  Controlla `docker compose logs ollama-init`.
- **Risposte molto lente**: usa la GPU (vedi sopra) o un modello più piccolo
  (`OLLAMA_LLM_MODEL=llama3.2:1b` nel `.env`, poi
  `docker compose exec ollama ollama pull llama3.2:1b` e `docker compose up -d`).
- **Il sistema rifiuta domande che sono nel materiale**: abbassa
  `RELEVANCE_THRESHOLD` nel `.env` (ad esempio 0.35) e fai `docker compose up -d`.
- **Il PDF va in FAILED**: probabilmente è un PDF scansionato (solo immagini, senza testo).

---

## 2. Caricare il progetto su GitHub

1. Su github.com crea un repository nuovo, vuoto, chiamato `coursemate`
   (senza README, senza .gitignore).
2. In PowerShell, nella cartella del progetto:
   ```powershell
   git init
   git add .
   git commit -m "CourseMate: backend, frontend, Docker setup and tests"
   git branch -M main
   git remote add origin https://github.com/<tuo-utente>/coursemate.git
   git push -u origin main
   ```
3. Su GitHub, nella scheda **Actions**, vedrai i test che girano da soli (pallino verde).

Il file `.env` **non** viene caricato (è nel `.gitignore`): giusto così, perché può
contenere password e chiavi API.

---

## 3. Come è fatto il codice (per l'esame)

Il backend segue esattamente il documento di design: quattro livelli, ports and adapters.

| Livello | Cartella | Cosa contiene |
|---|---|---|
| API | `backend/app/api/` | gli endpoint REST, i controlli dei ruoli, la creazione degli oggetti |
| Applicativo | `backend/app/application/` | i casi d'uso: rispondere a una domanda, indicizzare un PDF |
| Dominio | `backend/app/domain/` | le entità e le interfacce (port). Non importa nessuna libreria esterna |
| Infrastruttura | `backend/app/infrastructure/` | gli adapter: Ollama, OpenAI, Chroma, PostgreSQL, PyMuPDF |

### Dove sono i pattern

**Strategy** — `domain/ports.py` (`LLMProvider`, `EmbeddingProvider`, `ChunkingStrategy`)
e `infrastructure/chunking/strategies.py` (`RecursiveChunking`, `FixedSizeChunking`, `PageChunking`).
Il servizio usa "una strategia" senza sapere quale: si sceglie nel `.env`.

**Adapter** — `infrastructure/llm/ollama.py`, `infrastructure/llm/openai.py`,
`infrastructure/vectorstore/chroma.py`. Ogni adapter traduce l'API di un fornitore
(Ollama vuole `/api/chat`, OpenAI vuole `/chat/completions`…) nell'interfaccia unica del
dominio (`generate()`, `embed()`, `search()`).

**Factory Method** — `infrastructure/factory.py`, classe `ProviderFactory`. È l'unico punto
che legge `LLM_PROVIDER`, `CHUNKING_STRATEGY` ecc. e crea l'oggetto giusto.

**Template Method** — `application/ingestion_pipeline.py`. `IngestionPipeline.run()` fissa
l'ordine dei passi (load → split → embed → store) e gestisce gli errori; i singoli passi
sono metodi che la sottoclasse `PdfIngestionPipeline` implementa.

**Facade** — `application/rag_service.py`, metodo `RAGService.ask()`. Il router chiama solo
questo metodo; dietro ci sono embedding della domanda, ricerca, soglia di rilevanza,
prompt, LLM, citazioni e salvataggio dell'interazione.

**Dependency Injection** — `api/container.py` crea tutti gli oggetti e li passa nei
costruttori; `api/deps.py` li consegna ai router con `Depends`. Nei test
(`tests/conftest.py`) lo stesso `Container` riceve adapter finti.

**Observer** — `domain/events.py` (`DocumentStatusPublisher`, `DocumentStatusObserver`) e
`infrastructure/observers.py`. La pipeline pubblica "INDEXING", "READY", "FAILED"; gli
observer salvano lo stato nel database (che il frontend legge) e scrivono nel log.

**Repository** — `infrastructure/db/repositories.py`. Nascondono SQLAlchemy dietro metodi
semplici come `get()`, `add()`, `list_by_course()`.

**Ports and Adapters / Layers** — si vede dagli import: `domain/` non importa nulla dagli
altri livelli; `application/` importa solo da `domain/` (e dai propri file), mai da
`infrastructure/` o da `api/`.

### Il percorso di una domanda
1. Il frontend chiama `POST /api/courses/1/ask` (`api/routers/chat.py`).
2. Il router chiama `RAGService.ask()` (Facade).
3. `ask()` trasforma la domanda in un vettore con `EmbeddingProvider` (Strategy, adapter
   Ollama), cerca i chunk del corso con `VectorStore` (adapter Chroma).
4. Se il chunk migliore ha punteggio sotto `RELEVANCE_THRESHOLD`, risponde "not in the
   material" senza chiamare l'LLM.
5. Altrimenti costruisce il prompt (`application/prompts.py`) e chiama
   `LLMProvider.generate()`.
6. Salva domanda, risposta e tempo (`InteractionRepository`) e restituisce risposta e citazioni.

### I test
`backend/tests/`: 18 test. Usano adapter finti (`tests/fakes.py`), quindi girano senza
Ollama, Chroma o PostgreSQL. Per lanciarli sul tuo PC (serve Python 3.12):
```powershell
cd backend
pip install -r requirements-dev.txt
pytest -q
```
