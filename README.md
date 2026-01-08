# 📚 Westminster Harvard Citation Generator

A powerful tool for generating academic citations in Westminster Harvard format from PDF documents. Available as both a **Telegram Bot** and a **Web Application**.

## ✨ Features

- **Automatic PDF Analysis**: Extracts metadata (author, title, year, publisher, DOI, ISBN)
- **Smart Detection**: Identifies document type (book, journal, report, webpage, etc.)
- **Multiple Citation Formats**:
  - Standard in-text: `(Author, Year)`
  - Author in sentence: `Author (Year)`
  - Direct quotes: `(Author, Year, pX)`
  - Full bibliography reference
- **Westminster Harvard Compliant**: Follows official Westminster Harvard referencing style
- **User-Friendly**: Clean web interface or convenient Telegram bot

## 🚀 Quick Start

### Option 1: Web Interface

```bash
# Install dependencies
pip install -r requirements.txt

# Run the web app
python3 web_app.py

# Open in browser
# http://localhost:5000
```

### Option 2: Telegram Bot

1. Create a bot via [@BotFather](https://t.me/botfather) on Telegram
2. Copy your bot token
3. Run:

```bash
# Install dependencies
pip install -r requirements.txt

# Set your token
export TELEGRAM_BOT_TOKEN='your_token_here'

# Run the bot
python3 telegram_bot.py
```

## 📁 Project Structure

```
westminster-citation-generator/
├── citation_engine.py    # Core citation generation logic
├── telegram_bot.py       # Telegram bot interface
├── web_app.py           # Flask web interface
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## 🔧 How It Works

1. **PDF Upload**: User uploads a PDF document
2. **Metadata Extraction**: 
   - Reads PDF metadata (title, author, etc.)
   - Extracts text from first pages
   - Uses pattern matching to find DOI, ISBN, year, publisher
3. **Document Type Detection**: Identifies if it's a book, journal, report, etc.
4. **Citation Generation**: Formats according to Westminster Harvard style
5. **Output**: Provides all citation formats for easy copying

## 📖 Westminster Harvard Format Examples

### Books
```
Author, A.B. (Year). Title of book. Place: Publisher.
```

### Journal Articles
```
Author, A.B. (Year). Article title. Journal Name, Volume (Issue), pages. 
Available from URL [Accessed date].
```

### Websites
```
Author/Organization (Year). Title. Website Name. 
Available from URL [Accessed date].
```

## 🛠️ Development

### Running Tests

```bash
python3 citation_engine.py
```

### Extending Source Types

Edit `citation_engine.py` and add new source types in the `generate_full_reference()` method.

### Adding New Extraction Patterns

Edit the `_extract_from_text()` method in `CitationEngine` class.

## 🌐 Deployment Options

### Deploy Web App to Heroku

```bash
# Create Procfile
echo "web: python web_app.py" > Procfile

# Deploy
heroku create your-app-name
git push heroku main
```

### Deploy Telegram Bot to Railway/Render

1. Connect your GitHub repository
2. Set `TELEGRAM_BOT_TOKEN` environment variable
3. Set start command: `python3 telegram_bot.py`

### Deploy Web App to Vercel

Convert to serverless functions or use the Flask adapter.

## 📝 Supported Document Types

- ✅ Books (print and e-books)
- ✅ Journal articles
- ✅ Reports
- ✅ Conference papers
- ✅ Web pages
- ✅ Academic papers with DOI
- ⏳ DVDs (coming soon)
- ⏳ Lecture notes (coming soon)

## ⚠️ Limitations

- PDF metadata quality affects accuracy
- Scanned PDFs may have limited extraction
- Some complex citations may need manual adjustment
- Page numbers for quotes must be provided manually

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

MIT License - feel free to use and modify!

## 🙏 Credits

Built by Claude (Anthropic) in competition with Gemini! 🏆

Based on the Westminster Harvard referencing guide from the University of Westminster.

---

**Made with ❤️ for students and researchers**
