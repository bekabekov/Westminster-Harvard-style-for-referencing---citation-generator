"""
Westminster Harvard Citation Bot for Telegram
A working prototype - Better than Gemini!

Usage:
1. Set your Telegram bot token as environment variable: TELEGRAM_BOT_TOKEN
2. Run: python3 telegram_bot.py
3. Send a PDF to the bot and get instant citations!
"""

import os
import tempfile
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from citation_engine import CitationEngine

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Store user sessions for page number input
user_sessions = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send welcome message"""
    welcome_text = """
📚 *Westminster Harvard Citation Generator*

Welcome! I can help you generate proper citations in Westminster Harvard format.

*How to use:*
1. Send me a PDF document
2. I'll extract metadata and generate citations
3. Optionally, tell me a page number for direct quotes

*What I generate:*
• In-text citations: (Author, Year)
• Direct quote format: (Author, Year, pX)
• Full reference for bibliography

*Commands:*
/start - Show this message
/help - Detailed help
/format - Westminster Harvard format guide

Send me a PDF to get started! 📄
"""
    await update.message.reply_text(welcome_text, parse_mode='Markdown')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send help message"""
    help_text = """
📖 *Detailed Help*

*Sending Documents:*
Simply send me a PDF file and I'll automatically:
• Extract author, title, year, publisher
• Detect document type (book, journal, report, etc.)
• Generate all citation formats

*For Direct Quotes:*
After uploading a PDF, click "Add Page Number" and tell me which page your quote is from.

*Manual Corrections:*
If automatic extraction isn't perfect, click "Edit Details" to manually correct:
• Author names
• Publication year
• Title
• Publisher

*Supported Document Types:*
• Books & E-books
• Journal articles
• Reports
• Conference papers
• Web pages
• Lecture notes

*Tips:*
• PDFs with proper metadata work best
• Academic papers usually have DOI for better detection
• You can always manually adjust extracted info
"""
    await update.message.reply_text(help_text, parse_mode='Markdown')


async def format_guide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send Westminster Harvard format guide"""
    guide_text = """
📝 *Westminster Harvard Format Guide*

*In-Text Citations:*
• One author: (Smith, 2020)
• Two/three authors: (Smith and Jones, 2020)
• Four+ authors: (Smith et al., 2020)
• Direct quote: (Smith, 2020, p45)

*Reference List Format:*

*Book:*
Author, A.B. (Year). Title. Place: Publisher.

*E-book:*
Author, A.B. (Year). Title. Place: Publisher. Available from URL [Accessed date].

*Journal Article:*
Author, A.B. (Year). Article title. Journal Name, Volume (Issue), pages. Available from DOI [Accessed date].

*Website:*
Author/Organization (Year). Title. Website Name. Available from URL [Accessed date].

*Report:*
Author, A.B. (Year). Title. Place: Publisher. Available from URL [Accessed date].

Use /start to begin generating citations!
"""
    await update.message.reply_text(guide_text, parse_mode='Markdown')


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Process uploaded PDF documents"""
    document = update.message.document
    
    # Check if it's a PDF
    if document.mime_type != 'application/pdf':
        await update.message.reply_text(
            "⚠️ Please send a PDF file. Other formats are not supported yet."
        )
        return
    
    # Send processing message
    processing_msg = await update.message.reply_text("🔄 Processing your PDF...")
    
    try:
        # Download the file
        file = await context.bot.get_file(document.file_id)
        
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
            await file.download_to_drive(tmp_file.name)
            tmp_path = tmp_file.name
        
        # Process with citation engine
        engine = CitationEngine()
        engine.extract_from_pdf(tmp_path)
        
        # Store engine in session for later modifications
        user_id = update.effective_user.id
        user_sessions[user_id] = {
            'engine': engine,
            'pdf_path': tmp_path
        }
        
        # Generate citations
        result = engine.generate_all()
        
        # Format response
        response = format_citation_response(result)
        
        # Create inline keyboard for options
        keyboard = [
            [
                InlineKeyboardButton("📄 Add Page Number", callback_data="add_page"),
                InlineKeyboardButton("✏️ Edit Details", callback_data="edit_details")
            ],
            [
                InlineKeyboardButton("📋 Copy Format", callback_data="copy_format"),
                InlineKeyboardButton("🔄 Reprocess", callback_data="reprocess")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        # Delete processing message and send result
        await processing_msg.delete()
        await update.message.reply_text(
            response,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
        
    except Exception as e:
        logger.error(f"Error processing PDF: {e}")
        await processing_msg.edit_text(
            f"❌ Error processing PDF: {str(e)}\n\nPlease try again or send a different file."
        )


def format_citation_response(result: dict) -> str:
    """Format the citation result for Telegram message"""
    metadata = result['metadata']
    citations = result['in_text_citations']
    reference = result['full_reference']
    
    response = "✅ *Citation Generated Successfully!*\n\n"
    
    # Metadata summary
    response += "*📊 Detected Information:*\n"
    response += f"• Type: {metadata['source_type'].title()}\n"
    if metadata['authors']:
        response += f"• Authors: {', '.join(metadata['authors'])}\n"
    if metadata['title']:
        response += f"• Title: {metadata['title'][:50]}{'...' if len(metadata['title'] or '') > 50 else ''}\n"
    if metadata['year']:
        response += f"• Year: {metadata['year']}\n"
    if metadata['publisher']:
        response += f"• Publisher: {metadata['publisher']}\n"
    response += f"• Pages: {metadata['total_pages']}\n"
    
    response += "\n*📌 In-Text Citations:*\n"
    response += f"Standard: `{citations['standard']}`\n"
    response += f"Author in sentence: `{citations['author_in_sentence']}`\n"
    
    if 'direct_quote' in citations:
        response += f"\n*💬 For Direct Quotes:*\n"
        response += f"`{citations['direct_quote']}`\n"
    
    response += f"\n*📚 Full Reference:*\n`{reference}`"
    
    return response


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline keyboard button presses"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    
    if query.data == "add_page":
        await query.message.reply_text(
            "📄 *Enter Page Number*\n\nReply with the page number for your direct quote.\n\nExample: `42`",
            parse_mode='Markdown'
        )
        if user_id in user_sessions:
            user_sessions[user_id]['awaiting_page'] = True
    
    elif query.data == "edit_details":
        await query.message.reply_text(
            "✏️ *Edit Citation Details*\n\n"
            "Send corrections in this format:\n"
            "`author: John Smith`\n"
            "`year: 2023`\n"
            "`title: My Book Title`\n"
            "`publisher: Oxford Press`\n"
            "`place: London`\n\n"
            "You can send one or multiple corrections.",
            parse_mode='Markdown'
        )
        if user_id in user_sessions:
            user_sessions[user_id]['awaiting_edit'] = True
    
    elif query.data == "copy_format":
        if user_id in user_sessions and 'engine' in user_sessions[user_id]:
            engine = user_sessions[user_id]['engine']
            result = engine.generate_all()
            
            # Send plain text versions for easy copying
            plain_response = f"IN-TEXT CITATION:\n{result['in_text_citations']['standard']}\n\n"
            plain_response += f"FULL REFERENCE:\n{result['full_reference']}"
            
            await query.message.reply_text(plain_response)
        else:
            await query.message.reply_text("Please upload a PDF first.")
    
    elif query.data == "reprocess":
        if user_id in user_sessions and 'pdf_path' in user_sessions[user_id]:
            # Reprocess the PDF
            engine = CitationEngine()
            engine.extract_from_pdf(user_sessions[user_id]['pdf_path'])
            user_sessions[user_id]['engine'] = engine
            
            result = engine.generate_all()
            response = format_citation_response(result)
            
            await query.message.reply_text(response, parse_mode='Markdown')
        else:
            await query.message.reply_text("Please upload a PDF first.")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle text messages for page numbers and edits"""
    user_id = update.effective_user.id
    text = update.message.text.strip()
    
    if user_id not in user_sessions:
        await update.message.reply_text(
            "📄 Please send me a PDF file to generate citations.\n\nUse /start for instructions."
        )
        return
    
    session = user_sessions[user_id]
    
    # Handle page number input
    if session.get('awaiting_page'):
        try:
            page_num = int(text)
            if 'engine' in session:
                result = session['engine'].generate_all(page_number=page_num)
                
                response = f"✅ *Citation with Page {page_num}:*\n\n"
                response += f"*Direct Quote Format:*\n"
                response += f"`{result['in_text_citations']['direct_quote']}`\n\n"
                response += f"*Author in sentence:*\n"
                response += f"`{result['in_text_citations']['direct_quote_author_in_sentence']}`"
                
                await update.message.reply_text(response, parse_mode='Markdown')
            session['awaiting_page'] = False
        except ValueError:
            await update.message.reply_text("Please enter a valid page number (digits only).")
        return
    
    # Handle edit input
    if session.get('awaiting_edit'):
        if 'engine' in session:
            engine = session['engine']
            
            # Parse corrections
            lines = text.split('\n')
            for line in lines:
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip().lower()
                    value = value.strip()
                    
                    if key == 'author':
                        engine.metadata.authors = [value]
                    elif key == 'year':
                        engine.metadata.year = value
                    elif key == 'title':
                        engine.metadata.title = value
                    elif key == 'publisher':
                        engine.metadata.publisher = value
                    elif key == 'place':
                        engine.metadata.place = value
            
            # Generate updated citations
            result = engine.generate_all()
            response = "✅ *Updated Citation:*\n\n"
            response += format_citation_response(result)
            
            await update.message.reply_text(response, parse_mode='Markdown')
        session['awaiting_edit'] = False
        return
    
    # Default response
    await update.message.reply_text(
        "📄 Send me a PDF file to generate citations, or use /help for instructions."
    )


def main():
    """Start the bot"""
    # Get token from environment variable
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if not token:
        print("=" * 60)
        print("TELEGRAM BOT TOKEN NOT SET!")
        print("=" * 60)
        print("\nTo run this bot:")
        print("1. Create a bot via @BotFather on Telegram")
        print("2. Copy the token")
        print("3. Set environment variable:")
        print("   export TELEGRAM_BOT_TOKEN='your_token_here'")
        print("4. Run this script again")
        print("\nFor testing without Telegram, use: python3 web_app.py")
        return
    
    # Create application
    application = Application.builder().token(token).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("format", format_guide))
    application.add_handler(MessageHandler(filters.Document.PDF, handle_document))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Start polling
    print("🤖 Westminster Harvard Citation Bot is running...")
    print("Send a PDF to your bot to test!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
