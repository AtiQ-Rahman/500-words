# Vocab 500

500 exam words. Each word: বাংলা and English meaning, a বাংলা memory trick, an example with its বাংলা, synonyms and opposites,
and its close words (abate / allay / alleviate / mitigate …) side by side with examples.

- **Today:** the day's study in one go: the words due for review, then the next new words in order
  (5 a day, change it in Settings). Days 1-6 of each week bring new words; once a week's words have all been started,
  the next day is Day 7: it revises that week's words and brings no new ones. After each card you say how it went: *আবার* (again, later today),
  *কঠিন* (tomorrow), *পেরেছি* (a few days), *সহজ* (a week or more). Words you know come back less and less
  often (1, 3, 7, 16, 35 days). The map shows all 500 words, one square each, one row per block.
- **Learn:** pick a week and a day (Day 7 = the whole week), or any numbers (1-10). Days follow the words-a-day
  setting: with 10 a day, Day 1 is #1-10 and Day 7 revises #1-60.
- **Quiz:** a week, a day or any numbers (1-50 …), how many questions, only the words still being learnt, close-word
  questions, word-family questions (*abate* is which part of speech? what is its noun? → *abatement*). Wrong answers come back in today's review.
- **Sentences** (its own page in the menu): make your own sentence with each word. It checks that the word (or a form
  of it) is there and checks grammar and spelling (British English) with LanguageTool's free public API (online; about 20 checks a minute).
  With a free API key (Settings → AI check: Google Gemini, Groq or OpenRouter; see [getting a key](#ai-check-getting-a-key))
  an AI also judges the meaning, grammar and how natural it sounds, in Bangla and rewrites your sentence (corrected, or more polished). The examples shown are always the book's own. The key
  stays in the browser (not in the progress file). Without a key: compare with the book's example, or ask Google /
  Chrome's built-in AI. Then mark it right or wrong.
  **Local AI (Ollama)** checks with a model on your own computer; see [Local AI](#local-ai-ollama).
  While an AI checks, the app shows a word to revise: its meaning and memory trick.
- **Paragraph** (from the Sentences page): pick a week and a day, tick some of its words (3 to 8 is good), add a
  topic if you like, and write one paragraph that uses them all. Each word turns green as soon as it is in. The check
  says which words are missing and finds grammar points; an AI (any of the four, or several) gives a score out of 10,
  says for each word whether it is used rightly, and corrects the paragraph. Saved paragraphs sync like sentences.
- **Close words:** the close-word groups. **Word list:** all 500, search by word, number or Bangla meaning.
- **Google** on a card searches "*word* Bangla meaning with mnemonic" in a small window beside the app.

Progress stays in the browser (localStorage). *Settings → File-এ save করো / File থেকে আনো* moves it to another device.
Keys: Space shows the meaning, 1-4 rate or pick an answer, Enter goes on, Esc stops.

## AI check: getting a key

All four are free. Gemini and Groq ask for no card, and OpenRouter's free models need no payment. Paste the key in **Settings → AI check** (or on the screen before the
sentence test), tap **Save & load models**, then **Test it**. Keys stay in this browser only. Set up two or more:
the chosen one checks every sentence; when it is busy or out of its daily limit, tap another AI's button
(*Ask Groq*, *Ask OpenRouter* …) under the sentence. The app never switches by itself.

| AI | Free limit | Get the key |
|---|---|---|
| **Google Gemini** | a few hundred checks a day (flash-lite) | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) |
| **Groq** | depends on the model (often 1,000 a day); the app shows what is left | [console.groq.com/keys](https://console.groq.com/keys) |
| **OpenRouter** | 50 a day for all free models together (1,000 after a one-time $10 top-up) | [openrouter.ai/keys](https://openrouter.ai/keys) |
| **Local AI (Ollama)** | none; slower, English answers | see [below](#local-ai-ollama) |

- **Gemini:** open the link, sign in with Google, **Create API key** → copy it.
- **Groq:** open the link, sign up (Google, GitHub or email), **Create API Key** → give it a name → copy it
  (it is shown only once).
- **OpenRouter:** open [openrouter.ai](https://openrouter.ai), **Sign in** (Google, GitHub or email), then
  [Keys](https://openrouter.ai/keys) → **Create Key** → copy it (shown only once). The app lists only the free
  models (`:free`) and picks Gemma 4 31B. If a check says your privacy settings block free models, allow them at
  [openrouter.ai/settings/privacy](https://openrouter.ai/settings/privacy).

![Settings → AI check](docs/img/settings-ai.png)

![Choosing the AI before the sentence test](docs/img/pick-ai.png)

### Local AI (Ollama)

Checks sentences with a model on your own computer: no key, no limits, works offline, but slower (on a laptop CPU
about 20 seconds a sentence) and less sharp than the online ones. It answers in English. Set it up once:

1. Install Ollama and a model (it starts as a service):
   ```
   curl -fsSL https://ollama.com/install.sh | sh
   ollama pull qwen3:4b          # about 2.5 GB; gemma3:4b is another good choice
   ```
2. Let the online app talk to it:
   ```
   sudo mkdir -p /etc/systemd/system/ollama.service.d
   printf '[Service]\nEnvironment="OLLAMA_ORIGINS=https://atiq-rahman.github.io"\n' | sudo tee /etc/systemd/system/ollama.service.d/origins.conf
   sudo systemctl daemon-reload && sudo systemctl restart ollama
   ```
3. Let the browser reach this computer. Brave and Chrome block a website from calling `localhost` until you allow it
   (the permission is called **Apps on device**). Open this address in a normal browser tab:
   ```
   brave://settings/content/siteDetails?site=https%3A%2F%2Fatiq-rahman.github.io
   ```
   (in Chrome: `chrome://settings/content/siteDetails?site=https%3A%2F%2Fatiq-rahman.github.io`),
   find **Apps on device** (older versions: *Local network access*) and set it to **Allow**. Then close and reopen the app.
4. In the app: Settings → AI check → Local AI (Ollama) → Connect & load models → Test it.


## Run

No server and no packages: open `index.html` in a browser (everything works except Google sign-in, which needs
the online app at https://atiq-rahman.github.io/500-words/ or `localhost`). Desktop icon (Linux), which opens the
online app in its own window (offline too after the first visit; `launcher/open.sh --file` opens the local files):

```bash
./launcher/install-desktop.sh
```

**Phone:** put the folder on any static host (GitHub Pages, Netlify …) and open it on the phone, then
*Add to Home screen*: it installs as an app and works offline (`sw.js`; raise `V` in it after changing files).

**In the Shobdo extension:** `./tools/export_to_shobdo.sh` copies the app into `../shobdo/vocab/` (Library →
Vocab 500 tab). Run it again after any change here.

## Adding words

The numbered word list is `tools/words_book.txt`. Full entries (meaning, trick,
example, close words, fill-in sentence) for all 500: #1-10 in `tools/words_detail.js`, the rest in
`tools/detail/p*.js`. After editing:

```bash
node tools/check.js         # every entry has its fields, examples contain the word, groups are consistent
python3 tools/build.py      # → data/words.js (also merges identical close-word groups and links every word to its groups)
```

After changing the app, `python3 tools/smoke.py` opens it in a headless browser (Brave/Chrome) and checks every
page and the main flows (about 20 seconds; `--local` adds a real Local AI check, `--shots` saves screenshots).

Pronunciations are saved in `audio/` (a recorded voice where the free Dictionary API has one, else Google
Translate's English voice) so they play offline: `./tools/fetch_audio.sh` fetches any that are missing.
