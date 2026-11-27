# Library Book Availability Finder

A small Flask website for exploring **simulated** physical-book holdings at San Marcos, Vista, and Poway. The sample uses real book titles, but branch assignments, formats, and checkout statuses are invented. Each result links to a title search in the official San Diego County Library catalog, where you can look up actual copies and availability.

## Run it in IntelliJ IDEA

1. Extract the ZIP. In IntelliJ IDEA, choose **File → Open**, select the extracted **library-book-finder** folder containing this README, and open it.
2. Install [Python](https://www.python.org/downloads/) if needed. Python 3.12 or 3.13 is a good choice. The code supports Python 3.9 and newer.
3. In IntelliJ, choose **View → Tool Windows → Terminal**. Run the commands for your system from the folder containing `app.py` and `requirements.txt`.

### macOS or Linux

```sh
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

### Windows (PowerShell)

```powershell
py -3 --version
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

4. Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. San Marcos is selected on the first visit. Choose **All branches** and click **Find books** to broaden the results. Press **Ctrl+C** in the IntelliJ terminal to stop Flask.

The Terminal steps work independently of IntelliJ's Python plugin. If your IntelliJ installation supports the plugin and you want the green Run button, enable **Python** under **Settings → Plugins**. Under **File → Project Structure → SDKs**, add the existing Python interpreter at `.venv/bin/python` or `.venv\Scripts\python.exe`. Assign it to the project or module, then use **Run → Edit Configurations → + → Python**. Set **Script path** to `app.py`, **Working directory** to the extracted project folder, and **Python interpreter** to that virtual environment. Save and run the configuration. [JetBrains Python SDK instructions](https://www.jetbrains.com/help/idea/configuring-python-sdk.html)

If port 5000 is busy (macOS AirPlay Receiver often uses it), run the matching command and open [http://127.0.0.1:5001](http://127.0.0.1:5001).

```sh
.venv/bin/python -m flask --app app run --port 5001
```

```powershell
.\.venv\Scripts\python.exe -m flask --app app run --port 5001
```

## Database and files

Flask creates `instance/library.db` and seeds it from `data/sample_books.json` at startup. SQLite comes with Python, so no separate database service or account is needed. The demo database stays on your computer between local runs. To reload edited sample data, stop the server, delete the generated demo file `instance/library.db`, and start it again. Deleting it discards any manual changes made directly to that file.

| File | Purpose |
| --- | --- |
| `app.py` | Starts Flask, reads form inputs, and builds official catalog links |
| `database.py` | Creates and queries the SQLite database |
| `data/sample_books.json` | Sixteen simulated holdings across three branches |
| `templates/index.html` | Search form, demo notice, and results |
| `static/` | Responsive CSS and a JavaScript shortcut to clear the search field |
| `tests/test_app.py` | Automated checks using a separate temporary database |

## Run the tests

In another IntelliJ terminal, or after stopping Flask, run the matching command.

```sh
.venv/bin/python -m unittest discover -s tests -v
```

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## From localhost to a $0 public demo

1. Push the extracted source folder to a GitHub repository. The included `.gitignore` keeps the virtual environment and generated database out of the repository. Keep the JSON seed file in Git.
2. In Render, choose **New → Web Service**, connect the repository, select **Python**, and choose the **Free** instance type. Use the directory containing `app.py` as the service root. Keep the default `onrender.com` address and use these settings.

   | Setting | Value |
   | --- | --- |
   | Build command | `python -m pip install -r requirements.txt` |
   | Start command | `waitress-serve --listen=0.0.0.0:$PORT --call app:create_app` |
   | Health check path | `/` |

3. Deploy and open the assigned HTTPS URL. Check that San Marcos loads, run a filtered search, and follow an official catalog link.

Render's free service can sleep after 15 minutes of inactivity, so the first visit after idle time may take about a minute. Render provides 750 free instance hours per workspace per month and separately limits bandwidth and build minutes. Check the current plan and usage limits before publishing, and stay within the included allowances to keep the demo at $0. The free filesystem is temporary. Each fresh instance rebuilds its SQLite file from Git, which works because visitors only read the demo data. To publish changed demo records, edit the JSON and redeploy. [Render free plan limits](https://render.com/docs/free) · [Render web services](https://render.com/docs/web-services)

A later live-availability version would need an authorized SDCL data source that supplies branch-level holdings and a way to store and refresh those records. Confirm access with SDCL first, then choose storage with retention that fits the refresh schedule. The free hosting plan here covers the reproducible demo. [Official SDCL website](https://www.sdcl.org/)

## Discover books

Open `/discover` or click **Discover books** to browse a curated starter collection of four real classics. Choose interest, mood, reading length, and writing style, then click **Find my next read**. Filters combine; reset preferences if a combination has no matches.

`data/discovery_books.json` stores real titles and authors, original spoiler-free editorial summaries, Project Gutenberg reference links, and editorial filter tags. These are locally curated book descriptions, not a live book-information API. Length groups are approximate and edition-dependent. Add more records with the same fields to expand the collection, then restart Flask. No database deletion is needed for discovery updates.

Discovery suggestions do not establish SDCL ownership or availability. Each suggestion links to the official SDCL title search so the visitor can check actual copies there. The separate holdings search continues to use explicitly simulated branch assignments and checkout statuses.

## Live book information with Google Books

On `/discover`, choose among 13 interests or enter a topic, title, or author, then click **Search Google Books**. Flask requests up to 12 English-language book records from the Google Books API, including titles, authors, and descriptions when provided. Descriptions are shown as escaped plain text, limited to 1,200 characters, with attribution and a Google Books link. Results may include multiple editions. Google Books supplies book metadata, **not SDCL branch availability**; use each result's official SDCL link for that.

Requests time out after six seconds. Successful searches are cached in memory for ten minutes (up to 64 searches). An outage or quota error displays a message; the curated shelf remains available and is never presented as an API result. The API search supports interests and keywords; mood, length, and style filters below apply only to the curated shelf.

The app attempts public searches without a key by default. Google may reject these or enforce shared quota limits. For project-specific access, enable the Books API in your Google Cloud project and supply a key in the server environment before starting Flask:

```sh
export GOOGLE_BOOKS_API_KEY='your-key-here'
.venv/bin/python app.py
```

In IntelliJ, add `GOOGLE_BOOKS_API_KEY` to the Run configuration's environment variables instead. Never commit the key; `.env` files are ignored, and the app automatically loads the project-root `.env` file without overriding existing environment variables. No patron login is needed. Consult Google's current access and quota requirements:
https://developers.google.com/books/docs/v1/using
https://developers.google.com/books/docs/v1/reference/volumes/list

## Save your API key locally

Install requirements, copy `.env.example` to `.env`, and set `GOOGLE_BOOKS_API_KEY=your-key-here` in `.env`. The app loads that file on startup, including when launched from IntelliJ. Existing terminal or Run-configuration environment variables take precedence. Restart Flask after changes. `.env` is ignored by Git; never put a real key in `.env.example`.
